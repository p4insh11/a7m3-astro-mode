/* ILCE-7M3 4.03 only. Native ASTRO seventh-category RAM prototype installer.
 * Builds a private 7-node branch and a manager vtable copy in an anonymous
 * data page; blob hooks publish it inside the stock widget update callback and
 * restore the stock six-category root/hooks on exit. No persistent writes. */
#include "preview.h"
#include "root_contract.h"
#include "e25_lifecycle.inc"
#include "module_backend.h"
typedef void FILE;
extern FILE *fopen(const char*,const char*);
extern char *fgets(char*,int,FILE*);
extern int fclose(FILE*),sscanf(const char*,const char*,...);
extern int strcmp(const char*,const char*);
extern char *strstr(const char*,const char*);
extern unsigned long strtoul(const char*,char**,int);
extern int open(const char*,int,...),close(int),read(int,void*,unsigned),write(int,const void*,unsigned);
extern int pread(int,void*,unsigned,long),pwrite(int,const void*,unsigned,long);
extern int system(const char*);
extern int waitpid(int,int*,int),usleep(unsigned),kill(int,int),getpid(void);
extern long ptrace(int,...);
extern void _exit(int) __attribute__((noreturn));
extern void (*signal(int,void(*)(int)))(int);
extern unsigned char e25_blob_start[],e25_blob_end[],e25_blob_params[],e25_render_start[],e25_close_start[];
extern unsigned char e25_blob_params_end[],e25_label_entry[];
static u32 trial_label_original;
extern unsigned char e25_mgr_get_entry[],e25_mgr_disable_entry[],e25_mgr_valdisable_entry[],e25_mgr_set_entry[],e25_mgr_exec_entry[];
extern unsigned char e25_icon_code_start[],e25_icon_code_end[],e25_icon_helper[];
#define PID 163
#define VU "/usr/lib/viewUnified2.so"
#define LC "/lib/libc-2.11.2.so"
#define OBJ "/usr/lib/libObj.so"
#define CC "/usr/lib/CautionConfig.so"
#define MEM "/proc/163/mem"
#define STATE "/tmp_network/e25.state"
#define PAGE 4096u
#define MARKER_STATE_SIZE __builtin_offsetof(struct e25_marker,trace_head)
#define SLOT 0x87b6f8u
#define STOCK 0x21fd8fu
#define VPTR 0x87b600u
#define ROOT 0xa673dcu
#define VPTR2 0x87b778u
#define LAYOUTID 0xaadca2c7u
#define RSLOT 0x8d5644u
#define RSTOCK 0x58308du
#define CSLOT 0x87b6e4u
#define CSTOCK 0x21e375u
#define MGR 0xa61c18u
#define MGRSTOCK 0x87f720u
#define VU_CAT_TEMPLATE 0x64f51cu
#define VU_PAGE_TEMPLATE 0x64302cu
#define CC_ROW0_TEMPLATE 0x8aa284u
#define CC_ROW1_TEMPLATE 0x855790u
#define CC_OPTOFF_TEMPLATE 0x869594u
#define CC_OPTON_TEMPLATE 0x7e852cu
#define SVC 0x24f78u
enum {ATTACH=16,DETACH=17,GETREGS=12,SETREGS=13,GETVFP=27,SETVFP=28,SYSCALL=24,SETOPTIONS=0x4200};
struct regs {u32 r[18];};
struct vfp {unsigned char b[264];} __attribute__((aligned(8)));
struct state {u32 magic,epoch,vu,mem;};
static u32 epoch0,vu,lc,obj,cc,mem,slot,stock;
static int fd=-1;
static unsigned char buf[8192];
static const u32 mgr_slot_off[7]={0x0cu,0x24u,0x2cu,0x34u,0x38u,0x44u,0x54u};
static const u32 mgr_slot_stock[7]={0x2f2a2bu,0x2f28e9u,0x2f28d1u,0x2f28a1u,0x2f2889u,0x2f2845u,0x2f27cdu};
_Static_assert(sizeof(struct e25_params)==56,"assembly parameter size");
_Static_assert(__builtin_offsetof(struct e25_params,stock)==4,"event stock offset");
_Static_assert(__builtin_offsetof(struct e25_params,renderstock)==36,"render stock offset");
_Static_assert(__builtin_offsetof(struct e25_params,closestock)==48,"close stock offset");
_Static_assert(__builtin_offsetof(struct e25_params,close_stage_addr)==52,"close stage offset");
_Static_assert(__builtin_offsetof(struct e25_marker,request)==4,"request offset");
_Static_assert(sizeof(struct e25_node)==40,"node size");
_Static_assert(sizeof(struct e25_prop)==12,"prop size");
_Static_assert(sizeof(struct e25_props)==8,"props size");
_Static_assert(sizeof(struct e25_native)<=PAGE,"native page overflow");
_Static_assert(sizeof(struct e25_marker)<=PAGE,"marker page overflow");
_Static_assert(PAGE==E25_PAGE,"page size mismatch");
_Static_assert(E25_ICON_CODE_PAGE==3u&&E25_ICON_TOTAL_PAGES==E25_ICON_CODE_PAGE+1u,
               "helper page must follow native data");
