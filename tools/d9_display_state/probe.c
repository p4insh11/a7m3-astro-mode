/* Observe native display transition state in RAM. No MMIO or target writes. */
#include "expected.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int printk(const char *fmt,...);
static const unsigned long addr[]={0x6439a678,0x6468b44c,0x6439a668,0x6439a694,0x6439a6f8,0x6439c594};
static const unsigned int width[]={4,1,4,4,4,4};
static int sample(unsigned int *s){
 unsigned int i;
 for(i=0;i<sizeof(addr)/sizeof(addr[0]);i++){
   s[i]=0;
   if(probe_kernel_read(&s[i],(void*)addr[i],width[i]))return -1;
 }
 return 0;
}
int init_module(void){
 unsigned int i,j,a[6],b[6]; unsigned char buf[96];
 for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
   if(sigs[i].len>sizeof(buf)||probe_kernel_read(buf,(void*)sigs[i].addr,sigs[i].len)){
     printk("<4>a7m3_d9_display_state: SIGNATURE_READ_FAIL %u; no write\n",i);return -125;
   }
   for(j=0;j<sigs[i].len;j++)if(buf[j]!=sigs[i].data[j]){
     printk("<4>a7m3_d9_display_state: SIGNATURE_MISMATCH %u; no write\n",i);return -125;
   }
 }
 if(sample(a)||sample(b)){printk("<4>a7m3_d9_display_state: SNAPSHOT_FAIL; no write\n");return -125;}
 for(i=0;i<6;i++)if(a[i]!=b[i]){printk("<4>a7m3_d9_display_state: UNSTABLE; no write\n");return -125;}
 printk("<6>a7m3_d9_display_state: MATCH s0=%08x s1=%02x s2=%08x s3=%08x s4=%08x selector=%u; RAM only, no MMIO, no write\n",a[0],a[1],a[2],a[3],a[4],a[5]);
 return -125;
}
void cleanup_module(void){}
