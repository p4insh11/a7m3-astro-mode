/* D3 diagnostic, no writes to VPH. Device mapping only with active visible panel.
 * Six aligned 32-bit registers exactly used in native RMW setters.
 * Never scans or reads other addresses. Synchronous fault guarded, not all bus failures.
 */
#include "expected.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int guarded_mmio_read32(const volatile unsigned int *src,unsigned int *dst);
extern void *__arm_ioremap(unsigned long phys,unsigned long size,unsigned int mtype);
extern void __iounmap(volatile void *addr);
extern int printk(const char *fmt,...);
static int signatures(void){
 unsigned char b[96];unsigned int i,j;
 for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
   if(sigs[i].len>sizeof(b)||probe_kernel_read(b,(void*)sigs[i].addr,sigs[i].len))return -1;
   for(j=0;j<sigs[i].len;j++)if(b[j]!=sigs[i].data[j])return -2;
 }
 return 0;
}
static int source_gate(void){
 unsigned int sel=~0U;unsigned char a=0,b=0;unsigned short m[9];unsigned int i;
 if(probe_kernel_read(&sel,(void*)0x6439c594UL,4)||
    probe_kernel_read(&a,(void*)0x6468bc88UL,1)||
    probe_kernel_read(&b,(void*)0x6468b586UL,1)||
    probe_kernel_read(m,(void*)0x646303daUL,18))return 0;
 if(sel!=0||a!=1||b!=1)return 0;
 for(i=0;i<9;i++)if(m[i]!=((i==0||i==4||i==8)?512:0))return 0;
 return 1;
}
int init_module(void){
 void *page;
 volatile unsigned int *r;
 unsigned int i,a[6],b[6],orv=0,andv=~0U;
 if(signatures()||!source_gate()){
  printk("<4>a7m3_d11_marker_read: REFUSED signature/source mismatch; no MMIO access\n");return -125;
 }
 /* Stock mmc_drv.ko uses __arm_ioremap(..., size, 0) for device memory.
  * ioremap does not itself read or write registers. */
 page=__arm_ioremap(0xf3445000UL,4096UL,0);
 if(!page){printk("<4>a7m3_d11_marker_read: MAP_FAIL; no register access\n");return -125;}
 r=(volatile unsigned int*)((unsigned long)page+0x300);
 printk("<6>a7m3_d11_marker_read: BEGIN six native CCM words; no register write\n");
 for(i=0;i<6;i++){
   if(guarded_mmio_read32(r+i,&a[i]))goto fault;
   orv|=a[i];andv&=a[i];
 }
 if(andv==~0U||orv==0){__iounmap(page);printk("<4>a7m3_d11_marker_read: BAD_BUS_OR_ZERO; STOP, no write\n");return -125;}
 for(i=0;i<6;i++)if(guarded_mmio_read32(r+i,&b[i]))goto fault;
 __iounmap(page);
 for(i=0;i<6;i++)if(a[i]!=b[i]){
  printk("<4>a7m3_d11_marker_read: UNSTABLE; no write\n");return -125;
 }
 printk("<6>a7m3_d11_marker_read: MATCH regs=%08x,%08x,%08x,%08x,%08x,%08x en=%u ccm=%03x,%03x,%03x,%03x,%03x,%03x,%03x,%03x,%03x; read only\n",
 a[0],a[1],a[2],a[3],a[4],a[5],a[5]&1U,
 (a[0]>>16)&0x7ff,a[0]&0x7ff,(a[1]>>16)&0x7ff,a[1]&0x7ff,(a[2]>>16)&0x7ff,a[2]&0x7ff,(a[3]>>16)&0x7ff,a[3]&0x7ff,a[4]&0x7ff);
 return -125;
fault:
 __iounmap(page);printk("<4>a7m3_d11_marker_read: MMIO_READ_FAULT index=%u; STOP, no write\n",i);return -125;
}
void cleanup_module(void){}
