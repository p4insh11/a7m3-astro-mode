/* E12: parent traces ONLY its own newly forked, single-thread test child.
 * No attach, arbitrary PID, user input, process-memory I/O, or camera API. */
typedef unsigned u32;
extern int fork(void), getpid(void), getppid(void), kill(int,int), raise(int);
extern int waitpid(int,int*,int), prctl(int,...);
extern long ptrace(int,...);
extern void *dlopen(const char*,int), *dlsym(void*,const char*);
extern int dlclose(void*);
extern int write(int,const void*,unsigned);
extern unsigned alarm(unsigned);
extern void (*signal(int,void(*)(int)))(int);
extern void _exit(int) __attribute__((noreturn));
extern void e12_return_gate(void),e12_return_stopped(void);
enum {TRACEME=0,CONT=7,GETREGS=12,SETREGS=13,DETACH=17,GETVFP=27,SETVFP=28,
      SIGSTOP_=19,SIGKILL_=9,SIGALRM_=14};
struct regs {u32 r[18];};
struct vfp {unsigned char bytes[264];} __attribute__((aligned(8)));
static unsigned char call_stack[65536] __attribute__((aligned(16)));
static const char model[]="/tmp_network/e12_model.so", test_name[]="tree_selftest";
static volatile int child=-1;
static struct regs saved;
static struct vfp v_saved;
static void note(const char*s){unsigned n=0;while(s[n])n++;write(1,s,n);write(1,"\n",1);}
static void stop(const char*s) __attribute__((noreturn));
static void stop(const char*s){
    note(s);if(child>0){kill(child,SIGKILL_);waitpid(child,0,0);}_exit(1);
}
static void timeout(int sig){(void)sig;if(child>0)kill(child,SIGKILL_);_exit(124);}
static int same(const void *a,const void *b,unsigned n){
    const unsigned char *x=a,*y=b;
    for(unsigned i=0;i<n;i++)if(x[i]!=y[i])return 0;return 1;
}
static void trace(int op,void* p,const char* err){
    if(child<=0||ptrace(op,child,0,p)<0)stop(err);
}
static void wait_stop(void){
    int status=0;
    if(waitpid(child,&status,0)!=child)stop("E12_STOP_WAIT");
    if((status&255)!=127||((status>>8)&255)!=SIGSTOP_)stop("E12_STOP_UNEXPECTED_CHILD_STATUS");
}
static u32 call(void* target,u32 a,u32 b){
    u32 addr=(u32)target;
    struct regs r=saved;
    if(!addr||(!(addr&1)&&(addr&3)))stop("E12_STOP_CALL_POINTER");
    r.r[0]=a;r.r[1]=b;r.r[2]=0;r.r[3]=0;
    r.r[13]=(u32)(call_stack+sizeof(call_stack));
    r.r[14]=(u32)e12_return_gate;
    r.r[15]=addr&~1u;
    /* Preserve flags/user mode, clear Thumb/IT/J state; set target Thumb bit. */
    r.r[16]=(saved.r[16]&~0x0700fc20u)|((addr&1u)?32u:0u);
    r.r[17]=~0u;
    trace(SETREGS,&r,"E12_STOP_SETREGS");
    trace(CONT,0,"E12_STOP_CONT");
    wait_stop();
    trace(GETREGS,&r,"E12_STOP_GET_RETURN");
    if(r.r[15]!=(u32)e12_return_stopped||(r.r[16]&32u))stop("E12_STOP_GATE_PC");
    return r.r[4];
}
__attribute__((noinline)) static u32 local_check(u32 a,u32 b){return a^b;}
int main(void){
    int parent=getpid(), status;
    struct regs verify;
    struct vfp v_check={{0}};
    void *open_fn=dlsym(0,"dlopen"),*sym_fn=dlsym(0,"dlsym"),*close_fn=dlsym(0,"dlclose");
    if(!open_fn||!sym_fn||!close_fn)stop("E12_STOP_SYMBOLS");
    signal(SIGALRM_,timeout);alarm(20);
    child=fork();
    if(child<0)stop("E12_STOP_FORK");
    if(child==0){
        if(prctl(1,SIGKILL_,0,0,0)<0||getppid()!=parent)_exit(90);
        if(ptrace(TRACEME,0,0,0)<0)_exit(91);
        if(raise(SIGSTOP_)!=0)_exit(93);
        _exit(0);
    }
    wait_stop();
    note("E12_OWN_CHILD_STOPPED");
    trace(GETREGS,&saved,"E12_STOP_GETREGS");
    if((saved.r[16]&31)!=16)stop("E12_STOP_NOT_USR");
    trace(GETVFP,&v_saved,"E12_STOP_GETVFP");
    note("E12_GPR_VFP_SAVED");
    if(call((void*)local_check,0x13579bdf,0x2468ace0)!=0x373f373f)
        stop("E12_STOP_LOCAL_RETURN");
    note("E12_THUMB_ARM_RETURN_OK");
    for(int i=0;i<3;i++){
        u32 h=call(open_fn,(u32)model,2);
        if(!h)stop("E12_STOP_DLOPEN");
        u32 f=call(sym_fn,h,(u32)test_name);
        if(!f)stop("E12_STOP_DLSYM");
        if(call((void*)f,0,0)!=0)stop("E12_STOP_TREE");
        if(call(close_fn,h,0)!=0)stop("E12_STOP_DLCLOSE");
        note("E12_CHILD_DLOPEN_MODEL_DLCLOSE_OK");
    }
    trace(SETVFP,&v_saved,"E12_STOP_SETVFP");
    trace(SETREGS,&saved,"E12_STOP_RESTORE_GPR");
    trace(GETREGS,&verify,"E12_STOP_VERIFY_GPR");
    trace(GETVFP,&v_check,"E12_STOP_VERIFY_VFP");
    if(!same(&saved,&verify,sizeof(saved))||!same(&v_saved,&v_check,260))
        stop("E12_STOP_RESTORE_MISMATCH");
    note("E12_CONTEXT_RESTORED");
    trace(DETACH,0,"E12_STOP_DETACH");
    if(waitpid(child,&status,0)!=child||status!=0)stop("E12_STOP_CHILD_EXIT");
    child=-1;alarm(0);
    note("E12_PASS_OWN_CHILD_ONLY");
    return 0;
}
