/* Sony A7M3 4.03 P1 passive Linux snapshot, derived from E29. */
typedef unsigned u32;
typedef unsigned long long u64;
typedef void FILE;
extern FILE *fopen(const char*,const char*);
extern char *fgets(char*,int,FILE*);
extern int feof(FILE*),ferror(FILE*);
extern int fclose(FILE*),sscanf(const char*,const char*,...);
extern int strcmp(const char*,const char*);
extern char *strstr(const char*,const char*);
extern unsigned long strtoul(const char*,char**,int);
extern int open(const char*,int,...),close(int),read(int,void*,unsigned),write(int,const void*,unsigned);
extern int snprintf(char*,unsigned,const char*,...),getpid(void);
extern int *__errno_location(void);
extern void (*signal(int,void (*)(int)))(int);
typedef __SIG_ATOMIC_TYPE__ sig_atomic;
static volatile sig_atomic interrupted;
static void stop_requested(int signo){interrupted=signo;}
extern void *mmap(void*,unsigned,int,int,int,long);
extern int munmap(void*,unsigned);
extern int fstatfs(int,void*);
extern int __fxstat64(int,int,void*);
extern int __fxstatat64(int,int,const char*,void*,int);
extern unsigned alarm(unsigned);
extern int getpagesize(void);
extern int sigemptyset(void*),sigaddset(void*,int),sigprocmask(int,const void*,void*);
extern int pread(int,void*,unsigned,long),usleep(unsigned);
#define VU "/usr/lib/viewUnified2.so"
#define CC "/usr/lib/CautionConfig.so"
#define OBJ "/usr/lib/libObj.so"
#define PAGE 4096u
#define MAXMAP 480u
#define ROOT 0xa673dcu
#define CHILDREN 0x8f311cu
/* Rounded bounds from the fingerprinted viewUnified2.so RW PT_LOAD. */
#define VIEW_FILE_END 0xa62000u
#define VIEW_MEM_END 0xa8e000u
#define VIEW_LOAD_BIAS 0x8000u
struct map {u32 a,b,kind,offset,image,flags;};
static struct map maps[MAXMAP];
static unsigned nm;
static u32 vu,vu_end,cc,obj,epoch0,start;
static struct map initial_maps[MAXMAP];
static unsigned initial_nm;
static const char *maps_reason;
static u32 maps_window, maps_calls, maps_wall, maps_lines;
#define MAP_CALLS_MAX 96u
#define MAP_WALL_MAX 40u
#define MAP_LINES_MAX 50000u
#define SCAN_PAGES_MAX 8192u
static u32 initial_vu,initial_cc,initial_obj;
struct backing {unsigned major,minor;u64 inode;};
static struct backing backing[3];
static const char *const paths[]={VU,CC,OBJ};
static int read_failed;
struct sample {
 u32 owner,view_root,mode,category,page,row,conditional_save;
 u32 widget,borrowed_root,tabs,pages,rows,category_cache,page_cache,row_cache,highlight;
 u32 root_selection,manager_vptr;
};
static u32 uptime(void){
 char line[80];FILE*f=fopen("/proc/uptime","r");if(!f)return 0;
 int ok=fgets(line,sizeof(line),f)!=0;fclose(f);
 unsigned seconds,centis;
 if(!ok||sscanf(line,"%u.%2u",&seconds,&centis)!=2||centis>=100)return 0;
 return seconds*100u+centis;
}

static int fd=-1,pm=-1,target_opened;
static u32 page[PAGE/4];
static u64 present[256];
static u32 epoch(void){
 char l[1024];FILE*f=fopen("/proc/163/stat","r");if(!f)return 0;
 int ok=fgets(l,sizeof(l),f)!=0;fclose(f);if(!ok)return 0;
 char*p=strstr(l,"163 (im.elf) ");if(p!=l)return 0;p+=13;
 for(int i=3;i<22;i++){while(*p&&*p!=' ')p++;while(*p==' ')p++;if(!*p)return 0;}
 return (u32)strtoul(p,0,10);
}
static int mapping_header(const char *line,u32 *a,u32 *b,char *perm,u32 *off,
                          struct backing *id,char *path){
 path[0]=0;
 return sscanf(line,"%x-%x %4s %x %x:%x %llu %255s",a,b,perm,off,
               &id->major,&id->minor,&id->inode,path);
}

