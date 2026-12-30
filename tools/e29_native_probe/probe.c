/* A7M3 4.03 passive menu observation, adapted from E17. No device, process or firmware writes.
 * Scan only resident pages in ordinary anonymous private mappings; retain no
 * raw page data. Stop on any identity or mapping failure. */
typedef unsigned u32;
typedef unsigned long long u64;
typedef void FILE;
extern FILE *fopen(const char*,const char*);
extern char *fgets(char*,int,FILE*);
extern int fclose(FILE*),sscanf(const char*,const char*,...);
extern int strcmp(const char*,const char*);
extern char *strstr(const char*,const char*);
extern unsigned long strtoul(const char*,char**,int);
extern int open(const char*,int,...),close(int),read(int,void*,unsigned),write(int,const void*,unsigned);
extern int pread(int,void*,unsigned,long),usleep(unsigned);
#define VU "/usr/lib/viewUnified2.so"
#define CC "/usr/lib/CautionConfig.so"
#define OBJ "/usr/lib/libObj.so"
#define PAGE 4096u
#define MAXMAP 1024u
#define ROOT 0xa673dcu
#define CHILDREN 0x8f311cu
struct map {u32 a,b,kind;};
static struct map maps[MAXMAP];
static unsigned nm;
static u32 vu,cc,obj,epoch0,start;
struct sample {
 u32 owner,view_root,mode,category,page,row,conditional_save;
 u32 widget,borrowed_root,tabs,pages,rows,category_cache,page_cache,row_cache,highlight;
 u32 star_id,star_flag,root_selection,manager_vptr;
};
static u32 uptime(void){
 char line[80];FILE*f=fopen("/proc/uptime","r");if(!f)return 0;
 int ok=fgets(line,sizeof(line),f)!=0;fclose(f);
 return ok?(u32)strtoul(line,0,10):0;
}

static int fd=-1,pm=-1;
static u32 page[PAGE/4];
static u64 present[256];
static void note(const char*s){unsigned n=0;while(s[n])n++;write(1,s,n);write(1,"\n",1);}
static void hex(const char*s,u32 x){char b[9];const char*h="0123456789abcdef";for(int i=7;i>=0;i--){b[i]=h[x&15];x>>=4;}b[8]=0;note(s);note(b);}
static u32 epoch(void){
 char l[1024];FILE*f=fopen("/proc/163/stat","r");if(!f)return 0;
 int ok=fgets(l,sizeof(l),f)!=0;fclose(f);if(!ok)return 0;
 char*p=strstr(l,"163 (im.elf) ");if(p!=l)return 0;p+=13;
 for(int i=3;i<22;i++){while(*p&&*p!=' ')p++;while(*p==' ')p++;if(!*p)return 0;}
 return (u32)strtoul(p,0,10);
}
static int file_id(const char*p,u32 size,u32 want){
 int f=open(p,0),n;u32 h=2166136261u,total=0;
 if(f<0)return 0;
 while((n=read(f,page,sizeof(page)))>0){unsigned char*b=(unsigned char*)page;for(int i=0;i<n;i++)h=(h^b[i])*16777619u;total+=(u32)n;if(total>size){close(f);return 0;}}
 close(f);return n==0&&total==size&&h==want;
}
static int load_maps(void){
 FILE*f=fopen("/proc/163/maps","r");char l[512],perm[5],path[256];u32 a,b,off;
 if(!f)return 0;nm=0;vu=cc=obj=0;
 while(fgets(l,sizeof(l),f)){
  path[0]=0;int n=sscanf(l,"%x-%x %4s %x %*s %*s %255s",&a,&b,perm,&off,path);
  if(n<4||a>=b||b>0x70000000u)continue;
  u32 k=0;
  if(n==5&&!strcmp(perm,"r-xp")&&off==0){
   if(!strcmp(path,VU)){vu=a;k=2;}
   if(!strcmp(path,CC)){cc=a;k=2;}
   if(!strcmp(path,OBJ)){obj=a;k=2;}
  }
  if(!strcmp(perm,"rw-p")){
   if(n==4||!strcmp(path,"[heap]"))k=1;
   else if(!strcmp(path,VU)||!strcmp(path,CC))k=3;
  }
  if(k){if(nm==MAXMAP){fclose(f);return 0;}maps[nm++]=(struct map){a,b,k};}
 }
 fclose(f);return vu&&cc&&obj&&nm;
}
static int allowed(u32 a,u32 n,u32 mask){
 if(!n||a<0x10000||a>0x70000000u-n)return 0;
 for(unsigned i=0;i<nm;i++)if((mask&(1u<<maps[i].kind))&&a>=maps[i].a&&a+n<=maps[i].b)return 1;
 return 0;
}
static int rd(u32 a,void*p,unsigned n,u32 mask){return allowed(a,n,mask)&&pread(fd,p,n,(long)a)==(int)n;}
#define DATA ((1u<<1)|(1u<<3))
#define ALL (DATA|(1u<<2))
static int word(u32 a,u32*p){return rd(a,p,4,ALL);}
static int root_ok(void){
 u32 r[10];return rd(vu+ROOT,r,40,DATA)&&r[0]==cc+0x918ec8u&&r[1]==vu+CHILDREN&&r[2]==6&&r[5]==1&&r[6]>=1&&r[6]<=6;
}
static int owner(u32 a,u32 *v){
 /* Read only fields in the same validated map, not pointers from unknown pages. */
 if(!rd(a,v,0x198,DATA))return 0;
 return v[0]==vu+0x87b600u&&v[0x28/4]==vu+0x87b778u&&v[0x74/4]==0xaadca2c7u;
}

