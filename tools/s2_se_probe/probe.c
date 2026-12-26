/* A7M3 4.03 read-only Star Eater candidate snapshot.
 * Never modifies target RTOS, MMIO, config or flash. Self-rejects load.
 * Values at snapshot time are not direct observations of executed stages. */
#include "expected.h"
extern long probe_kernel_read(void *dst, const void *src, unsigned long size);
extern int printk(const char *fmt, ...);
static int check(unsigned long addr,const unsigned char *expected,unsigned int len)
{
    unsigned char buf[96];unsigned int i;
    if(len>sizeof(buf)||probe_kernel_read(buf,(const void*)addr,len))return -1;
    for(i=0;i<len;i++)if(buf[i]!=expected[i])return -2;
    return 0;
}
struct sample {unsigned short a,b,c,tv;unsigned char dfe;};
static int snapshot(struct sample *s)
{
    unsigned int a=0,c=0,d=0;
    if(probe_kernel_read(&a,(const void*)0x6475957cUL,4)||
       probe_kernel_read(&c,(const void*)0x64758228UL,4)||
       probe_kernel_read(&d,(const void*)0x6475a59cUL,4))return -1;
    if(a!=0x6404d460U||c!=0x6404d560U||d!=0x6433f8e0U)return -2;
    if(probe_kernel_read(&s->a,(const void*)0x6404d49aUL,2)||
       probe_kernel_read(&s->b,(const void*)0x6404d4feUL,2)||
       probe_kernel_read(&s->c,(const void*)0x6404d56eUL,2)||
       probe_kernel_read(&s->tv,(const void*)0x64751294UL,2)||
       probe_kernel_read(&s->dfe,(const void*)0x64340d14UL,1))return -3;
    return 0;
}
int init_module(void)
{
    struct sample a,b;unsigned int i;int r;
    for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);++i){
        r=check(sigs[i].addr,sigs[i].data,sigs[i].len);
        if(r){printk("<4>a7m3_s2_se_probe: SIGNATURE_FAIL index=%u rc=%d; no patch\n",i,r);return -125;}
    }
    r=snapshot(&a);if(!r)r=snapshot(&b);
    if(r){printk("<4>a7m3_s2_se_probe: SNAPSHOT_FAIL rc=%d; no patch\n",r);return -125;}
    if(a.a!=b.a||a.b!=b.b||a.c!=b.c||a.tv!=b.tv||a.dfe!=b.dfe){
        printk("<4>a7m3_s2_se_probe: UNSTABLE snapshot; no patch\n");return -125;
    }
    printk("<6>a7m3_s2_se_probe: MATCH A=%04x B=%04x C=%04x Tv_latched=%04x DFE_byte=%02x override_hi=%x; sample only, no patch\n",
      (unsigned)a.a,(unsigned)a.b,(unsigned)a.c,(unsigned)a.tv,(unsigned)a.dfe,(unsigned)(a.dfe>>4));
    return -125;
}
void cleanup_module(void){}