static int same_backing(const struct backing *a,const struct backing *b){
 return a->inode&&a->inode==b->inode&&a->major==b->major&&a->minor==b->minor;
}

/* A PROT_NONE private mapping identifies the exact descriptor that was hashed.
 * Only the probe's own address space is touched. */
static int identify_fd(int f,struct backing *id){
 void *address=mmap(0,PAGE,0,2,f,0);
 if(address==(void*)-1)return 0;
 FILE *maps_file=fopen("/proc/self/maps","r");
 int found=0;
 if(maps_file){
  char line[512],perm[5],path[256];
  u32 a,b,off;
  while(fgets(line,sizeof(line),maps_file)){
   if(mapping_header(line,&a,&b,perm,&off,id,path)>=7&&
      a==(u32)(unsigned long)address&&b-a==PAGE&&off==0){
    found=id->inode!=0;
    break;
   }
  }
  fclose(maps_file);
 }
 return munmap(address,PAGE)==0&&found;
}

static int file_id(const char*p,u32 size,u32 want,struct backing *id){
 int f=open(p,0),n;u32 h=2166136261u,total=0;
 if(f<0)return 0;
 while((n=read(f,page,sizeof(page)))>0){
  unsigned char*b=(unsigned char*)page;
  for(int i=0;i<n;i++)h=(h^b[i])*16777619u;
  total+=(u32)n;
  if(total>size){close(f);return 0;}
 }
 int ok=n==0&&total==size&&h==want&&identify_fd(f,id);
 close(f);
 return ok;
}

/* Require explicit VMA flags. Older kernels with no VmFlags fail closed. */
static u32 ordinary(const char *line){
 int rd_flag=0;
 u32 flags=2166136261u;
 for(const char *p=line+8;*p&&*p!='\n';){
  while(*p==' ')p++;
  if(!*p||*p=='\n')break;
  if(!p[1]||(p[2]!=' '&&p[2]!='\n'))return 0;
  if((p[0]=='i'&&p[1]=='o')||(p[0]=='p'&&p[1]=='f')||
     (p[0]=='m'&&p[1]=='m')||(p[0]=='h'&&p[1]=='t'))return 0;
  if(p[0]=='r'&&p[1]=='d')rd_flag=1;
  flags=(flags^(unsigned char)p[0])*16777619u;
  flags=(flags^(unsigned char)p[1])*16777619u;
  p+=2;
 }
 return rd_flag?flags:0;
}

