/* ILCE-7M3 4.03 experimental data-only DFENR override.
 * Target one exact byte, no code patch, no file/device I/O.
 * stop_machine serializes Linux only; not a proof of RTOS quiescence.
 * Use at camera idle only. Self-rejecting ON/OFF modules. */
#include "expected.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int guarded_store8(volatile unsigned char *dst,unsigned char val);
extern int printk(const char *fmt,...);
extern int stop_machine(int (*fn)(void *),void *data,const void *cpus);
#define TARGET 0x64340d14UL
#ifdef RESTORE
#define FROM 0x10u
#define TO 0x00u
#define ACTION "RESTORE"
#else
#define FROM 0x00u
#define TO 0x10u
#define ACTION "OVERRIDE"
#endif
static int state=9;
static unsigned char observed;
static int snapshot(unsigned char *v)
{
    unsigned int ptr=0;
    if(probe_kernel_read(&ptr,(const void*)0x6475a59cUL,4)||ptr!=0x6433f8e0U)return -1;
    if(probe_kernel_read(v,(const void*)TARGET,1))return -2;
    return 0;
}
static int verify_signatures(void)
{
    unsigned char buf[96];unsigned int i,j;
    for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
        if(sigs[i].len>sizeof(buf)||probe_kernel_read(buf,(const void*)sigs[i].addr,sigs[i].len))return -1;
        for(j=0;j<sigs[i].len;j++)if(buf[j]!=sigs[i].data[j])return -2;
    }
    return 0;
}
static void publish_data(void)
{
    __asm__ volatile(".inst 0xf57ff04f":::"memory"); /* DSB */
    __asm__ volatile("mcr p15, 0, %0, c7, c10, 1"::"r"(TARGET):"memory");
    __asm__ volatile(".inst 0xf57ff04f":::"memory");
}
static int run(void *unused)
{
    unsigned char a=0,b=0;
    (void)unused;
    if(verify_signatures()||snapshot(&a)||snapshot(&b)||a!=b){state=2;return -22;}
    observed=a;
    if(a==TO){state=1;return 0;}
    if(a!=FROM){state=2;return -22;}
    if(guarded_store8((volatile unsigned char*)TARGET,TO)){state=3;return -14;}
    publish_data();
    if(!snapshot(&b)&&b==TO){state=0;return 0;}
    /* Unknown readback: refuse further writes, require stop/reboot. */
    state=4;return -5;
}
int init_module(void)
{
    unsigned char v=0;
    int rc=stop_machine(run,0,0);
    if(!rc&&(state==0||state==1)&&!snapshot(&v)&&v==TO)
        printk("<6>a7m3_s3_dfenr: " ACTION "_OK %s byte=%02x; experimental data-only\n",state?"already":"changed",(unsigned)v);
    else if(state==2)
        printk("<4>a7m3_s3_dfenr: " ACTION "_REFUSED signature/pointer/state mismatch byte=%02x; no write\n",(unsigned)observed);
    else
        printk("<2>a7m3_s3_dfenr: " ACTION "_STOP rc=%d state=%d; do not shoot, reboot normally when idle\n",rc,state);
    return -125;
}
void cleanup_module(void){}
