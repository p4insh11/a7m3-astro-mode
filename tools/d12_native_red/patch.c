/* EXPERIMENTAL RAM-only ILCE-7M3 4.03. Linux stop_machine is not RTOS pause proof.
 * Self-rejecting modules: use distinct on and off builds. No file/device I/O.
 */
#include "patch_data.h"
extern long probe_kernel_read(void *dst, const void *src, unsigned long size);
extern int guarded_store16(volatile unsigned short *dst, unsigned short val);
extern int printk(const char *fmt, ...);
extern int stop_machine(int (*fn)(void *), void *data, const void *cpus);
extern void on_each_cpu(void (*fn)(void *), void *data, int wait);
#define TARGET 0x63d7f358UL
#define N 62
#define COUNT 9
static const unsigned char order[COUNT] = {3,6,0,4,8,1,2,5,7};
#ifdef RESTORE
#define FROM patched
#define TO stock
#define ACTION "RESTORE"
#else
#define FROM stock
#define TO patched
#define ACTION "PATCH"
#endif
static int touched;
static int result;
static unsigned int index_for(unsigned int i)
{
#ifdef RESTORE
    return order[COUNT-1-i];
#else
    return order[i];
#endif
}
static int compare(const unsigned char *expected)
{
    unsigned char actual[N];
    unsigned int i;
    if (probe_kernel_read(actual,(const void *)TARGET,N)) return -14;
    for(i=0;i<N;i++) if(actual[i]!=expected[i]) return -22;
    return 0;
}
static void barriers(void)
{
    __asm__ volatile(".inst 0xf57ff04f" ::: "memory"); /* DSB */
}
static void flush_target(void)
{
    unsigned long a;
    for(a=TARGET & ~31UL;a<=((TARGET+N-1)&~31UL);a+=32)
        __asm__ volatile("mcr p15, 0, %0, c7, c10, 1"::"r"(a):"memory");
    barriers();
    __asm__ volatile("mcr p15, 0, %0, c7, c1, 0"::"r"(0):"memory");
    __asm__ volatile(".inst 0xf57ff04f\n.inst 0xf57ff06f":::"memory");
}
static void flush_local(void *unused)
{
    (void)unused;
    __asm__ volatile("mcr p15, 0, %0, c7, c5, 0"::"r"(0):"memory");
    __asm__ volatile(".inst 0xf57ff04f\n.inst 0xf57ff06f":::"memory");
}
static int store(const unsigned char *desired,unsigned int k)
{
    unsigned int off=offsets[k];
    unsigned short val=(unsigned short)(desired[off]|((unsigned short)desired[off+1]<<8));
    int ret=guarded_store16((volatile unsigned short *)(TARGET+off),val);
    barriers();
    return ret;
}
static int run(void *unused)
{
    unsigned char intermediate[N];
    unsigned int i,k,n=0,j;
    int rc;
    (void)unused;
    if(compare(TO)==0){result=1;return 0;} /* Already target; no writes */
    rc=compare(FROM);
    if(rc){result=2;return rc;}
    for(i=0;i<N;i++) intermediate[i]=FROM[i];
    for(i=0;i<COUNT;i++){
        if(compare(intermediate)!=0) break;
        k=index_for(i); touched=1;
        rc=store(TO,k);
        if(rc) break;
        n++;
        j=offsets[k];intermediate[j]=TO[j];intermediate[j+1]=TO[j+1];
    }
    if(n==COUNT){
        flush_target();
        if(compare(TO)==0){result=0;return 0;}
    }
    /* Roll back only the exact intermediate sequence that we created. */
    if(compare(intermediate)!=0){flush_target();result=4;return -5;}
    while(n){
        if(compare(intermediate)!=0){flush_target();result=4;return -5;}
        k=index_for(--n);
        if(store(FROM,k)){flush_target();result=4;return -5;}
        j=offsets[k];intermediate[j]=FROM[j];intermediate[j+1]=FROM[j+1];
    }
    flush_target();
    if(compare(FROM)){result=4;return -5;}
    result=3;return -5;
}
int init_module(void)
{
    int rc;
    result=5; /* callback didn't run */
    rc=stop_machine(run,0,0);
    if(touched) on_each_cpu(flush_local,0,1);
    if(!rc && (result==0 || result==1) && compare(TO)==0)
        printk("<6>a7m3_d12_red: " ACTION "_OK %s 62-byte wrapper verified; nine Thumb16; experimental\n",result?"already":"changed");
    else if(result==2) printk("<4>a7m3_d12_red: " ACTION "_REFUSED stock/patch signature mismatch rc=%d; no write\n",rc);
    else if(result==3) printk("<3>a7m3_d12_red: " ACTION "_FAILED reversed to input; STOP\n");
    else printk("<2>a7m3_d12_red: " ACTION "_CRITICAL rc=%d state=%d; STOP, do not shoot\n",rc,result);
    return -125;
}
void cleanup_module(void) {}