static int parse_maps(int capability_only){
 FILE*f=fopen("/proc/163/smaps","r");
 char l[512],perm[5],path[256];
 u32 a,b,off,k=0,first=0,last=0,offset=0,image_id=0;
 int view_tail=0,header_seen=0,flags_seen=0;
 if(!f){maps_reason="smaps_unavailable";return 0;}
 nm=0;vu=vu_end=cc=obj=0;
 while(fgets(l,sizeof(l),f)){
  if(++maps_lines>MAP_LINES_MAX){maps_reason="smaps_line_budget";goto invalid;}
  if(!strstr(l,"\n"))goto invalid;
  struct backing id;
  int n=mapping_header(l,&a,&b,perm,&off,&id,path);
  if(n>=7){
   if(header_seen&&!flags_seen){maps_reason="vmflags_unavailable";goto invalid;}
   header_seen=1;flags_seen=0;
   if(k)goto invalid;
   if(capability_only)continue;
   if(a>=b||a%PAGE||b%PAGE||b>0x70000000u)continue;
   int image=-1;
   if(n==8){
    for(int i=0;i<3;i++)if(!strcmp(path,paths[i]))image=i;
   }
   if(image>=0){
    if(!same_backing(&id,&backing[image]))goto invalid;
    if(!strcmp(perm,"r-xp")&&off==0){
     if(image==0){if(vu)goto invalid;vu=a;vu_end=b;}
     if(image==1){if(cc)goto invalid;cc=a;}
     if(image==2){if(obj)goto invalid;obj=a;}
     k=2;
    }else if(image<2&&!strcmp(perm,"rw-p")){
     if(image==0){
      if(!vu||a<vu+VIEW_LOAD_BIAS||off!=a-vu-VIEW_LOAD_BIAS||b>vu+VIEW_FILE_END)
       goto invalid;
      if(b==vu+VIEW_FILE_END)view_tail=1;
     }
     k=3;
    }
   }else if(!id.inode&&!id.major&&!id.minor&&!off&&!strcmp(perm,"rw-p")&&
            (n==7||!strcmp(path,"[heap]"))){
    if(vu&&a<vu+VIEW_MEM_END&&b>vu+VIEW_FILE_END){
     if(n!=7||!view_tail||a!=vu+VIEW_FILE_END||b!=vu+VIEW_MEM_END)goto invalid;
     image=0;k=3;
    }else k=1;
   }
   first=a;last=b;offset=off;image_id=(unsigned)(image+1);
  }else if(strstr(l,"VmFlags:")==l){
   flags_seen=1;
   if(capability_only){fclose(f);return 1;}
   if(!k)continue;
   u32 flags=ordinary(l);
   if(!flags||nm==MAXMAP)goto invalid;
   maps[nm++]=(struct map){first,last,k,offset,image_id,flags};
   k=0;
  }
 }
 if(header_seen&&!flags_seen&&feof(f)){maps_reason="vmflags_unavailable";goto invalid;}
 if(k||!feof(f)||ferror(f))goto invalid;
 fclose(f);
 if(capability_only){maps_reason="vmflags_unavailable";return 0;}
 return vu&&cc&&obj&&nm;
invalid:
 fclose(f);
 return 0;
}

static int load_maps(void){
 u32 before=uptime();
 maps_reason=0;
 if(!before||interrupted)return 0;
 if(!maps_window||before-maps_window>=1000){
  maps_window=before;maps_calls=maps_wall=maps_lines=0;
 }
 if(++maps_calls>MAP_CALLS_MAX){maps_reason="smaps_call_budget";return 0;}
 int valid=parse_maps(0);
 u32 after=uptime();
 if(!after||after<before)return 0;
 /* Tick rounding is charged to the same budget as kernel and parser time. */
 maps_wall+=after-before+1;
 if(maps_wall>MAP_WALL_MAX){maps_reason="smaps_time_budget";return 0;}
 return valid&&!interrupted;
}

