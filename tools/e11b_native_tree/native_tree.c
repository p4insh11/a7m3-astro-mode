/* Detached test process. Never attaches to im.elf or uses its pointers.
 * All nodes are allocated by the dynamically loaded native C++ allocator.
 * Backup_Read emulates the audited error path only during private library initialization; never touches output. */
typedef unsigned u32;
typedef struct node node;
typedef struct {int key; u32 type,value;} record;
typedef struct {const record *data; int count;} props;
extern void *dlopen(const char *,int);
extern void *dlsym(void *,const char *);
extern char *dlerror(void);
extern int open(const char *,int,...);
extern int read(int,void *,unsigned);
extern int close(int);
extern int write(int,const void *,unsigned);
extern void _exit(int) __attribute__((noreturn));
extern unsigned alarm(unsigned);
typedef struct { const char *name; void *base; const char *symbol; void *addr; } dl_info;
extern int dladdr(const void *,dl_info *);
static void logline(const char *s) {unsigned n=0;while(s[n])n++;write(1,s,n);write(1,"\n",1);}
static void stop(const char *s) __attribute__((noreturn));
static void stop(const char *s){logline(s);_exit(1);}
u32 zero_id __asm__("_ZN2ux4core2ID4ZEROE")=0;
#define LIB "/usr/lib/CautionConfig.so"
#include "backup_guard.h"
static volatile unsigned in_loader, backup_calls;
static void *backup_base;
static int equal(const char *a,const char *b){
  if(!a||!b)return 0;
  while(*a&&*a==*b){a++;b++;}
  return *a==*b;
}
static void hexlog(const char *label,u32 n){
  char b[9];const char *digits="0123456789abcdef";
  for(int i=7;i>=0;i--){b[i]=digits[n&15];n>>=4;} b[8]=0;
  logline(label);logline(b);
}
int backup_read(int id,void *out) __asm__("_ZN13BackupManager9Bkup_ReadEiPv");
__attribute__((noinline)) int backup_read(int id,void *out){
  (void)id;(void)out;
  dl_info info;
  void *ret=__builtin_return_address(0);
  if(!in_loader||backup_calls>=10000||!dladdr(ret,&info)||!equal(info.name,LIB))
    stop("E11B_STOP_BACKUP_CONTEXT");
  if(!backup_base)backup_base=info.base;
  if(backup_base!=info.base)stop("E11B_STOP_BACKUP_BASE");
  u32 off=((u32)ret&~1u)-(u32)info.base;
  unsigned lo=0,hi=sizeof(backup_error_returns)/sizeof(backup_error_returns[0]);
  while(lo<hi){unsigned mid=lo+(hi-lo)/2;if(backup_error_returns[mid]<off)lo=mid+1;else hi=mid;}
  if(lo>=sizeof(backup_error_returns)/sizeof(backup_error_returns[0])||backup_error_returns[lo]!=off){
    hexlog("E11B_BACKUP_UNEXPECTED_RETURN",off);stop("E11B_STOP_BACKUP_CALLSITE");
  }
  backup_calls++;
  if(backup_calls==1)hexlog("E11B_FIRST_ERROR_RETURN",off);
  return 1; /* observed native nonzero error code, no output write */
}
void stella_print_log(void){stop("E11B_STOP_UNEXPECTED_STELLA");}
static unsigned char buf[8192];
static void preflight(void) {
  u32 h=2166136261u,n=0;int fd=open(LIB,0),r;
  if(fd<0)stop("E11B_STOP_OPEN");
  while((r=read(fd,buf,sizeof(buf)))>0){
    for(int i=0;i<r;i++) h=(h^buf[i])*16777619u;
    n+=(u32)r;
    if(n>10206464u)stop("E11B_STOP_FILE_SIZE");
  }
  close(fd);
  if(r<0||n!=10206464u||h!=0xfb61b21fu)stop("E11B_STOP_FILE_ID");
  logline("E11B_FILE_ID_OK");
}
struct node {void *vptr;node **children;int count;const props *p;node *parent;int depth,selected,srnum,index,state;};
_Static_assert(sizeof(node)==40,"native size");
_Static_assert(sizeof(props)==8,"native props size");
_Static_assert(sizeof(record)==12,"native record size");
static void *handle,*base;
static void *symbol(const char *name,u32 offset){
  void *p=dlsym(handle,name);dl_info info;
  if(!p||!dladdr(p,&info))stop("E11B_STOP_SYMBOL");
  if(!base)base=info.base;
  if(info.base!=base||(u32)p!=(u32)base+offset)stop("E11B_STOP_SYMBOL_OFFSET");
  return p;
}
static void *(*alloc)(unsigned),*(*alloc_array)(unsigned);
static void (*ctor)(node *,node **,int,const props *);
static void (*prop_ctor)(props *,const record *,int);
static int (*init)(node *,node **,int);
static int (*count_all)(node *,int *),(*count_selectable)(node *,int *),(*get_index)(node *,int *);
static int (*sub)(node *,int,node **),(*selected)(node *,node **),(*select_idx)(node *,int);
static int (*resid)(node *,int,u32 *),(*parent)(node *,node **),(*root_of)(node *,node **);
static void (*destroy)(node *);
static void *native_vptr;
static props ps[11];
static record rs[11][3];
static int nextprop;
static node **array(int n){
  node **a=alloc_array((u32)n*4);
  if(!a)stop("E11B_STOP_ALLOC_ARRAY");
  for(int i=0;i<n;i++)a[i]=0;
  return a;
}
static node *make(int count,node **children,u32 id){
  int i=nextprop++;
  if(i>=11)stop("E11B_STOP_PROPERTY_CAPACITY");
  rs[i][0]=(record){0,0,id};
  rs[i][1]=(record){6,0,id+1};
  rs[i][2]=(record){0x7fffffff,0,0};
  prop_ctor(&ps[i],rs[i],2);
  node *p=alloc(sizeof(node));
  if(!p)stop("E11B_STOP_ALLOC_NODE");
  unsigned char *b=(unsigned char *)p;
  for(unsigned j=0;j<sizeof(node);j++)b[j]=0;
  ctor(p,children,count,&ps[i]);
  if(p->vptr!=native_vptr||p->children!=children||p->count!=count||p->p!=&ps[i])stop("E11B_STOP_CTOR_LAYOUT");
  return p;
}
static void check_count(node *p,int expected){
  int n=-1;
  if(!count_all(p,&n)||n!=expected)stop("E11B_STOP_COUNT_ALL");
  n=-1;
  if(!count_selectable(p,&n)||n!=expected)stop("E11B_STOP_COUNT_SELECTABLE");
}
static void check_selection(node *p,int index,node *expected){
  int n=-1; node *v=0;
  if(!get_index(p,&n)||n!=index||p->selected!=index||!selected(p,&v)||v!=expected)stop("E11B_STOP_SELECTION");
}
static void test_tree(void){
  nextprop=0;
  node **tabs=array(7),**pages=array(1),**rows=array(2);
  for(int i=0;i<6;i++)tabs[i]=make(0,0,0x7f000100u+(u32)i*2);
  rows[0]=make(0,0,0x7f000200);rows[1]=make(0,0,0x7f000202);
  pages[0]=make(2,rows,0x7f000210);
  tabs[6]=make(1,pages,0x7f000220);
  node *r=make(7,tabs,0x7f000230),*v=0;
  logline("E11B_CTOR_OK");
  if(!init(r,0,0))stop("E11B_STOP_INIT");
  check_count(r,7);check_count(tabs[6],1);check_count(pages[0],2);
  for(int i=0;i<7;i++){
    if(!sub(r,i+1,&v)||v!=tabs[i]||v->index!=i+1||v->parent!=r)stop("E11B_STOP_TAB_INDEX");
  }
  if(sub(r,0,&v)||sub(r,8,&v))stop("E11B_STOP_INDEX_BOUNDS");
  if(!parent(pages[0],&v)||v!=tabs[6]||!root_of(rows[1],&v)||v!=r)stop("E11B_STOP_PARENT");
  if(tabs[6]->depth!=2||pages[0]->depth!=3)stop("E11B_STOP_DEPTH");
  logline("E11B_TREE_7_NATIVE_OK");
  u32 id=0;
  if(!resid(tabs[6],0,&id)||id!=0x7f000220||!resid(rows[1],6,&id)||id!=0x7f000203)stop("E11B_STOP_PROPERTIES");
  logline("E11B_PROPERTIES_OK");
  check_selection(r,1,tabs[0]);
  if(!select_idx(r,7))stop("E11B_STOP_SELECT_7");
  check_selection(r,7,tabs[6]);
  if(!select_idx(pages[0],2))stop("E11B_STOP_SELECT_ROW");
  check_selection(pages[0],2,rows[1]);
  if(!select_idx(r,6))stop("E11B_STOP_SELECT_6");
  check_selection(r,6,tabs[5]);
  if(!select_idx(r,7))stop("E11B_STOP_RESELECT");
  check_selection(r,7,tabs[6]);
  logline("E11B_SELECT_1_7_6_7_OK");
  destroy(r);
  logline("E11B_NATIVE_DESTROY_OK");
}
int main(void){
  logline("E11B_PROCESS_BEGIN");
  alarm(30);
  preflight();
  logline("E11B_DLOPEN_BEGIN");
  in_loader=1;
  handle=dlopen(LIB,2);
  in_loader=0;
  if(!handle){char *e=dlerror();if(e)logline(e);stop("E11B_STOP_DLOPEN");}
  logline("E11B_DLOPEN_OK");
  hexlog("E11B_BACKUP_ERROR_COUNT_HEX",backup_calls);
  ctor=(void *)symbol("_ZN18CmnViewSettingNodeC1EPPS_iPK24CmnViewSettingProperties",0x68338d);
  prop_ctor=(void *)symbol("_ZN24CmnViewSettingPropertiesC1EPK16_settingPropertyi",0x6835a9);
  init=(void *)symbol("_ZN18CmnViewSettingNode15initSettingNodeEPPS_i",0x682869);
  count_all=(void *)symbol("_ZN18CmnViewSettingNode11getCountAllERi",0x68289f);
  count_selectable=(void *)symbol("_ZN18CmnViewSettingNode18getCountSelectableERi",0x6828b9);
  sub=(void *)symbol("_ZN18CmnViewSettingNode17getSubItemByIndexEiPPS_",0x682939);
  get_index=(void *)symbol("_ZN18CmnViewSettingNode20getIndexSelectedItemERi",0x682995);
  selected=(void *)symbol("_ZN18CmnViewSettingNode15getSelectedItemEPPS_",0x682951);
  select_idx=(void *)symbol("_ZN18CmnViewSettingNode22setItemSelectedByIndexEi",0x682e59);
  resid=(void *)symbol("_ZN18CmnViewSettingNode16getResidPropertyEiRj",0x683261);
  parent=(void *)symbol("_ZN18CmnViewSettingNode12getSuperItemEPPS_",0x682925);
  root_of=(void *)symbol("_ZN18CmnViewSettingNode11getRootItemEPPS_",0x6828fd);
  destroy=(void *)symbol("_ZN18CmnViewSettingNodeD0Ev",0x6832f5);
  native_vptr=(char *)symbol("_ZTV18CmnViewSettingNode",0x918ec0)+8;
  alloc=(void *)dlsym(handle,"_Znwj");alloc_array=(void *)dlsym(handle,"_Znaj");
  if(!alloc||!alloc_array)stop("E11B_STOP_ALLOC_SYMBOL");
  if(backup_base&&backup_base!=base)stop("E11B_STOP_LOADED_BASE");
  logline("E11B_NATIVE_SYMBOLS_OK");
  for(int i=0;i<3;i++)test_tree();
  logline("E11B_PASS_DETACHED_NATIVE_ONLY");
  /* Do not run native library's global destructors on its static trees. */
  _exit(0);
}