static const unsigned char render_sig[]={0x00,0xf5,0xc0,0x33,0x03,0xf5,0xd4,0x73,0xb0,0xb5,0x04,0x46,0x1a,0x78,0x00,0xaf,0x1a,0xb1,0x00,0x22,0x1a,0x70,0xff,0xf7};
static const unsigned char signature[]={0xb0,0xb5,0x04,0x46,0x00,0xaf,0x7a,0x29,0x00,0xf2,0xa8,0x82,0xdf,0xe8,0x11,0xf0,0x7b,0x00,0x7f,0x00,0x83,0x00,0x87,0x00};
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
    p+=13;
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
        if(!strcmp(path,VU)&&a>=0x10000&&b>a+RSTOCK){vu=a;rx=1;}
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
    note("E25_STOP_TRACE_RECOVERY_UNCONFIRMED_POWER_CYCLE");
    for(;;)kill(getpid(),19);
}
static int remote_sys(u32 nr,const u32 args[6],u32*out){
    struct regs orig,r,v;struct vfp vf={{0}},vv={{0}};
    int s=0,changed=0,ok=0;
    if(epoch()!=epoch0||!tr(ATTACH,0))return 0;
    if(!stop_wait(&s)){
        note("E25_WD_ATTACH_WAIT");
        if(!tr(DETACH,0))note("E25_WD_ATTACH_DETACH_UNCONFIRMED");
        return 0;
    }
    if(s!=19){if(!tr(DETACH,(void*)(u32)s))hold();return 0;}
    if(!tr(GETREGS,&orig)||!tr(GETVFP,&vf)||(orig.r[16]&31u)!=16u)goto detach;
    r=orig;for(int i=0;i<6;i++)r.r[i]=args[i];
    r.r[7]=nr;r.r[15]=lc+SVC;r.r[16]&=~0x0700fc20u;r.r[17]=~0u;
    if(!tr(SETOPTIONS,(void*)1))goto detach;
    changed=1;
    if(!tr(SETREGS,&r))goto restore;
    for(int i=0;i<2;i++){
        if(!tr(SYSCALL,0))goto restore;
        if(!stop_wait(&s)){
            note("E25_WD_TRACE_WAIT");
            goto restore;
        }
        if(s!=133||!tr(GETREGS,&v)||v.r[15]!=lc+SVC+4||v.r[7]!=nr)goto restore;
    }
    *out=v.r[0];ok=1;
restore:
    if(changed){
        int restored=0;
        for(int i=0;i<3;i++){
            if(tr(SETVFP,&vf)&&tr(SETREGS,&orig)&&tr(GETREGS,&v)&&tr(GETVFP,&vv)&&
               same(&orig,&v,72)&&same(&vf,&vv,260)){restored=1;break;}
        }
        if(!restored)hold();
    }
detach:
    if(!tr(DETACH,(void*)(u32)((s!=19&&s!=133)?s:0)))hold();
    return ok&&epoch()==epoch0;
}
static int preflight_fail(const char*stage){
    note("E25_PREFLIGHT_FAIL");
    note(stage);
    return 0;
}
static u32 uptime_sec(void);
static u32 root_snapshot[10], child_snapshot[6];
static int mapped_node_data(u32 ptr,u32 size,int writable){
    char line[512],perm[5];
    u32 lo,hi;
    if((ptr&3u)||ptr<0x10000u||ptr>0x70000000u-size)return 0;
    FILE*f=fopen("/proc/163/maps","r");
    if(!f)return 0;
    int ok=0;
    while(fgets(line,sizeof(line),f)){
        if(sscanf(line,"%x-%x %4s",&lo,&hi,perm)==3&&
           (!strcmp(perm,"rw-p")||(!writable&&!strcmp(perm,"r--p")))&&
           ptr>=lo&&ptr+size<=hi){ok=1;break;}
    }
    fclose(f);
    return ok;
}
static const char *discover_root(u32 r[10],u32 kids[6],int *root_read,int *table_read){
    u32 verify[10],kids_again[6];
    *root_read=*table_read=0;
    if(!mapped_node_data(vu+ROOT,40,1))return "ROOT_MAP";
    *root_read=rd(vu+ROOT,r,40);
    if(!*root_read)return "ROOT_READ";
    if(r[0]!=cc+0x918ec8u)return "ROOT_VPTR";
    if(!mapped_node_data(r[1],24,0))return "TABLE_MAP";
    *table_read=rd(r[1],kids,24);
    if(!*table_read)return "TABLE_READ";
    if(!e25_root_header(r,cc+0x918ec8u))return "ROOT_HEADER";
    for(int i=0;i<6;i++){
        u32 node[5];
        if(!mapped_node_data(kids[i],sizeof(node),0)||!rd(kids[i],node,sizeof(node)))
            return "CHILD_READ";
        if(node[0]!=r[0]||node[4]!=vu+ROOT)return "CHILD_IDENTITY";
        for(int j=0;j<i;j++)if(kids[j]==kids[i])return "CHILD_DUPLICATE";
    }
    if(!rd(r[1],kids_again,24)||!rd(vu+ROOT,verify,40))return "RECHECK_READ";
    if(!same(kids,kids_again,24)||!same(r,verify,40))return "UNSTABLE";
    return 0;
}
static int wait_root(u32 start){
    u32 last[10]={0},last_kids[6]={0};
    int have=0;
    const char *previous=0;
    note("E25_DISC_WAIT_ROOT");
    for(unsigned i=0;i<180;i++){
        u32 now=uptime_sec();
        if(!now||now-start>=45u||epoch()!=epoch0)return 0;
        u32 r[10]={0},kids[6]={0};
        int root_read,table_read;
        const char *failure=discover_root(r,kids,&root_read,&table_read);
        if(failure&&(!previous||strcmp(previous,failure))){note("E25_DISC_FAIL");note(failure);}
        previous=failure;
        if(!have||!same(r,last,40)||!same(kids,last_kids,24)){
            if(root_read)for(unsigned j=0;j<10;j++){
                hex("E25_DISC_ROOT_INDEX",j);hex("E25_DISC_ACTUAL",r[j]);last[j]=r[j];
            }
            if(table_read)for(unsigned j=0;j<6;j++){
                hex("E25_DISC_CHILD_INDEX",j);hex("E25_DISC_ACTUAL",kids[j]);
                last_kids[j]=kids[j];
            }
            have=1;
        }
        if(!failure){
            for(unsigned j=0;j<10;j++)root_snapshot[j]=r[j];
            for(unsigned j=0;j<6;j++)child_snapshot[j]=kids[j];
            note("E25_DISC_ROOT_READY");
            return 1;
        }
        usleep(250000);
    }
    return 0;
}
static short tab_rect[4];
static int discover_tab_rect(void){
    short layouts[2][7][4];
    if(!rd(vu+0x790db4u,layouts[0],sizeof(layouts[0]))||
       !rd(vu+0x790e34u,layouts[1],sizeof(layouts[1]))||
       !same(layouts[0],layouts[1],sizeof(layouts[0])))return 0;
    for(unsigned i=0;i<6;i++){
        const short *r=layouts[0][i];
        if(r[0]!=17+86*(int)i||r[1]!=0||r[2]!=91||r[3]!=66)return 0;
    }
    const short *reserved=layouts[0][6];
    if(reserved[0]||reserved[1]||reserved[2]||reserved[3])return 0;
    const short *previous=layouts[0][5];
    tab_rect[0]=(short)(previous[0]+86);
    for(unsigned i=1;i<4;i++)tab_rect[i]=previous[i];
    note("E25_DISC_TAB_LAYOUT");
    return 1;
}
static int disc_word(const char*stage,u32 addr,u32 expected){
    u32 actual=0;
    int ok=word(addr,&actual);
    note(stage);
    hex("E25_DISC_READ_OK",(u32)ok);
    hex("E25_DISC_ACTUAL",actual);
    hex("E25_DISC_EXPECTED",expected);
    return ok&&actual==expected;
}
static int preflight(int discover_only){
    u32 mgrv;
    unsigned char sig[sizeof(signature)>sizeof(render_sig)?sizeof(signature):sizeof(render_sig)];
    epoch0=epoch();
    if(!epoch0)return preflight_fail("EPOCH");
    if(!get_maps())return preflight_fail("MAPS");
    slot=vu+SLOT;stock=vu+STOCK;
    if(!file_id(VU,10854816u,0xce4f06d8u))return preflight_fail("FILE_VU");
    if(!file_id(LC,984292u,0x66a3611eu))return preflight_fail("FILE_LIBC");
    if(!file_id(OBJ,19825508u,0x28c5b5abu))return preflight_fail("FILE_OBJ");
    if(!file_id(CC,10206464u,0xfb61b21fu))return preflight_fail("FILE_CC");
    fd=open(MEM,discover_only?0:2);
    if(fd<0)return preflight_fail("MEM_OPEN");
    if(epoch()!=epoch0)return preflight_fail("EPOCH_CHANGED");
    if(!disc_word("E25_DISC_SVC",lc+SVC,0xef000000u))return preflight_fail("SVC");
    if(!rd(stock-1,sig,sizeof(signature))||!same(sig,signature,sizeof(signature)))return preflight_fail("EVENT_SIGNATURE");
    if(!disc_word("E25_DISC_EVENT",slot,stock))return preflight_fail("EVENT_SLOT");
    if(!disc_word("E25_DISC_RENDER",vu+RSLOT,vu+RSTOCK))return preflight_fail("RENDER_SLOT");
    if(!rd(vu+RSTOCK-1,sig,sizeof(render_sig))||!same(sig,render_sig,sizeof(render_sig)))return preflight_fail("RENDER_SIGNATURE");
    if(!disc_word("E25_DISC_CLOSE",vu+CSLOT,vu+CSTOCK))return preflight_fail("CLOSE_SLOT");
    for(int i=0;i<7;i++){
        if(!disc_word("E25_DISC_MANAGER_SLOT",vu+MGRSTOCK+mgr_slot_off[i],vu+mgr_slot_stock[i])){
            hex("E25_PREFLIGHT_INDEX",(u32)i);
            return preflight_fail("MANAGER_SLOT");
        }
    }
    if(!word(vu+MGR,&mgrv))return preflight_fail("MANAGER_READ");
    if(mgrv!=0&&mgrv!=vu+MGRSTOCK)return preflight_fail("MANAGER_VPTR");
    return 1;
}
static int map_ready(void){
    char l[512],perm[5],path[256];u32 a,b,off;int code=0,data=0,icode=0;
    FILE*f=fopen("/proc/163/maps","r");if(!f)return 0;
    while(fgets(l,sizeof(l),f)){
        path[0]=0;
        int n=sscanf(l,"%x-%x %4s %x %*s %*s %255s",&a,&b,perm,&off,path);
        if(n!=4||off!=0)continue;
        if(a<=mem&&b>=mem+PAGE&&!strcmp(perm,"r-xp"))code=1;
        if(a<=mem+PAGE&&b>=mem+3*PAGE&&!strcmp(perm,"rw-p"))data=1;
        if(a<=mem+E25_ICON_CODE_PAGE*PAGE&&b>=mem+(E25_ICON_CODE_PAGE+1u)*PAGE&&!strcmp(perm,"r-xp"))icode=1;
    }
    fclose(f);return code&&data&&icode;
}
static int copy_verify(u32 addr,const unsigned char*src,unsigned n){
    unsigned pos=0,c;
    while(pos<n){
        c=n-pos;if(c>sizeof(buf))c=sizeof(buf);
        for(unsigned i=0;i<c;i++)buf[i]=src[pos+i];
        if(!wr(addr+pos,buf,c))return 0;
        pos+=c;
    }
    pos=0;
    while(pos<n){
        c=n-pos;if(c>sizeof(buf))c=sizeof(buf);
        if(!rd(addr+pos,buf,c))return 0;
        for(unsigned i=0;i<c;i++)if(buf[i]!=src[pos+i])return 0;
        pos+=c;
    }
    return 1;
}
static int state_write(void){
    struct state st={0xe25ba703u,epoch0,vu,mem};
    int f=open(STATE,1|64|128,0600);if(f<0)return 0;
    int n=write(f,&st,sizeof(st));close(f);return n==(int)sizeof(st);
}
static int restore_one(u32 address,u32 original,u32 hook){
    u32 x;
    if(epoch()!=epoch0||!word(address,&x))return 0;
    if(x==original)return 1;
    if(x!=hook)return 0;
    return wr(address,&original,4)&&word(address,&x)&&x==original;
}
static int trial_label_stock(void){
    u32 value;
    return word(vu+E25_LABEL_GOT,&value)&&
           e25_label_value_ok(trial_label_original,value,vu+0x157824u,obj+0x10dcc5u);
}
#define ASSET(name) extern unsigned char name##_start[],name##_end[]
ASSET(bulb_on);ASSET(bulb_off);ASSET(lim28_on);ASSET(lim28_off);ASSET(worker);
extern const u32 lim28_embedded;
static int asset(const char*path,const unsigned char*a,const unsigned char*b){
    unsigned n=(unsigned)(b-a),pos=0;u32 h=2166136261u;
    for(unsigned i=0;i<n;i++)h=(h^a[i])*16777619u;
    int f=open(path,1|64|128,0600);if(f<0)return 0;
    while(pos<n){int w=write(f,a+pos,n-pos);if(w<=0){close(f);return 0;}pos+=(unsigned)w;}
    if(close(f))return 0;
    return file_id(path,n,h);
}
static int assets(void){
    if(!lim28_embedded)note("E25_LIM28_MODULES_PENDING");
    else if(!asset("/tmp_network/a7m3_lim28_on.ko",lim28_on_start,lim28_on_end)||
            !asset("/tmp_network/a7m3_lim28_off.ko",lim28_off_start,lim28_off_end))return 0;
    return asset("/tmp_network/a7m3_bulb14_on.ko",bulb_on_start,bulb_on_end)&&
        asset("/tmp_network/a7m3_bulb14_off.ko",bulb_off_start,bulb_off_end)&&
        asset("/tmp_network/e25_worker.sh",worker_start,worker_end);
}
static int status(u32 actual,u32 error){
    return epoch()==epoch0&&wr(mem+PAGE+__builtin_offsetof(struct e25_marker,actual),&actual,4)&&
        wr(mem+PAGE+__builtin_offsetof(struct e25_marker,backend_error),&error,4);
}
static int backend(u32 feature,int on){
    if(epoch()!=epoch0)return 3;
    int bulb=feature==E25_BULB_BIT;
    if(!bulb&&!lim28_embedded){
        note("E25_STOP_LIM28_MODULES_PENDING");return 2;
    }
    const char *cmd=bulb?(on?"/bin/busybox sh /tmp_network/e25_worker.sh bulb_on":"/bin/busybox sh /tmp_network/e25_worker.sh bulb_off"):
        (on?"/bin/busybox sh /tmp_network/e25_worker.sh lim28_on":"/bin/busybox sh /tmp_network/e25_worker.sh lim28_off");
    note(cmd);
    int rc=system(cmd);
    rc=(rc<0||(rc&255))?3:(int)((unsigned)rc>>8);
    hex(bulb?"E25_BULB_RESULT":"E25_LIM28_RESULT",(u32)rc);
    if(rc)note(bulb?"E25_STOP_BULB_BACKEND":"E25_STOP_LIM28_BACKEND");
    return rc;
}
static u32 hook_addr(const unsigned char*a){return mem+(u32)(a-e25_blob_start);}
static u32 fake_vtbl_addr(void){return mem+2*PAGE+(u32)__builtin_offsetof(struct e25_native,fake_vtbl);}
static int hook_ok(void){
    u32 a,b,c,mgr,fake;struct e25_native nv;
    if(epoch()!=epoch0)return 0;
    if(!word(slot,&a)||a!=mem)return 0;
    if(!word(vu+RSLOT,&b)||b!=hook_addr(e25_render_start))return 0;
    if(!word(vu+CSLOT,&c)||c!=hook_addr(e25_close_start))return 0;
    if(!rd(mem+2*PAGE,&nv,sizeof(nv)))return 0;
    if(nv.icon_ops!=mem+E25_ICON_CODE_PAGE*PAGE+(u32)(e25_icon_helper-e25_icon_code_start))return 0;
    if(!word(vu+MGR,&mgr))return 0;
    fake=fake_vtbl_addr();
    if(mgr==fake)return 1;
    if(nv.flags&E25_NF_MGR_PATCHED){
        u32 flags;
        /* Re-read after observing the stock pointer. The first snapshot may
         * have preceded the root and manager handoff in close_pre. */
        if(mgr!=vu+MGRSTOCK||!(nv.flags&E25_NF_CLOSE_STOCK)||
           !word(mem+2*PAGE+__builtin_offsetof(struct e25_native,flags),&flags)||
           (flags&(E25_NF_CLOSE_STOCK|E25_NF_DEFER_WIDGET|E25_NF_PUBLISHED))!=
               (E25_NF_CLOSE_STOCK|E25_NF_DEFER_WIDGET))return 0;
    }
    if(mgr!=0&&mgr!=vu+MGRSTOCK)return 0;
    return 1;
}