static int session_ok(void){
 if(epoch()!=epoch0||!load_maps()||epoch()!=epoch0||nm!=initial_nm||
    vu!=initial_vu||cc!=initial_cc||obj!=initial_obj)return 0;
 for(unsigned i=0;i<nm;i++){
  if(maps[i].a!=initial_maps[i].a||maps[i].b!=initial_maps[i].b||
     maps[i].kind!=initial_maps[i].kind||maps[i].image!=initial_maps[i].image||
     maps[i].offset!=initial_maps[i].offset||maps[i].flags!=initial_maps[i].flags)return 0;
 }
 return 1;
}
static int allowed(u32 a,u32 n,u32 mask){
 if(!n||a<0x10000||a>0x70000000u-n)return 0;
 for(unsigned i=0;i<nm;i++)if((mask&(1u<<maps[i].kind))&&a>=maps[i].a&&a+n<=maps[i].b&&
     (maps[i].kind==1||maps[i].image==1))return 1;
 return 0;
}
static int rd(u32 a,void*p,unsigned n,u32 mask){
 if(!allowed(a,n,mask))return 0;
 for(u32 pg=a/PAGE;pg<=(a+n-1)/PAGE;pg++){
  u64 entry;
  if(pread(pm,&entry,8,(long)(pg*8))!=8){read_failed=1;return 0;}
  if(!(entry>>63))return 0;
 }
 if(pread(fd,p,n,(long)a)!=(int)n){read_failed=1;return 0;}
 return 1;
}
#define RAM (1u<<1)
#define VIEW_DATA (1u<<3)
static int word(u32 a,u32*p){return rd(a,p,4,VIEW_DATA|(1u<<2));}
static int executable(u32 target,u32 start,u32 end){
 u32 address=target&~1u;
 return address>=start&&address<end&&allowed(address,2,1u<<2);
}
static int image_address(u32 addr,u32 image){
 for(unsigned i=0;i<nm;i++){
  if(maps[i].image==image&&addr>=maps[i].a&&addr<=maps[i].b-4)return 1;
 }
 return 0;
}

static int root_ok(u32 *selection){
 u32 r[10];int valid=image_address(cc+0x918ec8u,2)&&image_address(vu+CHILDREN,1)&&
        rd(vu+ROOT,r,40,VIEW_DATA)&&r[0]==cc+0x918ec8u&&r[1]==vu+CHILDREN&&r[2]==6&&r[5]==1&&r[6]>=1&&r[6]<=6;
 if(valid&&selection)*selection=r[6];
 return valid;
}
static int owner(u32 a,u32 *v){
 /* Read only fields in the same validated map, not pointers from unknown pages. */
 if(!rd(a,v,0x198,RAM))return 0;
 return v[0]==vu+0x87b600u&&v[0x28/4]==vu+0x87b778u&&v[0x74/4]==0xaadca2c7u;
}

static int stock_slots(void){
 u32 event,render;
 return executable(vu+0x21fd8fu,vu,vu_end)&&executable(vu+0x58308du,vu,vu_end)&&
        word(vu+0x87b6f8u,&event)&&event==vu+0x21fd8fu&&
        word(vu+0x8d5644u,&render)&&render==vu+0x58308du;
}
static u32 owners,widgets;
static int locate(u32 *view,u32 *widget,u32 until){
 u32 scanned=0,probed=0,v[0x198/4],wroot,found_view=0,found_widget=0;
 owners=widgets=0;
 *view=*widget=0;
 if(!session_ok())return 0;
 for(unsigned i=0;i<nm;i++){
  if(maps[i].kind!=1)continue;
  for(u32 a=maps[i].a;a<maps[i].b;){
   u32 num=(maps[i].b-a)/PAGE;if(num>64)num=64;if(!num)break;
   u32 now=uptime();
   probed+=num;
   if(probed>SCAN_PAGES_MAX){maps_reason="scan_page_budget";return 0;}
   if(interrupted||!now||!session_ok())return 0;
   if(now-start>=15000)return 2;
   if(now>=until)return 0;
   if(pread(pm,present,8*num,(long)((a/PAGE)*8))!=(int)(8*num))return 0;
   for(u32 j=0;j<num;j++){
    if(!(present[j]>>63))continue;
    if(scanned++>=SCAN_PAGES_MAX)return 0;
    u32 addr=a+j*PAGE;
    if(!rd(addr,page,PAGE,RAM)){if(read_failed)return 0;continue;}
    for(unsigned k=0;k<PAGE/4;k++){
     u32 candidate=addr+4*k;
     if(page[k]==vu+0x87b600u&&owner(candidate,v)&&v[0x184/4]==vu+ROOT){
      found_view=candidate;owners++;
     }
     if(page[k]==vu+0x8d5498u&&rd(candidate+0x181acu,&wroot,4,RAM)&&wroot==vu+ROOT){
      found_widget=candidate;widgets++;
     }
    }
    if(read_failed)return 0;
   }
   if(!session_ok())return 0;
   a+=num*PAGE;
   usleep(2000);
  }
 }
 if(owners==1)*view=found_view;
 if(widgets==1)*widget=found_widget;

 return 1;
}
static int snapshot(u32 a,u32 widget,struct sample *s){
 u32 v[0x198/4],w[7],borrowed,type;
 *s=(struct sample){0};
 if(!root_ok(&s->root_selection)||
    !word(vu+0xa61c18u,&s->manager_vptr))return 0;
 if(a&&owner(a,v)&&v[0x184/4]==vu+ROOT){
  s->owner=a;s->view_root=v[0x184/4];s->mode=v[0x130/4];
  s->category=v[0x134/4];s->page=v[0x138/4];s->row=v[0x13c/4];
  s->conditional_save=(v[0x154/4]>>8)&255u;
 }
 /* The widget is independently identified, not proven to be owned by a. */
 if(widget&&rd(widget,&type,4,RAM)&&type==vu+0x8d5498u&&
    rd(widget+0x181acu,&borrowed,4,RAM)&&borrowed==vu+ROOT&&
    rd(widget+0x1c8u,w,sizeof(w),RAM)){
  s->widget=widget;s->borrowed_root=borrowed;
  s->tabs=w[0];s->pages=w[1];s->rows=w[2];s->category_cache=w[3];
  s->page_cache=w[4];s->row_cache=w[5];s->highlight=w[6];

 }
 return !read_failed&&(!a||s->owner)&&(!widget||s->widget);
}
static int same(const struct sample *a,const struct sample *b){
 const unsigned char *x=(const unsigned char*)a,*y=(const unsigned char*)b;
 for(unsigned i=0;i<sizeof(*a);i++)if(x[i]!=y[i])return 0;
 return 1;
}

