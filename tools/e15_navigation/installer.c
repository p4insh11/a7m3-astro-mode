/* ILCE-7M3 4.03 only. Fixed im.elf identity and fixed verified native slot.
 * Allocate two anonymous pages, publish one callback, recover slot on timeout.
 * No dlopen in a live thread, no live tree, widget or firmware setting writes. */
#include "preview.h"
typedef void FILE;
extern FILE *fopen(const char*,const char*);
extern char *fgets(char*,int,FILE*);
extern int fclose(FILE*),sscanf(const char*,const char*,...);
extern int strcmp(const char*,const char*);
extern char *strstr(const char*,const char*);
extern unsigned long strtoul(const char*,char**,int);
extern int open(const char*,int,...),close(int),read(int,void*,unsigned),write(int,const void*,unsigned);
extern int pread(int,void*,unsigned,long),pwrite(int,const void*,unsigned,long);
extern int waitpid(int,int*,int),usleep(unsigned),kill(int,int),getpid(void);
extern long ptrace(int,...);
extern void _exit(int) __attribute__((noreturn));
extern void (*signal(int,void(*)(int)))(int);
extern unsigned char e15_blob_start[],e15_blob_end[],e15_blob_params[];
#define PID 163
#define VU "/usr/lib/viewUnified2.so"
#define LC "/lib/libc-2.11.2.so"
#define OBJ "/usr/lib/libObj.so"
#define CC "/usr/lib/CautionConfig.so"
#define MEM "/proc/163/mem"
#define STATE "/tmp_network/e15.state"
#define PAGE 4096u
#define SLOT 0x8d5644u
#define STOCK 0x58308du
#define VPTR 0x8d5498u
#define ROOT 0xa673dcu
#define CHILDREN 0x8f311cu
#define SVC 0x24f78u
enum {ATTACH=16,DETACH=17,GETREGS=12,SETREGS=13,GETVFP=27,SETVFP=28,SYSCALL=24,SETOPTIONS=0x4200};
struct regs {u32 r[18];};
struct vfp {unsigned char b[264];} __attribute__((aligned(8)));
struct state {u32 magic,epoch,vu,mem;};
static u32 epoch0,vu,lc,obj,cc,mem,slot,stock;
static int fd=-1;
static unsigned char buf[8192];
static const unsigned char signature[]={0x00,0xf5,0xc0,0x33,0x03,0xf5,0xd4,0x73,0xb0,0xb5,0x04,0x46,0x1a,0x78,0x00,0xaf,0x1a,0xb1,0x00,0x22,0x1a,0x70,0xff,0xf7};
static void note(const char*s){unsigned n=0;while(s[n])n++;write(1,s,n);write(1,"\n",1);}
static void hex(const char*s,u32 x){char b[9];const char*h="0123456789abcdef";for(int i=7;i>=0;i--){b[i]=h[x&15];x>>=4;}b[8]=0;note(s);note(b);}
static int same(const void*a,const void*b,unsigned n){const unsigned char*x=a,*y=b;for(unsigned i=0;i<n;i++)if(x[i]!=y[i])return 0;return 1;}
static int file_id(const char*p,u32 size,u32 want){
    int f=open(p,0),n;u32 h=2166136261u,total=0;
    if(f<0)return 0;
    while((n=read(f,buf,sizeof(buf)))>0){for(int i=0;i<n;i++)h=(h^buf[i])*16777619u;total+=(u32)n;if(total>size){close(f);return 0;}}
    close(f);return n==0&&total==size&&h==want;
}
static u32 epoch(void){
    char line[1024];FILE*f=fopen("/proc/163/stat","r");
    if(!f)return 0;
    int ok=fgets(line,sizeof(line),f)!=0;fclose(f);
    if(!ok)return 0;
    char*p=strstr(line,"163 (im.elf) ");if(p!=line)return 0;
    p+=13; /* state field 3 */
    for(int i=3;i<22;i++){while(*p&&*p!=' ')p++;while(*p==' ')p++;if(!*p)return 0;}
    return (u32)strtoul(p,0,10);
}
static int get_maps(void){
    char l[512],perm[5],path[256];u32 a,b,off;
    int sw=0,rx=0;FILE*f=fopen("/proc/163/maps","r");
    vu=lc=obj=cc=0;if(!f)return 0;
    while(fgets(l,sizeof(l),f)){
        path[0]=0;int n=sscanf(l,"%x-%x %4s %x %*s %*s %255s",&a,&b,perm,&off,path);
        if(n!=5||off!=0||strcmp(perm,"r-xp"))continue;
        if(!strcmp(path,VU)&&a>=0x10000&&b>a+STOCK){vu=a;rx=1;}
        if((!strcmp(path,LC)||!strcmp(path,"/lib/libc.so.6"))&&a>=0x10000&&b>a+SVC+4)lc=a;
        if(!strcmp(path,OBJ)&&a>=0x10000&&b>a+0x11f0000u)obj=a;
        if(!strcmp(path,CC)&&a>=0x10000&&b>a+0x68338cu)cc=a;
    }
    fclose(f);if(!vu||!lc||!obj||!cc||!rx||vu>0x70000000||lc>0x70000000||obj>0x70000000||cc>0x70000000)return 0;
    f=fopen("/proc/163/maps","r");if(!f)return 0;
    while(fgets(l,sizeof(l),f)){
        path[0]=0;int n=sscanf(l,"%x-%x %4s %x %*s %*s %255s",&a,&b,perm,&off,path);
        if(n==5&&!strcmp(path,VU)&&!strcmp(perm,"rw-p")&&a<=vu+SLOT&&b>=vu+SLOT+4&&off==0x849000u)sw=1;
    }
    fclose(f);return sw;
}
static int rd(u32 a,void*p,unsigned n){return fd>=0&&a<=0x7fffffffu-n&&pread(fd,p,n,(long)a)==(int)n;}
static int wr(u32 a,const void*p,unsigned n){return fd>=0&&a<=0x7fffffffu-n&&pwrite(fd,p,n,(long)a)==(int)n;}
static int word(u32 a,u32*p){return rd(a,p,4);}
static int tr(int req,void*p){return ptrace(req,PID,0,p)>=0;}
static int stop_wait(int*sig){
    int status=0;
    for(int i=0;i<100;i++){int n=waitpid(PID,&status,0x40000001);if(n==PID){if((status&255)!=127)return 0;*sig=(status>>8)&255;return 1;}if(n<0)return 0;usleep(20000);}
    return 0;
}
static void hold(void) __attribute__((noreturn));
static void hold(void){
    note("E15_STOP_TRACE_RECOVERY_UNCONFIRMED_POWER_CYCLE");
    /* Do not allow normal tracer exit to resume a possibly redirected thread. */
    for(;;)kill(getpid(),19);
}
static int remote_sys(u32 nr,const u32 args[6],u32*out){
    struct regs orig,r,v;struct vfp vf={{0}},vv={{0}};
    int s=0,changed=0,ok=0;
    if(epoch()!=epoch0||!tr(ATTACH,0))return 0;
    if(!stop_wait(&s))hold();
    if(s!=19){if(!tr(DETACH,(void*)(u32)s))hold();return 0;}
    if(!tr(GETREGS,&orig)||!tr(GETVFP,&vf)||(orig.r[16]&31u)!=16u)goto detach;
    r=orig;for(int i=0;i<6;i++)r.r[i]=args[i];
    r.r[7]=nr;r.r[15]=lc+SVC;r.r[16]&=~0x0700fc20u;r.r[17]=~0u;
    if(!tr(SETOPTIONS,(void*)1))goto detach;
    changed=1;
    if(!tr(SETREGS,&r))goto restore;
    for(int i=0;i<2;i++){
        if(!tr(SYSCALL,0))goto restore;
        if(!stop_wait(&s))hold();
        if(s!=133||!tr(GETREGS,&v)||v.r[15]!=lc+SVC+4||v.r[7]!=nr)goto restore;
    }
    *out=v.r[0];ok=1;
restore:
    if(changed&&(!tr(SETVFP,&vf)||!tr(SETREGS,&orig)||!tr(GETREGS,&v)||!tr(GETVFP,&vv)||!same(&orig,&v,72)||!same(&vf,&vv,260)))hold();
detach:
    if(!tr(DETACH,(void*)(u32)((s!=19&&s!=133)?s:0)))hold();
    return ok&&epoch()==epoch0;
}
static int preflight(void){
    u32 x,root[3];unsigned char sig[sizeof(signature)];
    epoch0=epoch();if(!epoch0||!get_maps())return 0;
    slot=vu+SLOT;stock=vu+STOCK;
    if(!file_id(VU,10854816u,0xce4f06d8u)||!file_id(LC,984292u,0x66a3611eu)||!file_id(OBJ,19825508u,0x28c5b5abu)||!file_id(CC,10206464u,0xfb61b21fu))return 0;
    fd=open(MEM,2);if(fd<0||epoch()!=epoch0)return 0;
    if(!word(lc+SVC,&x)||x!=0xef000000u||!rd(vu+STOCK-1,sig,sizeof(sig))||!same(sig,signature,sizeof(sig)))return 0;
    if(!rd(vu+ROOT,root,sizeof(root))||root[0]!=cc+0x918ec8u||root[1]!=vu+CHILDREN||root[2]!=6)return 0;
    return 1;
}
static int map_ready(void){
    char l[512],perm[5],path[256];u32 a,b,off;int code=0,data=0;
    FILE*f=fopen("/proc/163/maps","r");if(!f)return 0;
    while(fgets(l,sizeof(l),f)){
        path[0]=0;
        int n=sscanf(l,"%x-%x %4s %x %*s %*s %255s",&a,&b,perm,&off,path);
        if(n!=4||off!=0)continue;
        if(a<=mem&&b>=mem+PAGE&&!strcmp(perm,"r-xp"))code=1;
        if(a<=mem+PAGE&&b>=mem+2*PAGE&&!strcmp(perm,"rw-p"))data=1;
    }
    fclose(f);return code&&data;
}
static int state_write(void){
    struct state st={0xe150a703u,epoch0,vu,mem};
    int f=open(STATE,1|64|128,0600);if(f<0)return 0;
    int n=write(f,&st,sizeof(st));close(f);return n==(int)sizeof(st);
}
static int state_read(void){
    struct state st;int f=open(STATE,0);if(f<0)return 0;
    int n=read(f,&st,sizeof(st));close(f);
    if(n!=(int)sizeof(st)||st.magic!=0xe150a703u||st.epoch!=epoch0||st.vu!=vu||st.mem<0x10000||st.mem>0x70000000||st.mem%PAGE)return 0;
    mem=st.mem;
    u32 params[9],off=(u32)(e15_blob_params-e15_blob_start);
    return map_ready()&&rd(mem+off,params,sizeof(params))&&params[0]==slot&&params[1]==stock&&params[2]==vu+VPTR&&params[3]==vu+ROOT&&params[4]==mem+PAGE&&params[5]==mem&&params[6]==obj+0x121e7f0u&&params[7]==cc&&params[8]==vu;
}
static int restore_slot(void){
    u32 x;
    if(epoch()!=epoch0||!word(slot,&x))return 0;
    if(x==stock)return 1;
    if(x!=mem)return 0;
    return wr(slot,&stock,4)&&word(slot,&x)&&x==stock;
}
static int install(void){
    u32 x,rc,args[6]={0x30000000u,2*PAGE,3,0x22,~0u,0};
    if(!word(slot,&x)||x!=stock){note("E15_STOP_SLOT_NOT_STOCK");return 0;}
    if(!remote_sys(192,args,&mem)||mem<0x10000||mem>0x70000000||mem%PAGE){note("E15_STOP_MMAP");return 0;}
    hex("E15_ANON_MAPPING",mem);
    unsigned n=(unsigned)(e15_blob_end-e15_blob_start),off=(unsigned)(e15_blob_params-e15_blob_start);
    if(n>PAGE||off+36>n)return 0;
    for(unsigned i=0;i<n;i++)buf[i]=e15_blob_start[i];
    u32 params[9]={slot,stock,vu+VPTR,vu+ROOT,mem+PAGE,mem,obj+0x121e7f0u,cc,vu};
    for(unsigned i=0;i<36;i++)buf[off+i]=((unsigned char*)params)[i];
    if(!wr(mem,buf,n)||!rd(mem,buf+PAGE,n)||!same(buf,buf+PAGE,n))return 0;
    args[0]=mem;args[1]=mem+n;args[2]=0;args[3]=args[4]=args[5]=0;
    if(!remote_sys(0xf0002,args,&rc)||rc){note("E15_STOP_CACHEFLUSH");return 0;}
    args[0]=mem;args[1]=PAGE;args[2]=5;
    if(!remote_sys(125,args,&rc)||rc){note("E15_STOP_MPROTECT");return 0;}
    if(!map_ready()||!word(mem+PAGE,&x)||x!=0)return 0;
    if(!state_write()){note("E15_STOP_STATE_EXISTS");return 0;}
    if(epoch()!=epoch0||!word(slot,&x)||x!=stock)return 0;
    if(!wr(slot,&mem,4)){restore_slot();return 0;}
    if(!word(slot,&x)||(x!=mem&&x!=stock)){restore_slot();return 0;}
    note("E15_ARMED_NAV_AUDIT");return 1;
}
/* Read only small, bounded native data structures from verified libraries.
 * Never follow heap pointers or device mappings. */