static int stock_slots(void){
 u32 event,render;
 return word(vu+0x87b6f8u,&event)&&event==vu+0x21fd8fu&&
        word(vu+0x8d5644u,&render)&&render==vu+0x58308du;
}
static int locate(u32 *view,u32 *widget){
 u32 owners=0,widgets=0,scanned=0,v[0x198/4],wroot;
 *view=*widget=0;
 for(unsigned i=0;i<nm;i++){
  if(maps[i].kind!=1)continue;
  for(u32 a=maps[i].a;a<maps[i].b;){
   u32 num=(maps[i].b-a)/PAGE;if(num>256)num=256;if(!num)break;
   u32 now=uptime();
   if(!now||epoch()!=epoch0)return 0;
   if(now-start>=150)return 2;
   if(pread(pm,present,8*num,(long)((a/PAGE)*8))!=(int)(8*num))return 0;
   for(u32 j=0;j<num;j++){
    if(!(present[j]>>63))continue;
    if(scanned++>=98304u)return 0;
    u32 addr=a+j*PAGE;
    if(!rd(addr,page,PAGE,DATA))continue;
    for(unsigned k=0;k<PAGE/4;k++){
     u32 candidate=addr+4*k;
     if(page[k]==vu+0x87b600u&&owner(candidate,v)&&v[0x184/4]==vu+ROOT){
      *view=candidate;owners++;
     }
     if(page[k]==vu+0x8d5498u&&rd(candidate+0x181acu,&wroot,4,DATA)&&wroot==vu+ROOT){
      *widget=candidate;widgets++;
     }
    }
   }
   a+=num*PAGE;
   usleep(1000);
  }
 }
 if(owners!=1)*view=0;
 if(widgets!=1)*widget=0;
 hex("E29_OWNER_CANDIDATES",owners);hex("E29_WIDGET_CANDIDATES",widgets);
 return 1;
}
static int snapshot(u32 a,u32 widget,struct sample *s){
 u32 v[0x198/4],w[8],borrowed,id,flag,type;
 *s=(struct sample){0};
 if(!root_ok()||!word(vu+ROOT+24,&s->root_selection)||
    !word(vu+0xa61c18u,&s->manager_vptr))return 0;
 if(a&&owner(a,v)&&v[0x184/4]==vu+ROOT){
  s->owner=a;s->view_root=v[0x184/4];s->mode=v[0x130/4];
  s->category=v[0x134/4];s->page=v[0x138/4];s->row=v[0x13c/4];
  s->conditional_save=(v[0x154/4]>>8)&255u;
 }
 /* The widget is independently identified, not proven to be owned by a. */
 if(widget&&rd(widget,&type,4,DATA)&&type==vu+0x8d5498u&&
    rd(widget+0x181acu,&borrowed,4,DATA)&&borrowed==vu+ROOT&&
    rd(widget+0x1c8u,w,sizeof(w),DATA)){
  s->widget=widget;s->borrowed_root=borrowed;
  s->tabs=w[0];s->pages=w[1];s->rows=w[2];s->category_cache=w[3];
  s->page_cache=w[4];s->row_cache=w[5];s->highlight=w[6];
  if(s->category_cache==6&&rd(widget+0x1620u,&type,4,DATA)&&type==obj+0x121e7f0u&&
     rd(widget+0x1620u+0x210u,&id,4,DATA)&&
     rd(widget+0x1620u+0x204u,&flag,4,DATA)){
   s->star_id=id;s->star_flag=flag>>24;
  }
 }
 return 1;
}
static int same(const struct sample *a,const struct sample *b){
 const unsigned char *x=(const unsigned char*)a,*y=(const unsigned char*)b;
 for(unsigned i=0;i<sizeof(*a);i++)if(x[i]!=y[i])return 0;
 return 1;
}
static void emit(u32 now,const struct sample *s){
 hex("E29_UPTIME",now);hex("E29_OWNER",s->owner);hex("E29_VIEW_ROOT",s->view_root);
 hex("E29_MODE",s->mode);hex("E29_CATEGORY_SAVE_CANDIDATE",s->category);
 hex("E29_PAGE",s->page);hex("E29_ROW",s->row);
 hex("E29_CONDITIONAL_SAVE_FLAG",s->conditional_save);
 hex("E29_WIDGET",s->widget);hex("E29_BORROWED_ROOT",s->borrowed_root);
 hex("E29_TABS",s->tabs);hex("E29_PAGES",s->pages);hex("E29_ROWS",s->rows);
 hex("E29_CATEGORY_CACHE",s->category_cache);hex("E29_PAGE_CACHE",s->page_cache);
 hex("E29_ROW_CACHE",s->row_cache);hex("E29_HIGHLIGHT",s->highlight);
 hex("E29_STAR_RESOURCE_CANDIDATE",s->star_id);hex("E29_STAR_FLAG",s->star_flag);
 hex("E29_ROOT_SELECTION",s->root_selection);hex("E29_MANAGER_VPTR_RAW",s->manager_vptr);
}
int main(void){
 note("E29_BEGIN_READ_ONLY");
 epoch0=epoch();
 if(!epoch0||!file_id(VU,10854816u,0xce4f06d8u)||
    !file_id(CC,10206464u,0xfb61b21fu)||!file_id(OBJ,19825508u,0x28c5b5abu)||!load_maps()){note("E29_STOP_ID");return 1;}
 u32 orig_vu=vu,orig_cc=cc,orig_obj=obj,a=0,widget=0,next_scan=0;
 fd=open("/proc/163/mem",0);pm=open("/proc/163/pagemap",0);
 if(fd<0||pm<0||epoch()!=epoch0||!root_ok()||!stock_slots()){
  note("E29_STOP_PREFLIGHT");return 1;
 }
 start=uptime();if(!start){note("E29_STOP_UPTIME");return 1;}
 hex("E29_EPOCH",epoch0);
 struct sample prev={0},first,second;
 int have=0;
 for(;;){
  u32 now=uptime();
  if(!now||epoch()!=epoch0){note("E29_STOP_ID_CHANGED");return 1;}
  if(now-start>=150)break;
  if(now>=next_scan){
   if(!load_maps()||vu!=orig_vu||cc!=orig_cc||obj!=orig_obj){note("E29_STOP_MAPS");return 1;}
   int result=locate(&a,&widget);
   if(result==2)break;
   if(!result){note("E29_STOP_SCAN");return 1;}
   now=uptime();
   if(!now){note("E29_STOP_UPTIME");return 1;}
   if(now-start>=150)break;
   next_scan=now+10;
  }
  if(snapshot(a,widget,&first)&&snapshot(a,widget,&second)&&epoch()==epoch0&&same(&first,&second)){
   if(!have||!same(&prev,&second)){emit(now,&second);prev=second;have=1;}
  }else note("E29_SAMPLE_UNSTABLE");
  usleep(250000);
 }
 if(epoch()!=epoch0||!load_maps()||vu!=orig_vu||cc!=orig_cc||obj!=orig_obj||!stock_slots()||!root_ok()){
  note("E29_STOP_FINAL_STOCK_CHECK");return 1;
 }
 note("E29_STOCK_ROOT_AND_SLOTS_VERIFIED");note("E29_END_READ_ONLY");
 close(pm);close(fd);return 0;
}