static int prop_patch(struct e25_prop*p,int n,int key,u32 value){
    for(int i=0;i<n;i++)if(p[i].key==key){p[i].value=value;return 1;}
    return 0;
}
static int prop_check(const struct e25_prop*p,int n,int key,u32 type,u32 value){
    for(int i=0;i<n;i++)if(p[i].key==key)return p[i].type==type&&p[i].value==value;
    return 0;
}
static int prop_load(u32 addr,struct e25_prop*p,int n){
    return rd(addr,p,(unsigned)(12*n));
}
static void build_native(struct e25_native*nv,u32*stockkids,u32 close_flags){
    unsigned char*b=(unsigned char*)nv;
    for(unsigned i=0;i<sizeof(*nv);i++)b[i]=0;
    u32 base2=mem+2*PAGE;
    nv->magic=0x4532354eu;
    nv->flags=E25_NF_READY|close_flags;
    nv->root=vu+ROOT;
    nv->stock_children=root_snapshot[1];
    nv->stock_depth=root_snapshot[5];
    nv->last_cat=root_snapshot[6];
    nv->root_publish_selection=root_snapshot[6];
    for(unsigned i=0;i<4;i++)nv->icon_rect[i]=tab_rect[i];
    for(int i=0;i<6;i++)nv->top[i]=stockkids[i];
    struct e25_prop*cat=nv->cat_pr,*page=nv->page_pr,*row0=nv->row0_pr,*row1=nv->row1_pr;
    struct e25_prop*off=&nv->opt_pr[0][0],*on=&nv->opt_pr[1][0];
    if(!prop_load(vu+VU_CAT_TEMPLATE,cat,6)||!prop_patch(cat,6,0x13,0))return;
    if(!prop_load(vu+VU_PAGE_TEMPLATE,page,6))return;
    if(!prop_load(cc+CC_ROW0_TEMPLATE,row0,5)||!prop_check(row0,5,0x0b,1,2)||!prop_check(row0,5,0x0c,1,0)||!prop_patch(row0,5,0x0e,E25_EXT_BULB))return;
    if(!prop_load(cc+CC_ROW1_TEMPLATE,row1,5)||!prop_check(row1,5,0x0b,1,2)||!prop_check(row1,5,0x0c,1,0)||!prop_patch(row1,5,0x0e,E25_EXT_LIM28))return;
    if(!prop_load(cc+CC_OPTOFF_TEMPLATE,off,6)||!prop_load(cc+CC_OPTON_TEMPLATE,on,6))return;
    for(int i=0;i<6;i++){
        if(off[i].key==0x0f||off[i].key==0x10)off[i].value=0;
        if(on[i].key==0x0f||on[i].key==0x10)on[i].value=1;
    }
    if(!prop_check(off,6,0x0f,1,0)||!prop_check(off,6,0x10,1,0)||
       !prop_check(on,6,0x0f,1,1)||!prop_check(on,6,0x10,1,1))return;
    if(close_flags&E25_NF_TEXT_TRIAL){
        nv->text_original=trial_label_original;
        nv->text_entry=hook_addr(e25_label_entry);
        nv->text_guard=E25_TEXT_CLOSED;
        if(!prop_check(row0,5,0,0,0x0204ee66u)||!prop_check(row1,5,0,0,0x0204f254u))return;
        nv->label_ids[0]=0x0204ee66u;nv->label_ids[1]=0x0204f254u;
        if(!prop_patch(row0,5,0,E25_TEXT_TITLE_BASE)||!prop_patch(row1,5,0,E25_TEXT_TITLE_BASE+1u))return;
    }
    for(int k=2;k<4;k++)for(int i=0;i<6;i++){
        nv->opt_pr[k][i]=nv->opt_pr[k&1][i];
    }
    u32 cat_addr=base2+(u32)__builtin_offsetof(struct e25_native,cat);
    u32 page_addr=base2+(u32)__builtin_offsetof(struct e25_native,page);
    u32 row_addr[2]={base2+(u32)__builtin_offsetof(struct e25_native,row0),
                     base2+(u32)__builtin_offsetof(struct e25_native,row1)};
    u32 opt_addr[4];
    for(int i=0;i<4;i++)opt_addr[i]=base2+(u32)__builtin_offsetof(struct e25_native,opt)+(u32)(i*sizeof(struct e25_node));
    u32 cat_kids=base2+(u32)__builtin_offsetof(struct e25_native,cat_kids);
    u32 page_kids=base2+(u32)__builtin_offsetof(struct e25_native,page_kids);
    u32 row0_kids=base2+(u32)__builtin_offsetof(struct e25_native,row0_kids);
    u32 row1_kids=base2+(u32)__builtin_offsetof(struct e25_native,row1_kids);
    nv->top[6]=cat_addr;
    nv->cat_kids[0]=page_addr;
    nv->page_kids[0]=row_addr[0];nv->page_kids[1]=row_addr[1];
    nv->row0_kids[0]=opt_addr[0];nv->row0_kids[1]=opt_addr[1];
    nv->row1_kids[0]=opt_addr[2];nv->row1_kids[1]=opt_addr[3];
    u32 cat_pd=base2+(u32)__builtin_offsetof(struct e25_native,cat_pd);
    u32 page_pd=base2+(u32)__builtin_offsetof(struct e25_native,page_pd);
    u32 row0_pd=base2+(u32)__builtin_offsetof(struct e25_native,row0_pd);
    u32 row1_pd=base2+(u32)__builtin_offsetof(struct e25_native,row1_pd);
    nv->cat_pd.records=base2+(u32)__builtin_offsetof(struct e25_native,cat_pr);nv->cat_pd.count=6;
    nv->page_pd.records=base2+(u32)__builtin_offsetof(struct e25_native,page_pr);nv->page_pd.count=6;
    nv->row0_pd.records=base2+(u32)__builtin_offsetof(struct e25_native,row0_pr);nv->row0_pd.count=5;
    nv->row1_pd.records=base2+(u32)__builtin_offsetof(struct e25_native,row1_pr);nv->row1_pd.count=5;
    for(int i=0;i<4;i++){
        nv->opt_pd[i].records=base2+(u32)__builtin_offsetof(struct e25_native,opt_pr)+(u32)(i*6*12);
        nv->opt_pd[i].count=6;
    }
    nv->cat=(struct e25_node){cc+0x918ec8u,cat_kids,1,cat_pd,vu+ROOT,2,1,7,7,1};
    nv->page=(struct e25_node){cc+0x918ec8u,page_kids,2,page_pd,cat_addr,3,1,1,1,1};
    nv->row0=(struct e25_node){cc+0x918ec8u,row0_kids,2,row0_pd,page_addr,4,1,1,1,1};
    nv->row1=(struct e25_node){cc+0x918ec8u,row1_kids,2,row1_pd,page_addr,4,1,2,2,1};
    for(int i=0;i<4;i++){
        u32 parent=row_addr[i>>1];
        int sr=(i&1)+1;
        nv->opt[i]=(struct e25_node){cc+0x918ec8u,0,0,base2+(u32)__builtin_offsetof(struct e25_native,opt_pd)+(u32)(i*8),parent,5,0,(u32)sr,(u32)sr,1};
    }
    for(int i=0;i<24;i++)if(!word(vu+MGRSTOCK+(u32)i*4,&nv->fake_vtbl[i]))return;
    u32*ft=nv->fake_vtbl;
    ft[0x0cu/4]=hook_addr(e25_mgr_get_entry);
    ft[0x34u/4]=hook_addr(e25_mgr_disable_entry);
    ft[0x38u/4]=hook_addr(e25_mgr_valdisable_entry);
    ft[0x44u/4]=hook_addr(e25_mgr_set_entry);
    ft[0x54u/4]=hook_addr(e25_mgr_exec_entry);
    nv->stock_vtbl=vu+MGRSTOCK;
    nv->mgr=vu+MGR;
    nv->bulb_val=0;nv->lim28_val=0;
    nv->icon_ops=mem+E25_ICON_CODE_PAGE*PAGE+(u32)(e25_icon_helper-e25_icon_code_start);
}
static int install(u32 close_flags){
    u32 x,rc,args[6]={0x30000000u,E25_ICON_TOTAL_PAGES*PAGE,3,0x22,~0u,0};
    if(!word(slot,&x)||x!=stock){note("E25_STOP_SLOT_NOT_STOCK");return 0;}
    if(!word(vu+RSLOT,&x)||x!=vu+RSTOCK){note("E25_STOP_RENDER_SLOT");return 0;}
    if(!word(vu+CSLOT,&x)||x!=vu+CSTOCK){note("E25_STOP_CLOSE_SLOT");return 0;}
    unsigned n=(unsigned)(e25_blob_end-e25_blob_start);
    unsigned off=(unsigned)(e25_blob_params-e25_blob_start);
    if(!n||n>PAGE||(off&3u)||off>n||n-off<sizeof(struct e25_params)||
       (unsigned)(e25_blob_params_end-e25_blob_params)!=sizeof(struct e25_params)){
        note("E25_STOP_BLOB_PAYLOAD");return 0;
    }
    unsigned ic=(unsigned)(e25_icon_code_end-e25_icon_code_start);
    unsigned icon_off=(unsigned)(e25_icon_helper-e25_icon_code_start);
    if(!ic||ic>PAGE||
       !(icon_off&1u)||(icon_off&~1u)>=ic){
        note("E25_STOP_ICON_PAYLOAD");return 0;
    }
    if(!remote_sys(192,args,&mem)||mem<0x10000||mem>0x70000000||mem%PAGE){note("E25_STOP_MMAP");return 0;}
    hex("E25_ANON_MAPPING",mem);
    for(unsigned i=0;i<n;i++)buf[i]=e25_blob_start[i];
    u32 rh=hook_addr(e25_render_start);
    struct e25_params params={slot,stock,vu+VPTR,vu+ROOT,mem+PAGE,mem,obj,cc,vu,vu+RSTOCK,vu+RSLOT,rh,vu+CSTOCK,mem+PAGE+__builtin_offsetof(struct e25_marker,close_stage)};
    for(unsigned i=0;i<sizeof(params);i++)buf[off+i]=((unsigned char*)&params)[i];
    if(!wr(mem,buf,n)||!rd(mem,buf+PAGE,n)||!same(buf,buf+PAGE,n))return 0;
    u32 icon_page=mem+E25_ICON_CODE_PAGE*PAGE;
    u32 icon_fn=icon_page+icon_off;
    if(!copy_verify(icon_page,e25_icon_code_start,ic)){note("E25_STOP_ICON_CODE");return 0;}
    args[0]=mem;args[1]=mem+n;args[2]=0;args[3]=args[4]=args[5]=0;
    if(!remote_sys(0xf0002,args,&rc)||rc){note("E25_STOP_CACHEFLUSH");return 0;}
    args[0]=icon_page;args[1]=icon_page+ic;args[2]=0;args[3]=args[4]=args[5]=0;
    if(!remote_sys(0xf0002,args,&rc)||rc){note("E25_STOP_ICON_CACHEFLUSH");return 0;}
    args[0]=mem;args[1]=PAGE;args[2]=5;
    if(!remote_sys(125,args,&rc)||rc){note("E25_STOP_MPROTECT");return 0;}
    args[0]=icon_page;args[1]=PAGE;args[2]=5;
    if(!remote_sys(125,args,&rc)||rc){note("E25_STOP_ICON_MPROTECT");return 0;}
    if(!map_ready()||!word(mem+PAGE,&x)||x!=0)return 0;
    struct e25_native nv;
    if((close_flags&E25_NF_TEXT_TRIAL)&&
       (!mapped_node_data(vu+E25_LABEL_GOT,4,1)||!word(vu+E25_LABEL_GOT,&trial_label_original)||
        (trial_label_original!=obj+0x10dcc5u&&trial_label_original!=vu+0x157824u))){
        note("E25_STOP_TEXT_TRIAL_ID");return 0;
    }
    build_native(&nv,child_snapshot,close_flags);
    if(nv.magic!=0x4532354eu||nv.cat.count!=1||nv.page.count!=2||nv.row0.count!=2||nv.row1.count!=2||
       nv.cat.srnum!=7||nv.cat.props!=mem+2*PAGE+(u32)__builtin_offsetof(struct e25_native,cat_pd)||
       nv.icon_ops!=icon_fn||
       ((close_flags&E25_NF_TEXT_TRIAL)&&!nv.label_ids[1])||
       nv.fake_vtbl[0x0cu/4]!=hook_addr(e25_mgr_get_entry)||nv.fake_vtbl[0x44u/4]!=hook_addr(e25_mgr_set_entry)){
        note("E25_STOP_NATIVE_TEMPLATE");return 0;
    }
    u32 base2=mem+2*PAGE;
    struct e25_native back;
    if(!wr(base2,&nv,sizeof(nv))||!rd(base2,&back,sizeof(back))||!same(&nv,&back,sizeof(nv))){note("E25_STOP_NATIVE_PAGE");return 0;}
    struct e25_lifecycle lc0;
    e25_init(&lc0);
    u32 lcaddr=mem+PAGE+(u32)__builtin_offsetof(struct e25_marker,lc);
    if(!wr(lcaddr,&lc0,sizeof(lc0))||!rd(lcaddr,&back,sizeof(lc0))||!same(&lc0,&back,sizeof(lc0))){note("E25_STOP_LC_INIT");return 0;}
    if(!state_write()){note("E25_STOP_STATE_EXISTS");return 0;}
    u32 ch=hook_addr(e25_close_start);
    if(!word(slot,&x)||x!=stock||!word(vu+RSLOT,&x)||x!=vu+RSTOCK||!word(vu+CSLOT,&x)||x!=vu+CSTOCK){note("E25_STOP_SLOT_CHANGED");return 0;}
    u32 request_addr=mem+PAGE+__builtin_offsetof(struct e25_marker,request);
    u32 install_gate=2u;
    if(!wr(request_addr,&install_gate,4)||!word(request_addr,&x)||x!=install_gate){
        note("E25_STOP_INSTALL_GATE");return 0;
    }
    note("E25_INSTALL_HOOKS_BEGIN");
    if(!wr(vu+CSLOT,&ch,4)||!word(vu+CSLOT,&x)||x!=ch){
        restore_one(vu+CSLOT,vu+CSTOCK,ch);note("E25_STOP_CLOSE_HOOK");return 0;
    }
    if(!wr(vu+RSLOT,&rh,4)||!word(vu+RSLOT,&x)||x!=rh){
        restore_one(vu+RSLOT,vu+RSTOCK,rh);restore_one(vu+CSLOT,vu+CSTOCK,ch);note("E25_STOP_RENDER_HOOK");return 0;
    }
    if(!wr(slot,&mem,4)||!word(slot,&x)||x!=mem){
        restore_one(slot,stock,mem);restore_one(vu+RSLOT,vu+RSTOCK,rh);restore_one(vu+CSLOT,vu+CSTOCK,ch);
        note("E25_STOP_EVENT_HOOK");return 0;
    }
    install_gate=0;
    if(!wr(request_addr,&install_gate,4)||!word(request_addr,&x)||x){
        note("E25_STOP_INSTALL_RELEASE_UNCONFIRMED_POWER_CYCLE");return 0;
    }
    note("E25_ARMED_NATIVE_MENU");return 1;
}
static u32 uptime_sec(void){
    char line[80];FILE*f=fopen("/proc/uptime","r");if(!f)return 0;
    int ok=fgets(line,sizeof(line),f)!=0;fclose(f);
    return ok?(u32)strtoul(line,0,10):0;
}
static int check_root_stock(void){
    u32 r[10],kids[6];
    if(!rd(vu+ROOT,r,40)||r[0]!=cc+0x918ec8u||r[1]!=root_snapshot[1]||r[2]!=6u||r[5]!=root_snapshot[5]||r[6]<1u||r[6]>6u)return 0;
    if(!rd(root_snapshot[1],kids,sizeof(kids)))return 0;
    for(int i=0;i<6;i++)if(kids[i]!=child_snapshot[i])return 0;
    return 1;
}
static int session_stock(void){
    u32 mgr;
    return hook_ok()&&check_root_stock()&&word(vu+MGR,&mgr)&&mgr==vu+MGRSTOCK;
}
static int session_snapshot(u32 cycle,u32 busy,struct e25_marker *m){
    struct e25_native nv;
    return rd(mem+2*PAGE,&nv,sizeof(nv))&&rd(mem+PAGE,m,MARKER_STATE_SIZE)&&
           m->backend_busy==busy&&m->close_cycle==cycle&&
           e25_session_ungranted(nv.flags,m)&&session_stock()&&
           (!(nv.flags&E25_NF_TEXT_TRIAL)||trial_label_stock());
}
static int host_restore_root(const struct e25_native*nv){
    u32 r[10],topaddr=mem+2*PAGE+(u32)__builtin_offsetof(struct e25_native,top);
    if(!rd(vu+ROOT,r,40)||nv->root!=vu+ROOT||nv->stock_children!=root_snapshot[1]||
       nv->stock_depth!=root_snapshot[5]||
       !e25_root_owned(r,nv->flags,root_snapshot[0],topaddr,root_snapshot[5])){
        note("E25_DISC_RESTORE_NOT_OWNED");return 0;
    }
    if(r[6]<1u||r[6]>6u){
        u32 sel=nv->root_publish_selection;
        if(sel<1u||sel>root_snapshot[2])return 0;
        if(!wr(vu+ROOT+24,&sel,4))return 0;
    }
    if(r[1]==topaddr){
        u32 sc=root_snapshot[1],c6=root_snapshot[2];
        if(!wr(vu+ROOT+8,&c6,4)||!wr(vu+ROOT+4,&sc,4))return 0;
    }
    return check_root_stock();
}
static void log_native(const struct e25_native*nv,const struct e25_marker*m,u32 actual,u32 error,int smoke,
                       int root_ok,int mgr_ok,int slots_ok){
    hex("E25_ENTER",m->enter);hex("E25_LEAVE",m->leave);hex("E25_RENDER",m->render);
    hex("E25_ICON_RENDER",m->icon_render);hex("E25_ICON_RESTORE",m->icon_restore);
    hex("E25_RESTORE_MASK",m->restore_mask);
    if(m->err&E25_ERR_CHILD_CHANGED)note("E25_DISC_CHILD_CHANGED");
    if(m->err&E25_ERR_OWNER_CHANGED)note("E25_WIDGET_RESTORE_UNCONFIRMED");
    hex("E25_ERRORS",m->err);hex("E25_ICON_ERROR",m->icon_error);
    hex("E25_ACTUAL",actual);hex("E25_RUN_ERROR",error);
    hex("E25_BACKEND_ERROR",smoke?0u:error);
    hex("E25_CONFIRM_MODE",m->lc.confirmed.mode);hex("E25_CONFIRM_BRIGHTNESS",m->lc.confirmed.brightness);
    hex("E25_CONFIRM_EVF",m->lc.confirmed.evf);hex("E25_CONFIRM_BULB",m->lc.confirmed.bulb);
    hex("E25_APPLIED_MODE",m->lc.applied.mode);hex("E25_APPLIED_BRIGHTNESS",m->lc.applied.brightness);
    hex("E25_APPLIED_EVF",m->lc.applied.evf);hex("E25_APPLIED_BULB",m->lc.applied.bulb);
    hex("E25_REVISION",m->lc.revision);hex("E25_APPLIED_REVISION",m->lc.applied_revision);
    hex("E25_CONFIRM_LIM28",m->lc.confirmed.lim28);hex("E25_APPLIED_LIM28",m->lc.applied.lim28);
    hex("E25_INFLIGHT",m->lc.inflight);hex("E25_FAILURE",m->lc.failure);
    hex("E25_COMMIT_COUNT",m->seq);
    hex("E25_NATIVE_PUBLISH",nv->publish_count);hex("E25_NATIVE_VERIFY_FAIL",nv->verify_fail);
    hex("E25_NATIVE_SAVE_GUARD",nv->save_guard);hex("E25_NATIVE_CLOSE_GUARD",nv->close_guard);
    hex("E25_NATIVE_LABEL_RENDER",nv->label_render);hex("E25_NATIVE_LABEL_RESTORE",nv->label_restore);
    hex("E25_NATIVE_LABEL_MASK",nv->label_mask);
    hex("E25_NATIVE_ICON_RENDER",nv->icon_render);hex("E25_NATIVE_ICON_RESTORE",nv->icon_restore);
    hex("E25_ICON_SELECTED",nv->icon_selected);
    hex("E25_ICON_LAST_RENDERED_ID",nv->icon_last_rendered_id);
    hex("E25_NATIVE_ICON_OPS",nv->icon_ops);
    hex("E25_NATIVE_MANAGER_PATCH",nv->manager_patch);
    hex("E25_NATIVE_ROOT_STOCK",(u32)root_ok);hex("E25_NATIVE_MANAGER_STOCK",(u32)mgr_ok);
    hex("E25_NATIVE_SLOTS_STOCK",(u32)slots_ok);
    hex("E25_NATIVE_ENTER",nv->enter_count);hex("E25_NATIVE_LEAVE",nv->leave_count);
    hex("E25_NATIVE_RENDER",nv->render_count);
    for(unsigned i=0;i<128;i++)if(m->events[i]){hex("E25_ACTIVE_EVENT",i);hex("E25_EVENT_COUNT",m->events[i]);}
}
int main(int argc,char**argv){
    signal(1,(void(*)(int))1);signal(2,(void(*)(int))1);signal(15,(void(*)(int))1);
    note("E25_BEGIN");note("E25_NATIVE_BUILD");
    int discover_only=argc==2&&!strcmp(argv[1],"--discover");
    int smoke=argc==2&&!strcmp(argv[1],"--menu-smoke");
    int close_stock=argc==2&&!strcmp(argv[1],"--close-stock");
    int text_trial=argc==2&&!strcmp(argv[1],"--text-trial");
    int close_diag=text_trial||close_stock||(argc==2&&!strcmp(argv[1],"--close-no-labels"));
    if((argc!=1&&!discover_only&&!smoke&&!close_diag&&!preflight_fail("ARGV"))||!preflight(discover_only)){note("E25_STOP_PREFLIGHT");return 1;}
    hex("E25_EPOCH",epoch0);hex("E25_VU",vu);
    int old=open(STATE,0);if(old>=0){close(old);note("E25_STOP_ALREADY_TESTED");return 1;}
    u32 start=uptime_sec();
    if(!start||!wait_root(start)){note("E25_STOP_DISC_ROOT");return 1;}
    u32 live_root[10],stockkids[6];
    int root_read,table_read;
    const char *failure=discover_root(live_root,stockkids,&root_read,&table_read);
    if(failure||live_root[1]!=root_snapshot[1]||live_root[5]!=root_snapshot[5]||
       !same(stockkids,child_snapshot,24)){
        note("E25_DISC_FAIL");note(failure?failure:"SNAPSHOT_CHANGED");return 1;
    }
    if(!discover_tab_rect()){note("E25_DISC_FAIL");note("TAB_LAYOUT");return 1;}
    if(discover_only){note("E25_DISC_ONLY_DONE");return 0;}
    if(!smoke&&!close_diag&&!assets()){note("E25_STOP_ASSETS");return 1;}
    note("E25_INSTALL_BEGIN");
    if(close_diag)note(text_trial?"E25_DIAG_TEXT_TRIAL":close_stock?"E25_DIAG_CLOSE_STOCK":"E25_DIAG_CLOSE_NO_LABELS");
    u32 close_flags=(smoke||close_stock||text_trial)?E25_NF_CLOSE_STOCK:0u;
    if(!smoke&&!close_diag)close_flags=E25_NF_CLOSE_STOCK|E25_NF_STAR_SELECTED|E25_NF_MULTICYCLE|E25_NF_TEXT_TRIAL;
    if(text_trial)close_flags|=E25_NF_TEXT_TRIAL|E25_NF_STAR_SELECTED;
    if(close_diag)close_flags|=E25_NF_CLOSE_DIAG;
    if(!install(close_flags)){note("E25_STOP_INSTALL");return 1;}
    struct e25_marker m,check;u32 req=1,seen=0,error=0,restored=0;
    struct e25_modules modules={0};
    note("E25_ICON_STOCK_ONLY");
    u32 smoke_start=uptime_sec(),busy_since=0,busy_entry=0;
    int saw_callback=0;
    u32 close_seen=0, cycle_seen=0;
    u32 lastbeat=0,lastpub=0,lastenter=0,lastleave=0,lastmgr=0,lastsave=0;
    for(int i=0;i<800;i++){
        if(epoch()!=epoch0){note("E25_STOP_EPOCH_CHANGED_POWER_CYCLE");return 1;}
        u32 now=uptime_sec();
        if(start&&now&&(now-start>=150||(smoke&&now-smoke_start>=20)||(close_diag&&now-smoke_start>=35))){note("E25_DEADLINE");break;}
        if(!hook_ok()){note("E25_HOOK_CHANGED");error=1;break;}
        struct e25_native nv;
        if(!rd(mem+2*PAGE,&nv,sizeof(nv))){note("E25_STOP_NATIVE_READ");error=1;break;}
        if(!rd(mem+PAGE,&m,MARKER_STATE_SIZE)){note("E25_STOP_MARKER_READ");error=1;break;}
        if(m.close_stage==4u){note("E25_STOP_CLOSE_CANCELLED_POWER_CYCLE");return 1;}
        if(m.close_stage!=close_seen){
            close_seen=m.close_stage;
            hex("E25_CLOSE_STAGE",close_seen);
            hex("E25_CLOSE_PREP",m.close_prep);
            hex("E25_CLOSE_MGR_STOCK",m.close_mgr_stock);
            hex("E25_CLOSE_MGR_EXTENSION",m.close_mgr_extension);
        }
        if((nv.flags&E25_NF_DEFER_WIDGET)&&m.close_stage==3u){
            if(m.close_cycle!=cycle_seen){
                cycle_seen=m.close_cycle;
                hex("E25_SESSION_CLOSE_CYCLE",cycle_seen);
                hex("E25_WIDGET_UNCONFIRMED_COUNT",m.widget_unconfirmed);
            }
            if(!(nv.flags&E25_NF_MULTICYCLE)){note("E25_CLOSE_WIDGET_RESTORE_UNCONFIRMED");break;}
        }
        if(m.callback_enter&&!saw_callback){
            saw_callback=1;
            hex("E25_WD_FIRST_ENTER",m.callback_enter);
            hex("E25_WD_FIRST_EXIT",m.callback_exit);
        }
        if(m.phase||m.close_stage==1u||m.close_stage==2u){
            if(!busy_since||busy_entry!=m.callback_enter){
                busy_since=now;busy_entry=m.callback_enter;
            }
            if(now&&busy_since&&now-busy_since>=3u){
                hex("E25_WD_PHASE_TIMEOUT",m.callback_enter);
                hex("E25_WD_EXIT_COUNT",m.callback_exit);
                error=1;break;
            }
        }else busy_since=0;
        if(m.phase==0){
            if(nv.publish_count!=lastpub){
                lastpub=nv.publish_count;hex("E25_PUBLISH_VERIFIED",lastpub);
                if(close_flags&E25_NF_TEXT_TRIAL){
                    hex("E25_MENU_BULB",nv.bulb_val);hex("E25_MENU_LIM28",nv.lim28_val);
                }
            }
            if(nv.enter_count!=lastenter){
                lastenter=nv.enter_count;hex("E25_LIVE_ENTER",lastenter);
                hex("E25_LIVE_ENTER_AFTER_CLOSE_CYCLE",m.close_cycle);
            }
            if(nv.leave_count!=lastleave){lastleave=nv.leave_count;hex("E25_LIVE_LEAVE",lastleave);}
            if(nv.manager_patch!=lastmgr){lastmgr=nv.manager_patch;hex("E25_MANAGER_PATCHED",lastmgr);}
            if(nv.save_guard!=lastsave){lastsave=nv.save_guard;hex("E25_LIVE_SAVE_GUARD",lastsave);}
            if(nv.verify_fail){note("E25_NATIVE_VERIFY_FAIL");error=1;break;}
            if(now&&now-lastbeat>=5){lastbeat=now;hex("E25_HEARTBEAT_UPTIME",now);hex("E25_HEARTBEAT_ACTIVE",m.active);hex("E25_HEARTBEAT_ERR",m.err);hex("E25_HEARTBEAT_CALLBACKS",m.callback_exit);}
            if(m.err||m.icon_error){
                hex("E25_MENU_ERROR",m.err);hex("E25_MENU_ICON_ERROR",m.icon_error);
                if(nv.icon_failure){
                    hex("E25_ICON_FAILURE_STAGE",nv.icon_failure);
                    hex("E25_ICON_ACTUAL_ID",nv.icon_actual_id);
                    hex("E25_ICON_ACTUAL_FLAG",nv.icon_actual_flag);
                }
                error=1;break;
            }
        }
        if(m.seq!=seen&&e25_session_ungranted(nv.flags,&m)){
            const u32 gate=mem+PAGE+__builtin_offsetof(struct e25_marker,backend_busy);
            const u32 busy=1,idle=0;
            if(!wr(gate,&busy,sizeof(busy))){note("E25_COMMIT_REFUSED_CONTEXT");error=1;break;}
            usleep(1000000);usleep(1000000);
            if(!session_snapshot(m.close_cycle,busy,&check)||
               (start&&uptime_sec()-start>=150u)){
                note("E25_COMMIT_REFUSED_CONTEXT");error=1;
            }else if(e25_dispatch(&check.lc)){
                struct e25_settings snap=check.lc.inflight_snapshot;
                hex("E25_SESSION_COMMIT_CYCLE",check.close_cycle);
                hex("E25_SESSION_COMMIT_REVISION",check.lc.inflight);
                u32 desired=(snap.bulb?E25_BULB_BIT:0u)|(snap.lim28?E25_LIM28_BIT:0u);
                hex("E25_DESIRED",desired);
                int ok=e25_modules_apply(&modules,desired,backend,0);
                seen=check.seq;
                e25_complete(&check.lc,check.lc.inflight,&snap,ok);
                if(check.lc.failure){note("E25_BACKEND_FAILURE_STOP");error=2;}
                if(!hook_ok()||
                   !wr(mem+PAGE+__builtin_offsetof(struct e25_marker,lc),&check.lc,sizeof(check.lc))||
                   !status(modules.on,error)){
                    note("E25_STOP_STATUS_POWER_CYCLE");error=2;
                }
            }else seen=check.seq;
            if(!wr(gate,&idle,sizeof(idle))){note("E25_COMMIT_REFUSED_CONTEXT");error=1;}
            if(error)break;
        }
        if(e25_session_ungranted(nv.flags,&m)&&
           session_snapshot(m.close_cycle,0,&check)&&check.seq==seen){
            u32 addr=mem+PAGE+__builtin_offsetof(struct e25_marker,rearm_cycle);
            u32 token;
            if(!wr(addr,&m.close_cycle,4)||!word(addr,&token)||token!=m.close_cycle){note("E25_STOP_SESSION_REARM");error=1;break;}
            hex("E25_SESSION_REARM",m.close_cycle);
        }
        usleep(250000);
    }
    if(epoch()!=epoch0||!wr(mem+PAGE+4,&req,4)){note("E25_STOP_REQUEST_POWER_CYCLE");return 1;}
    u32 callback_errors;
    if(word(mem+PAGE+__builtin_offsetof(struct e25_marker,err),&callback_errors)){
        if(callback_errors&E25_ERR_CHILD_CHANGED)note("E25_DISC_CHILD_CHANGED");
        if(callback_errors&E25_ERR_OWNER_CHANGED)note("E25_WIDGET_RESTORE_UNCONFIRMED");
    }
    hex("E25_CLOSE_RUN_ERROR",(u32)error);
    if(error)note("E25_SESSION_REPUBLISH_STOPPED");
    note("E25_CLOSE_REQUESTED");
    int cleaned=0;
    for(int i=0;i<120;i++){
        if(epoch()!=epoch0){note("E25_STOP_EPOCH_CHANGED");return 1;}
        struct e25_native nv;
        if(!rd(mem+2*PAGE,&nv,sizeof(nv)))break;
        struct e25_marker close_state;
        if(!rd(mem+PAGE,&close_state,MARKER_STATE_SIZE))break;
        u32 close_stage=close_state.close_stage;
        if(close_stage==4u){note("E25_STOP_CLOSE_CANCELLED_POWER_CYCLE");return 1;}
        if(close_stage==1u||close_stage==2u||close_stage==5u){
            if(i%20==0)hex("E25_CLOSE_WAIT_STAGE",close_stage);
        }else if(e25_cleanup_boundary(nv.flags,&close_state)){
            cleaned=1;break;
        }
        usleep(250000);
    }
    if(!cleaned){note("E25_STOP_ACTIVE_POWER_CYCLE");return 1;}
    const u32 req2=2;
    if(!wr(mem+PAGE+4,&req2,4)){note("E25_RESTORE_UNCONFIRMED");return 1;}
    u32 phase=1;
    for(int i=0;i<40;i++){
        if(!word(mem+PAGE,&phase)){
            note("E25_RESTORE_UNCONFIRMED");
            return 1;
        }
        if(!phase)break;
        usleep(25000);
    }
    if(phase){
        note("E25_RESTORE_UNCONFIRMED");
        return 1;
    }
    struct e25_native nv;struct e25_marker mf;
    if(!rd(mem+2*PAGE,&nv,sizeof(nv))||!rd(mem+PAGE,&mf,MARKER_STATE_SIZE)){
        note("E25_STOP_LOG");return 1;
    }
    if(mf.close_stage==4u){note("E25_STOP_CLOSE_CANCELLED_POWER_CYCLE");return 1;}
    if(!e25_cleanup_boundary(nv.flags,&mf)){
        note("E25_RESTORE_UNCONFIRMED");
        return 1;
    }
    if(modules.on){
        u32 previous=modules.on;
        usleep(1000000);usleep(1000000);
        if(rd(mem+2*PAGE,&nv,sizeof(nv))&&rd(mem+PAGE,&mf,MARKER_STATE_SIZE)&&
           mf.request==req2&&e25_cleanup_boundary(nv.flags,&mf)&&session_stock()&&
           trial_label_stock()){
            (void)e25_modules_apply(&modules,0,backend,1);
            restored=previous&~(modules.on|modules.unknown);
        }
        if(modules.on||modules.unknown){
            note("E25_STOP_MODULE_RECOVERY_UNCONFIRMED");error=2;
        }
        status(modules.on,error);
    }
    hex("E25_MODULE_UNKNOWN",modules.unknown);
    if((close_flags&E25_NF_TEXT_TRIAL)&&!trial_label_stock()){
        if(nv.text_guard!=E25_TEXT_CLOSED||!restore_one(vu+E25_LABEL_GOT,trial_label_original,nv.text_entry)||!trial_label_stock()){
            note("E25_TEXT_TRIAL_SLOT_UNCONFIRMED");return 1;
        }
    }
    int restore_fail=!!(mf.err&E25_ERR_OWNER_CHANGED);
    if(restore_fail)note("E25_WIDGET_RESTORE_UNCONFIRMED");
    int root_ok=0;
    if(!check_root_stock()){
        if(!host_restore_root(&nv))restore_fail=1;
    }
    root_ok=check_root_stock();
    if(!root_ok)restore_fail=1;
    if(nv.widget&&(nv.flags&E25_NF_MENU_OPEN)&&!(nv.flags&E25_NF_DEFER_WIDGET)&&!(mf.err&E25_ERR_OWNER_CHANGED)){
        u32 x=0,y=0,z=0,c=0;
        if(!word(nv.widget,&x)||x!=vu+0x8d5498u||!word(nv.widget+0x181ac,&y)||y!=vu+ROOT||
           !word(nv.widget+0x1c8,&z)||z!=6u||!word(nv.widget+0x1d4,&c)||c<1u||c>6u){
            note("E25_NATIVE_CACHE_UNCONFIRMED");restore_fail=1;
        }
    }
    u32 mg=0,fake=fake_vtbl_addr();
    int mgr_ok=0;
    if(word(vu+MGR,&mg)){
        if(mg==vu+MGRSTOCK)mgr_ok=1;
        else if(mg==fake){u32 stockvt=vu+MGRSTOCK;if(wr(vu+MGR,&stockvt,4)&&word(vu+MGR,&mg)&&mg==stockvt)mgr_ok=1;}
        else if(mg==0&&!(nv.flags&E25_NF_MGR_PATCHED))mgr_ok=1;
    }
    if(!mgr_ok)restore_fail=1;
    u32 rh=hook_addr(e25_render_start),ch=hook_addr(e25_close_start);
    int sl1=restore_one(slot,stock,mem);
    int sl2=restore_one(vu+RSLOT,vu+RSTOCK,rh);
    int sl3=restore_one(vu+CSLOT,vu+CSTOCK,ch);
    int text_ok=1;
    if(close_flags&E25_NF_TEXT_TRIAL){
        text_ok=trial_label_stock();
        note(text_ok?"E25_TEXT_TRIAL_SLOT_RESTORED":"E25_TEXT_TRIAL_SLOT_UNCONFIRMED");
    }
    int slots_ok=sl1&&sl2&&sl3&&text_ok;
    if(!slots_ok)restore_fail=1;
    if(sl1&&sl2)note("E25_BOTH_STOCK_SLOTS_VERIFIED");
    if(sl3)note("E25_NATIVE_CLOSE_SLOT_VERIFIED");
    if(!rd(mem+PAGE,&mf,MARKER_STATE_SIZE)||!rd(mem+2*PAGE,&nv,sizeof(nv))){
        note("E25_STOP_LOG");return 1;
    }
    log_native(&nv,&mf,modules.on,error,smoke,root_ok,mgr_ok,slots_ok);
    hex("E25_RESTORED",restored);
    int native_ok=root_ok&&mgr_ok&&slots_ok&&!restore_fail;
    if(close_flags&E25_NF_CLOSE_STOCK){
        hex("E25_CLOSE_PREP_FINAL",mf.close_prep);
        if(mf.close_prep!=3u||mf.close_stage!=3u||
           (nv.flags&(E25_NF_PUBLISHED|E25_NF_MGR_PATCHED))||mf.err)native_ok=0;
    }
    if(smoke&&native_ok&&!error&&(nv.flags&E25_NF_DEFER_WIDGET)&&nv.publish_count&&mf.icon_render&&!mf.icon_error){
        note("E25_SMOKE_CORE_RESTORED_WIDGET_UNCONFIRMED");return 2;
    }
    if(close_flags&E25_NF_TEXT_TRIAL){
        hex("E25_TEXT_BULB_HITS",nv.text_hits[0]);
        hex("E25_TEXT_LIM28_HITS",nv.text_hits[1]);
        hex("E25_TEXT_REENTRY",nv.text_reentry);
        hex("E25_MENU_BULB",nv.bulb_val);hex("E25_MENU_LIM28",nv.lim28_val);
        if(nv.text_reentry||!nv.text_restored||
           (text_trial&&(!nv.text_hits[0]||!nv.text_hits[1])))native_ok=0;
    }
    if(native_ok&&error){
        note((nv.flags&E25_NF_DEFER_WIDGET)?"E25_STOP_RUN_CORE_RESTORED_WIDGET_UNCONFIRMED":"E25_STOP_RUN_CORE_RESTORED");
        return 1;
    }
    if(native_ok&&(close_flags&E25_NF_MULTICYCLE)){
        hex("E25_SESSION_CLOSED_COUNT",mf.close_cycle);
        hex("E25_WIDGET_UNCONFIRMED_COUNT",mf.widget_unconfirmed);
        if(mf.lc.revision!=mf.lc.applied_revision){
            note("E25_PARTIAL_PENDING_REVISION");return 2;
        }
    }
    if(native_ok&&(nv.flags&E25_NF_DEFER_WIDGET)){
        note("E25_CLOSE_CORE_RESTORED_WIDGET_UNCONFIRMED");return 2;
    }
    if(smoke&&native_ok){
        if(!error&&!modules.on&&!mf.err&&!mf.icon_error&&!nv.verify_fail&&
           nv.publish_count&&mf.icon_render&&mf.icon_restore&&
           !nv.icon_saved&&!nv.label_mask&&(mf.restore_mask&0x20u)){
            note("E25_SMOKE_STOCK_RESTORED");return 0;
        }
        if(!mf.icon_render)note("E25_SMOKE_ICON_NOT_VERIFIED");
        if(!mf.icon_restore||nv.icon_saved)note("E25_SMOKE_ICON_RESTORE_NOT_VERIFIED");
        if(nv.icon_failure)hex("E25_ICON_FINAL_STAGE",nv.icon_failure);
        note("E25_SMOKE_INCOMPLETE_RESOURCES_RESTORED");
        return error?1:2;
    }
    if(error==2||modules.on||modules.unknown||restore_fail||!native_ok){
        note("E25_RESTORE_UNCONFIRMED_POWER_CYCLE");
        return 1;
    }
    if(mf.lc.revision!=mf.lc.applied_revision){note("E25_PARTIAL_PENDING_REVISION");return 2;}
    note("E25_PARTIAL");
    return 2;
}