static int in_data(u32 a,unsigned n) {
    return (a>=vu+0x849000u&&a<=vu+0xa82000u-n)||
           (a>=cc+0x8fe000u&&a<=cc+0x9c4000u-n);
}
static int in_rx(u32 a,unsigned n){
    return (a>=vu&&a<=vu+0x84a000u-n)||(a>=cc&&a<=cc+0x8ff000u-n);
}
static int node_read(u32 a,u32 p[10]){
    return !(a&3)&&in_data(a,40)&&rd(a,p,40)&&
           p[0]>=cc+0x8fe000u&&p[0]<cc+0x9c4000u&&p[2]<=128&&p[5]>=1&&p[5]<=4;
}
static int chosen(u32 p[10],u32*out) {
    if(!p[2]||p[6]<1||p[6]>p[2]||!in_data(p[1],4*p[2]))return 0;
    return word(p[1]+4*(p[6]-1),out);
}
static void props_dump(const u32 p[10]){
    u32 d[2],rec[3];
    if(!in_data(p[3],8)||!rd(p[3],d,8)||d[1]>32||!d[1]||
       (!in_rx(d[0],d[1]*12)&&!in_data(d[0],d[1]*12))){note("PROP_SKIP");return;}
    hex("PROP_COUNT",d[1]);
    for(unsigned i=0;i<d[1];i++){
       if(!rd(d[0]+12*i,rec,12)){note("PROP_READ_STOP");return;}
       hex("KEY",rec[0]);hex("TYPE",rec[1]);hex("VALUE",rec[2]);
    }
}
static void trace_tree(u32 tab) {
    u32 r[10],cat[10],page[10],row[10],a,b,c;
    if(!node_read(vu+ROOT,r)||r[0]!=cc+0x918ec8u||r[2]!=6||
       r[1]!=vu+CHILDREN||r[6]!=tab||!chosen(r,&a)||
       !node_read(a,cat)||cat[4]!=vu+ROOT||cat[5]!=2){note("TREE_SAMPLE_SKIPPED");return;}
    hex("TREE_TAB",tab);hex("CAT",a);hex("CAT_COUNT",cat[2]);hex("CAT_SELECTED",cat[6]);props_dump(cat);
    if(!chosen(cat,&b)||!node_read(b,page)||page[4]!=a||page[5]!=3){note("PAGE_SAMPLE_SKIPPED");return;}
    hex("PAGE",b);hex("PAGE_COUNT",page[2]);hex("PAGE_SELECTED",page[6]);props_dump(page);
    if(!chosen(page,&c)||!node_read(c,row)||row[4]!=b||row[5]!=4){note("ROW_SAMPLE_SKIPPED");return;}
    hex("ROW",c);hex("ROW_COUNT",row[2]);hex("ROW_SELECTED",row[6]);props_dump(row);
    /* Inspect up to six visible siblings of the selected page as well. */
    if(in_data(page[1],4*page[2])){
        for(unsigned i=0;i<page[2]&&i<6;i++){
            u32 arow,rnode[10];
            if(!word(page[1]+4*i,&arow)||arow==c||!node_read(arow,rnode)||rnode[4]!=b||rnode[5]!=4)continue;
            hex("SIBLING_ROW",arow);hex("SIBLING_STATE",rnode[9]);props_dump(rnode);
        }
    }
}
int main(int argc,char**argv){
    signal(1,(void(*)(int))1);signal(2,(void(*)(int))1);signal(15,(void(*)(int))1);
    note("E15_BEGIN");
    if((argc!=1&&(argc!=2||strcmp(argv[1],"restore")))||!preflight()){note("E15_STOP_PREFLIGHT");return 1;}
    hex("E15_EPOCH",epoch0);hex("E15_VU",vu);
    if(argc==2){if(!state_read()||!restore_slot()){note("E15_RESTORE_UNCONFIRMED");return 1;}note("E15_RESTORE_OK");return 0;}
    int old=open(STATE,0);if(old>=0){close(old);note("E15_STOP_ALREADY_TESTED");return 1;}
    if(!install()){note("E15_STOP_INSTALL");return 1;}
    struct e15_marker m;u32 seen=0,req=1,mask=0,trees=0;
    for(int i=0;i<280;i++){
        if(epoch()!=epoch0){note("E15_STOP_EPOCH_CHANGED");return 1;}
        if(rd(mem+PAGE,&m,sizeof(m))&&m.ns<=32){
            if(m.phase==4)break;
            while(seen<m.ns){
                struct e15_sample *s=&m.samples[seen++];
                hex("SAMPLE",seen);hex("TAB",s->tab);hex("CAT_ADDR",s->cat);
                for(int k=0;k<7;k++)hex("CACHE",s->cache[k]);
                hex("FLAGS",s->flags);
                if(s->tab>=1&&s->tab<=6){mask|=1u<<(s->tab-1);if(!(trees&(1u<<(s->tab-1)))){trace_tree(s->tab);trees|=1u<<(s->tab-1);}}
            }
        }
        usleep(250000);
    }
    if(epoch()!=epoch0||!wr(mem+PAGE+4,&req,4)){note("E15_RESTORE_UNCONFIRMED");return 1;}
    note("E15_RESTORE_REQUESTED");
    for(int i=0;i<80;i++){
        if(epoch()!=epoch0){note("E15_STOP_EPOCH_CHANGED");return 1;}
        if(rd(mem+PAGE,&m,sizeof(m))&&m.phase==3)break;
        usleep(250000);
    }
    if(!rd(mem+PAGE,&m,sizeof(m))||m.phase==1){note("E15_STOP_CALLBACK_IN_FLIGHT");return 1;}
    if(!restore_slot()){note("E15_RESTORE_UNCONFIRMED");return 1;}
    note("E15_STOCK_SLOT_VERIFIED");
    hex("E15_PHASE",m.phase);hex("E15_HITS",m.hits);hex("E15_ERROR",m.err);
    hex("E15_STAGE",m.stage);hex("E15_CYCLES",m.cycles);hex("E15_SAMPLES",m.ns);
    hex("E15_TAB_MASK",mask);hex("E15_SELF",m.self);hex("E15_TID",m.tid);hex("E15_RESTORED",m.restored);
    if(m.err||m.cycles!=8||m.stage!=5){note("E15_STOP_PRIVATE_TREE_UNCONFIRMED");return 1;}
    if(m.phase!=3||!m.restored){note("E15_PRIVATE_TREE_OK_EXTERNAL_RESTORE");return 2;}
    note("E15_PASS_PRIVATE_NAV_STOCK_RESTORED");return 0;
}