#define LOG_CAP (64u*1024u)
#define RECORD_CAP 256u
static char log_ring[LOG_CAP];
static unsigned head,tail,used,total,sequence,run;
static int output_failed;

/* The staging shell creates stdout relative to its verified private cwd.
 * Recheck the inherited inode and the pinned directory without fdinfo mnt_id. */
static int stage_dir=-1;
static int log_ready(unsigned remaining){
 unsigned long fs[32];
 u64 status[16],directory[16],named[16];
 if(__fxstat64(3,1,status)||__fxstat64(3,stage_dir,directory)||
    __fxstatat64(3,stage_dir,"m3ro.log",named,0x100)||
    status[0]!=directory[0]||status[0]!=named[0]||status[12]!=named[12]||
    (((const unsigned char*)named)[17]&0xf0u)!=0x80u||
    (((const unsigned char*)directory)[16]!=0xc0u)||
    (((const unsigned char*)directory)[17]&0x0fu)||
    (((const unsigned char*)status)[17]&0xf0u)!=0x80u||
    (((const unsigned char*)directory)[17]&0xf0u)!=0x40u||
    fstatfs(stage_dir,fs)||fs[0]!=0x01021994u||
    fstatfs(1,fs)||fs[0]!=0x01021994u||!fs[1])return 0;
 return (u64)fs[4]*fs[1]>=remaining;
}

static int memory_ready(void){
 FILE *f=fopen("/proc/meminfo","r");
 if(!f)return 0;
 char line[96];
 unsigned free_kb=0;
 while(fgets(line,sizeof(line),f)){
  if(sscanf(line,"MemFree: %u kB",&free_kb)==1)break;
 }
 fclose(f);
 return free_kb>=4096;
}

static int arm_deadline(void){
 unsigned long mask[32];
 if(signal(14,0)!=(void(*)(int))-1&&
    !sigemptyset(mask)&&!sigaddset(mask,14)&&!sigprocmask(1,mask,0)){
  alarm(155);
  return 1;
 }
 return 0;
}

