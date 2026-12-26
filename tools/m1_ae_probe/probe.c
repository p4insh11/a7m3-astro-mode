/* A7M3 4.03 sample only: RTOS capture AE smoothing and lock parameters.
 * Does NOT issue camera commands, modify RTOS, MMIO, or flash.
 * Post-capture snapshot != per-shot observation. */
#include "expected.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int printk(const char *fmt,...);
struct sample {
    unsigned int interval_exec,s1_lock;
    unsigned short tv;
    unsigned char ae_lock,smoothing[5],s1_override,smooth_override;
};
static int snapshot(struct sample *s)
{
    unsigned int lock=0,smooth=0;
    if(probe_kernel_read(&lock,(const void*)0x6475e4c4UL,4)||
       probe_kernel_read(&smooth,(const void*)0x6475971cUL,4))return -1;
    if(lock!=0x6468e7c7U||smooth!=0x6468e76fU)return -2;
    if(probe_kernel_read(&s->interval_exec,(const void*)0x645ff85cUL,4)||
       probe_kernel_read(&s->s1_lock,(const void*)0x645ffa08UL,4)||
       probe_kernel_read(&s->ae_lock,(const void*)0x645ff9d9UL,1)||
       probe_kernel_read(s->smoothing,(const void*)0x645fffa4UL,5)||
       probe_kernel_read(&s->s1_override,(const void*)0x6468e7c7UL,1)||
       probe_kernel_read(&s->smooth_override,(const void*)0x6468e76fUL,1)||
       probe_kernel_read(&s->tv,(const void*)0x64751294UL,2))return -3;
    return 0;
}
int init_module(void)
{
    unsigned char buf[96];unsigned int i,j;struct sample a,b;int r;
    for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
        if(sigs[i].len>sizeof(buf)||probe_kernel_read(buf,(const void*)sigs[i].addr,sigs[i].len)){
            printk("<4>a7m3_m1_ae: SIGNATURE_READ_FAIL index=%u; no write\n",i);return -125;
        }
        for(j=0;j<sigs[i].len;j++)if(buf[j]!=sigs[i].data[j]){
            printk("<4>a7m3_m1_ae: SIGNATURE_MISMATCH index=%u; no write\n",i);return -125;
        }
    }
    r=snapshot(&a);if(!r)r=snapshot(&b);
    if(r){printk("<4>a7m3_m1_ae: SNAPSHOT_FAIL rc=%d; no write\n",r);return -125;}
    if(a.interval_exec!=b.interval_exec||a.s1_lock!=b.s1_lock||a.ae_lock!=b.ae_lock||
       a.s1_override!=b.s1_override||a.smooth_override!=b.smooth_override||a.tv!=b.tv)goto unstable;
    for(i=0;i<5;i++)if(a.smoothing[i]!=b.smoothing[i])goto unstable;
    printk("<6>a7m3_m1_ae: MATCH exec=%08x ae_lock=%02x s1_lock=%08x smoothing=%02x,%02x,%02x,%02x,%02x s1_override=%02x smooth_override=%02x Tv_latched=%04x; sample only, no write\n",
        a.interval_exec,(unsigned)a.ae_lock,a.s1_lock,(unsigned)a.smoothing[0],(unsigned)a.smoothing[1],(unsigned)a.smoothing[2],
        (unsigned)a.smoothing[3],(unsigned)a.smoothing[4],(unsigned)a.s1_override,(unsigned)a.smooth_override,(unsigned)a.tv);
    return -125;
unstable:
    printk("<4>a7m3_m1_ae: UNSTABLE snapshot; no write\n");return -125;
}
void cleanup_module(void){}
