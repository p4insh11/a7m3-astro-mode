/* ILCE-7M3 4.03 only. Fixed im.elf identity and fixed verified native slot.
 * Allocate two anonymous pages, publish one callback, recover slot on timeout.
 * No dlopen in a live thread, no actual menu content or firmware setting writes. */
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
extern unsigned char e18_blob_start[],e18_blob_end[],e18_blob_params[];
#define PID 163
#define VU "/usr/lib/viewUnified2.so"
#define LC "/lib/libc-2.11.2.so"
#define OBJ "/usr/lib/libObj.so"
#define CC "/usr/lib/CautionConfig.so"
#define MEM "/proc/163/mem"
#define STATE "/tmp_network/e18.state"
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
    note("E18_STOP_TRACE_RECOVERY_UNCONFIRMED_POWER_CYCLE");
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
    struct state st={0xe180a703u,epoch0,vu,mem};
    int f=open(STATE,1|64|128,0600);if(f<0)return 0;
    int n=write(f,&st,sizeof(st));close(f);return n==(int)sizeof(st);
}
static int state_read(void){
    struct state st;int f=open(STATE,0);if(f<0)return 0;
    int n=read(f,&st,sizeof(st));close(f);
    if(n!=(int)sizeof(st)||st.magic!=0xe180a703u||st.epoch!=epoch0||st.vu!=vu||st.mem<0x10000||st.mem>0x70000000||st.mem%PAGE)return 0;
    mem=st.mem;
    u32 params[9],off=(u32)(e18_blob_params-e18_blob_start);
    return map_ready()&&rd(mem+off,params,sizeof(params))&&params[0]==slot&&params[1]==stock&&params[2]==vu+VPTR&&params[3]==vu+ROOT&&params[4]==mem+PAGE&&params[5]==mem&&params[6]==obj&&params[7]==cc&&params[8]==vu;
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
    if(!word(slot,&x)||x!=stock){note("E18_STOP_SLOT_NOT_STOCK");return 0;}
    if(!remote_sys(192,args,&mem)||mem<0x10000||mem>0x70000000||mem%PAGE){note("E18_STOP_MMAP");return 0;}
    hex("E18_ANON_MAPPING",mem);
    unsigned n=(unsigned)(e18_blob_end-e18_blob_start),off=(unsigned)(e18_blob_params-e18_blob_start);
    if(n>PAGE||off+36>n)return 0;
    for(unsigned i=0;i<n;i++)buf[i]=e18_blob_start[i];
    u32 params[9]={slot,stock,vu+VPTR,vu+ROOT,mem+PAGE,mem,obj,cc,vu};
    for(unsigned i=0;i<36;i++)buf[off+i]=((unsigned char*)params)[i];
    if(!wr(mem,buf,n)||!rd(mem,buf+PAGE,n)||!same(buf,buf+PAGE,n))return 0;
    args[0]=mem;args[1]=mem+n;args[2]=0;args[3]=args[4]=args[5]=0;
    if(!remote_sys(0xf0002,args,&rc)||rc){note("E18_STOP_CACHEFLUSH");return 0;}
    args[0]=mem;args[1]=PAGE;args[2]=5;
    if(!remote_sys(125,args,&rc)||rc){note("E18_STOP_MPROTECT");return 0;}
    if(!map_ready()||!word(mem+PAGE,&x)||x!=0)return 0;
    if(!state_write()){note("E18_STOP_STATE_EXISTS");return 0;}
    if(epoch()!=epoch0||!word(slot,&x)||x!=stock)return 0;
    if(!wr(slot,&mem,4)){restore_slot();return 0;}
    if(!word(slot,&x)||(x!=mem&&x!=stock)){restore_slot();return 0;}
    note("E18_ARMED_TEXT_PREVIEW");return 1;
}
int main(int argc,char**argv){
    signal(1,(void(*)(int))1);signal(2,(void(*)(int))1);signal(15,(void(*)(int))1); /* ignore service-shell HUP */
    note("E18_BEGIN");
    if((argc!=1&&(argc!=2||strcmp(argv[1],"restore")))||!preflight()){note("E18_STOP_PREFLIGHT");return 1;}
    hex("E18_EPOCH",epoch0);hex("E18_VU",vu);
    if(argc==2){if(!state_read()||!restore_slot()){note("E18_RESTORE_UNCONFIRMED");return 1;}note("E18_RESTORE_OK");return 0;}
    /* A state file means this boot was already tested. Never overwrite it. */
    int old=open(STATE,0);if(old>=0){close(old);note("E18_STOP_ALREADY_TESTED");return 1;}
    if(!install()){note("E18_STOP_INSTALL");return 1;}
    struct e18_marker m;int got=0;u32 req=1;
    for(int i=0;i<200;i++){
        if(epoch()!=epoch0){note("E18_STOP_EPOCH_CHANGED");return 1;}
        if(rd(mem+PAGE,&m,sizeof(m))&&(m.phase==2||m.phase==4)){got=m.phase==2;break;}
        usleep(250000);
    }
    if(got){
        note("E18_TEXT_CALLS_COMPLETE");
        for(int i=0;i<100;i++){if(epoch()!=epoch0)return 1;usleep(250000);}
    }
    if(epoch()!=epoch0||!wr(mem+PAGE+4,&req,4)){note("E18_RESTORE_UNCONFIRMED");return 1;}
    note("E18_HIDE_REQUESTED");
    for(int i=0;i<120;i++){
        if(epoch()!=epoch0){note("E18_STOP_EPOCH_CHANGED");return 1;}
        if(rd(mem+PAGE,&m,sizeof(m))&&m.phase==3)break;
        usleep(250000);
    }
    if(!rd(mem+PAGE,&m,sizeof(m))||m.phase==1){note("E18_STOP_CALLBACK_IN_FLIGHT");return 1;}
    if(!restore_slot()){note("E18_RESTORE_UNCONFIRMED");return 1;}
    note("E18_STOCK_SLOT_VERIFIED");
    hex("E18_PHASE",m.phase);hex("E18_HITS",m.hits);hex("E18_ERROR",m.err);
    hex("E18_SELF",m.self);hex("E18_ROW_MASK",m.spare[6]);hex("E18_RESTORE_MASK",m.spare[7]);
    hex("E18_ROW_VISITED",m.spare[8]);hex("E18_ROOT_BEFORE",m.root_before);
    hex("E18_ROOT_AFTER",m.root_after);hex("E18_COUNT_AFTER",m.count_after);
    for(unsigned i=0;i<6;i++)hex("E18_STOCK_LABEL_ID",m.spare[i]);
    if(!got||m.err||m.root_after!=vu+ROOT||m.count_after!=6||m.spare[6]!=63){note("E18_STOP_PREVIEW_UNCONFIRMED");return 1;}
    if(m.phase!=3||!m.restored||m.spare[7]!=63){note("E18_PREVIEW_CALLED_RESTORE_UNCONFIRMED");return 2;}
    note("E18_PASS_LABEL_CALLS_RESTORED");return 0;
}