static int drain(void){
 while(used){
  unsigned contiguous=LOG_CAP-tail;
  if(contiguous>used)contiguous=used;
  int count=write(1,log_ring+tail,contiguous);
  if(count<=0){output_failed=1;return 0;}
  tail=(tail+(unsigned)count)%LOG_CAP;
  used-=(unsigned)count;
 }
 return 1;
}

static int record(const char *tag,u32 now,u32 span,u32 valid,const char *payload,int terminal){
 char line[RECORD_CAP];
 int count=snprintf(line,sizeof(line),"%s 1 %08x %u %u linux_cs %u %u %u %s\n",
                    tag,run,sequence,now,span,epoch0,valid,payload);
 if(!log_ready(RECORD_CAP)){output_failed=1;return 0;}
 if(count<=0||count>=(int)sizeof(line)||used+(unsigned)count>LOG_CAP||
    (!terminal&&total+(unsigned)count>LOG_CAP-3u*RECORD_CAP))return 0;
 for(int i=0;i<count;i++){
  log_ring[head]=line[i];
  head=(head+1)%LOG_CAP;
 }
 used+=(unsigned)count;
 total+=(unsigned)count;
 sequence++;
 return drain();
}

static int stock(void){
 return session_ok()&&root_ok(0)&&stock_slots()&&session_ok()&&root_ok(0)&&stock_slots()&&session_ok();
}

static int sample(u32 now,u32 span,const struct sample *s,u32 owner_id,u32 widget_id){
 char line[176];
 unsigned valid=1u|(s->owner?2u:0u)|(s->widget?4u:0u);
 u32 manager_offset=0;
 if(s->manager_vptr>vu&&!(s->manager_vptr&3u)&&
    image_address(s->manager_vptr,1)){
  valid|=8u;
  manager_offset=s->manager_vptr-vu;
 }
 int n=snprintf(line,sizeof(line),
  "%u,%u,%u,%08x,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",
  s->root_selection,owner_id,widget_id,manager_offset,
  s->mode,s->category,s->page,s->row,s->conditional_save,s->tabs,s->pages,s->rows,
  s->category_cache,s->page_cache,s->row_cache);
 if(n<0||n>=(int)sizeof(line))return 0;
 return record("M3_SAMPLE",now,span,valid,line,0);
}

static int denied(void){
 int error=*__errno_location();
 return error==1||error==13;
}

