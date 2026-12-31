/* EXPERIMENTAL RAM-only ILCE-7M3 4.03 Lim28 single-byte candidate.
 * Target VA 0x64689e01 in the 8-byte av-cam source option block at
 * 0x64689e00 (stock 00 -> write 01). Copy 0x64689db8 is overwritten by the
 * RTOS copy and is never written. Adjacent LGA(+0)/SHD(+3) bytes are guarded.
 * Linux stop_machine is not RTOS pause proof; CamShadow writeback and
 * cross-core sync are unproven. Offline/experimental only: do not load while
 * exposing or writing a card, and do not treat Linux readback as RTOS adoption.
 * Self-rejecting modules: use distinct on and off builds. No file/device I/O.
 */
#include "patch_data.h"
extern long probe_kernel_read(void *dst, const void *src, unsigned long size);
extern int guarded_store8(volatile unsigned char *dst, unsigned char val);
extern int printk(const char *fmt, ...);
extern int stop_machine(int (*fn)(void *), void *data, const void *cpus);
extern void on_each_cpu(void (*fn)(void *), void *data, int wait);
#define WINDOW 0x64689e00UL
#define N 8
#define COUNT 1
static const unsigned char order[COUNT] = {0};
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
static unsigned char last_target;
static unsigned char before_byte;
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
    if (probe_kernel_read(actual,(const void *)WINDOW,N)) return -14;
    last_target=actual[offsets[0]];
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
    for(a=WINDOW & ~31UL;a<=((WINDOW+N-1)&~31UL);a+=32)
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
    int ret=guarded_store8((volatile unsigned char *)(WINDOW+off),desired[off]);
    barriers();
    return ret;
}
static int run(void *unused)
{
    unsigned char intermediate[N];
    unsigned int i,k,n=0,j;
    int rc;
    (void)unused;
    if(compare(TO)==0){result=1;before_byte=last_target;return 0;}
    rc=compare(FROM);
    if(rc){result=2;return rc;}
    before_byte=last_target;
    for(i=0;i<N;i++) intermediate[i]=FROM[i];
    for(i=0;i<COUNT;i++){
        k=index_for(i); touched=1;
        rc=store(TO,k);
        if(rc) break;
        n++;
        j=offsets[k];intermediate[j]=TO[j];
    }
    if(n==COUNT){
        flush_target();
        if(compare(TO)==0){result=0;return 0;}
    }
    /* Roll back only the exact intermediate state that we created. */
    if(compare(intermediate)!=0){flush_target();result=4;return -5;}
    while(n){
        k=index_for(--n);
        if(store(FROM,k)){flush_target();result=4;return -5;}
    }
    flush_target();
    if(compare(FROM)){result=4;return -5;}
    result=3;return -5;
}
int init_module(void)
{
    int rc;
    result=5; /* callback didn't run */
    before_byte=0;
    last_target=0;
    rc=stop_machine(run,0,0);
    if(touched) on_each_cpu(flush_local,0,1);
    if(!rc && (result==0 || result==1) && compare(TO)==0)
        printk("<6>a7m3_lim28: " ACTION "_OK %s target %02x->%02x 8-byte window verified; experimental\n",result?"already":"changed",(unsigned int)before_byte,(unsigned int)last_target);
    else if(result==2)
        printk("<4>a7m3_lim28: " ACTION "_REFUSED window/byte signature mismatch rc=%d target=%02x; no write\n",rc,(unsigned int)last_target);
    else if(result==3)
        printk("<3>a7m3_lim28: " ACTION "_FAILED store error or unchanged input; STOP\n");
    else
        printk("<2>a7m3_lim28: " ACTION "_FAILED critical rc=%d state=%d target=%02x; STOP, do not shoot\n",rc,result,(unsigned int)last_target);
    return -125;
}
void cleanup_module(void) {}
