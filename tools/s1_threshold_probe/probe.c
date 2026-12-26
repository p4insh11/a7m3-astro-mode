/* A7M3 4.03 static-threshold snapshot, no RTOS modification.
 * Reject module load intentionally. All target reads use probe_kernel_read.
 * Output is an idle-time snapshot, not proof of capture-time behavior. */
#include "expected.h"
extern long probe_kernel_read(void *dst, const void *src, unsigned long size);
extern int printk(const char *fmt, ...);
static int check(unsigned long addr,const unsigned char *expected,unsigned int len)
{
    unsigned char actual[96];unsigned int i;
    if(len>sizeof(actual)||probe_kernel_read(actual,(const void*)addr,len))
        return -1;
    for(i=0;i<len;i++)if(actual[i]!=expected[i])return -2;
    return 0;
}
static int snapshot(unsigned short *dst)
{
    unsigned int slot_a=0,slot_b=0;
    if(probe_kernel_read(&slot_a,(const void*)0x6475957cUL,4)||
       probe_kernel_read(&slot_b,(const void*)0x64758228UL,4))return -1;
    /* Refuse unexpected relocated pointers; never chase arbitrary memory. */
    if(slot_a!=0x6404d460U||slot_b!=0x6404d560U)return -2;
    if(probe_kernel_read(dst+0,(const void*)0x6404d49aUL,2)||
       probe_kernel_read(dst+1,(const void*)0x6404d4feUL,2)||
       probe_kernel_read(dst+2,(const void*)0x6404d56eUL,2))return -3;
    return 0;
}
int init_module(void)
{
    unsigned short a[3],b[3]; unsigned int i;int r;
    for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
        r=check(sigs[i].addr,sigs[i].data,sigs[i].len);
        if(r){printk("<4>a7m3_s1_probe: SIGNATURE_FAIL index=%u rc=%d; no patch\n",i,r);return -125;}
    }
    r=snapshot(a);
    if(!r)r=snapshot(b);
    if(r){printk("<4>a7m3_s1_probe: SNAPSHOT_FAIL rc=%d; no patch\n",r);return -125;}
    for(i=0;i<3;i++)if(a[i]!=b[i]){
        printk("<4>a7m3_s1_probe: UNSTABLE snapshot; no patch\n");return -125;
    }
    printk("<6>a7m3_s1_probe: MATCH threshold_A=%04x threshold_B=%04x threshold_C=%04x; idle snapshot, no patch\n",(unsigned)a[0],(unsigned)a[1],(unsigned)a[2]);
    return -125;
}
void cleanup_module(void){}