int main(void){
 if(!arm_deadline()||getpagesize()!=PAGE)return 2;
 stage_dir=open(".",0);
 if(stage_dir<0||!log_ready(LOG_CAP))return 2;
 const char *reason="clock";
 signal(2,stop_requested);
 signal(15,stop_requested);
 u32 boot=uptime();
 epoch0=epoch();
 run=boot^(epoch0<<16)^(u32)getpid();
 if(!record("M3_BEGIN",boot,0,0,"P1",0))goto stop;
 if(!boot)goto stop;
 start=boot;
 reason="memory_budget";
 if(!memory_ready())goto stop;
 volatile char *reserve=log_ring;
 for(unsigned i=0;i<LOG_CAP;i+=PAGE)reserve[i]=0;
 reason="capability_probe";
 if(!parse_maps(1))goto stop;
 reason="identity";
 if(!epoch0||!file_id(VU,10854816u,0xce4f06d8u,&backing[0])||
    !file_id(CC,10206464u,0xfb61b21fu,&backing[1])||!file_id(OBJ,19825508u,0x28c5b5abu,&backing[2])||
    !load_maps())goto stop;
 initial_nm=nm;initial_vu=vu;initial_cc=cc;initial_obj=obj;
 for(unsigned i=0;i<nm;i++)initial_maps[i]=maps[i];
 fd=open("/proc/163/mem",0);
 if(fd<0){
  reason=denied()?"mem_permission_denied":"mem_open_failed";
  goto stop;
 }
 target_opened=1;
 pm=open("/proc/163/pagemap",0);
 if(pm<0){
  reason=denied()?"pagemap_permission_denied":"pagemap_open_failed";
  goto stop;
 }
 reason="stock_pre";
 if(!stock())goto stop;
 if(!record("M3_STOCK_PRE",uptime(),0,1,"root,event,render",0))goto capacity;

 struct sample previous,first,second;
 u32 next_scan=0,view=0,widget=0,owner_id=0,widget_id=0,last_view=0,last_widget=0;
 unsigned unstable=0;
 int have=0;
 for(;;){
  if(interrupted)goto stop;
  u32 now=uptime();
  reason="clock";
  if(!now)goto stop;
  if(now-start>=15000)break;
  reason="identity_or_maps";
  if(!session_ok())goto stop;
  if(now>=next_scan){
   reason="resource_budget";
   if(!memory_ready()||!log_ready(LOG_CAP-total))goto stop;
   view=widget=0;
   have=0;
   u32 until=next_scan?next_scan+1000:start+2000;
   int result=locate(&view,&widget,until);
   if(result==2)break;
   reason="locator";
   if(!result||!session_ok())goto stop;
   now=uptime();
   reason="clock";
   if(!now)goto stop;
   if(now-start>=15000)break;
   reason="locator_deadline";
   if(now>=until)goto stop;
   char counts[32];
   snprintf(counts,sizeof(counts),"%u,%u",owners,widgets);
   if(!record("M3_HEARTBEAT",now,0,0,counts,0))goto capacity;
   next_scan=now+1000;
   have=0;
  }
  int first_ok=snapshot(view,widget,&first);
  reason="identity_or_maps";
  if(!session_ok())goto stop;
  int second_ok=snapshot(view,widget,&second);
  reason="read";
  if(read_failed)goto stop;
  reason="identity_or_maps";
  if(!session_ok())goto stop;
  u32 end=uptime();
  reason="clock";
  if(!end||end<now)goto stop;
  if(end-start>=15000)break;
  if(end-now>=25||!first_ok||!second_ok||!same(&first,&second)){
   if(!record("M3_DROP",end,end-now,0,end-now>=25?"overrun":"unstable",0))goto capacity;
   reason="persistent_unstable";
   if(++unstable>=3)goto stop;
  }else{
   unstable=0;
   if(second.owner!=last_view){++owner_id;last_view=second.owner;}
   if(second.widget!=last_widget){++widget_id;last_widget=second.widget;}
   if(!have||!same(&previous,&second)){
    if(!sample(end,end-now,&second,second.owner?owner_id:0,second.widget?widget_id:0))goto capacity;
    previous=second;
    have=1;
   }
  }
  u32 after=uptime();
  reason="clock";
  if(!after||after<end)goto stop;
  u32 elapsed=after-now;
  if(elapsed<100)usleep((100-elapsed)*10000u);
  else usleep(1000000);
 }
 reason="stock_post";
 if(interrupted||!log_ready(RECORD_CAP)||!stock()||interrupted)goto stop;
 close(pm);pm=-1;
 close(fd);fd=-1;
 if(!record("M3_STOCK_POST",uptime(),0,1,"root,event,render",1)||
    !record("M3_END_READ_ONLY",uptime(),0,0,"normal",1))goto capacity;
 return 0;

capacity:
 reason="log_capacity_or_output";
stop:
 if(pm>=0)close(pm);
 if(fd>=0)close(fd);
 if(maps_reason&&!interrupted)reason=maps_reason;
 if(interrupted)reason="interrupted";
 if(!output_failed&&!target_opened&&maps_reason&&
    (!strcmp(reason,"vmflags_unavailable")||!strcmp(reason,"smaps_unavailable"))){
  if(record("M3_UNCONFIRMED",uptime(),0,0,reason,1))return 3;
 }
 if(!output_failed)record("M3_STOP",uptime(),0,0,reason,1);
 return 1;
}
