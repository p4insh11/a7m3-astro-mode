/* Experimental A7M3 4.03 VPH CCM channel test, one shot on/off.
 * Writes four exact D3-observed hardware words, no enable/reserved bits,
 * no RTOS RAM/code, no file/Flash IO, no resident loop.
 * Active visible panel required. No proof of RTOS quiescence.
 */
#include "expected.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int guarded_mmio_read32(const volatile unsigned int *src,unsigned int *dst);
extern int guarded_mmio_write32(volatile unsigned int *dst,unsigned int value);
extern void *__arm_ioremap(unsigned long phys,unsigned long size,unsigned int mtype);
extern void __iounmap(volatile void *addr);
extern int printk(const char *fmt,...);
#define N 6
#define COUNT 4
/* Exact D3 live stock snapshot, not a guessed register image. */
static const unsigned int stock[N]={0x02000000,0x00000000,0x02000000,0x00000000,0x00000200,0x00000001};
/* D4 row 0 appeared green. D5 tests rows 1 and 2 separately.
 * Equal 85/86/85 input weights avoid assuming input RGB order.
 * Keep 16/512 on other diagonal components for legibility. */
#ifdef ROW2
static const unsigned int red[N]={0x00100000,0x00000000,0x00100000,0x00550056,0x00000055,0x00000001};
static const unsigned char order[COUNT]={3,4,0,2};
#define PROFILE "row2"
#else
static const unsigned int red[N]={0x00100000,0x00000055,0x00560055,0x00000000,0x00000010,0x00000001};
static const unsigned char order[COUNT]={1,2,0,4};
#define PROFILE "row1"
#endif
#ifdef RESTORE
#define FROM red
#define TO stock
#define ACTION "RESTORE"
#else
#define FROM stock
#define TO red
#define ACTION "PATCH"
#endif
static int signatures(void){
 unsigned char b[96];unsigned int i,j;
 for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
  if(sigs[i].len>sizeof(b)||probe_kernel_read(b,(void*)sigs[i].addr,sigs[i].len))return -1;
  for(j=0;j<sigs[i].len;j++)if(b[j]!=sigs[i].data[j])return -2;
 }
 return 0;
}
#ifndef RESTORE
static int source_gate(void){
 unsigned int sel=~0U; unsigned char a=0,b=0;unsigned short m[9];unsigned int i;
 if(probe_kernel_read(&sel,(void*)0x6439c594UL,4)||
    probe_kernel_read(&a,(void*)0x6468bc88UL,1)||
    probe_kernel_read(&b,(void*)0x6468b586UL,1)||
    probe_kernel_read(m,(void*)0x646303daUL,18))return 0;
 if(sel!=0||a!=1||b!=1)return 0;
 for(i=0;i<9;i++)if(m[i]!=((i==0||i==4||i==8)?512:0))return 0;
 return 1;
}
#endif
static unsigned int index_at(unsigned int i){
#ifdef RESTORE
 return order[COUNT-1-i];
#else
 return order[i];
#endif
}
static int snap(volatile unsigned int *r,unsigned int *v){
 unsigned int i;
 for(i=0;i<N;i++)if(guarded_mmio_read32(r+i,v+i))return -1;
 return 0;
}
static int same(const unsigned int *a,const unsigned int *b){
 unsigned int i;for(i=0;i<N;i++)if(a[i]!=b[i])return 0;return 1;
}
static int stable(volatile unsigned int *r,unsigned int *v){
 unsigned int b[N];
 if(snap(r,v)||snap(r,b))return -1;
 return same(v,b)?0:-2;
}
/* Returns 1 on exact stable state, 0 on stable state mismatch, negative on read fault/unstable. */
static int matches(volatile unsigned int *r,const unsigned int *want){
 unsigned int a[N];int rc=stable(r,a);
 return rc?rc:same(a,want);
}
static int write_word(volatile unsigned int *r,unsigned int k,unsigned int v){
 int rc;
 if(k!=0&&k!=1&&k!=2&&k!=3&&k!=4)return -22;
 rc=guarded_mmio_write32(r+k,v);
 __asm__ volatile(".inst 0xf57ff04f":::"memory"); /* DSB after device store */
 return rc;
}
static int run(volatile unsigned int *r){
 unsigned int a[N],mid[N],i,k,n=0;
 int rc=stable(r,a);
 if(rc){printk("<4>a7m3_d5_channel: " PROFILE " " ACTION "_REFUSED snapshot error=%d; no write\n",rc);return -1;}
 if(same(a,TO)){
  printk("<6>a7m3_d5_channel: " PROFILE " " ACTION "_OK already exact six words; no write\n");return 0;
 }
 if(!same(a,FROM)){
  printk("<4>a7m3_d5_channel: " PROFILE " " ACTION "_REFUSED regs=%08x,%08x,%08x,%08x,%08x,%08x; no write\n",
    a[0],a[1],a[2],a[3],a[4],a[5]);return -1;
 }
 for(i=0;i<N;i++)mid[i]=FROM[i];
 for(i=0;i<COUNT;i++){
   if(matches(r,mid)!=1)break;
   k=index_at(i);
   if(write_word(r,k,TO[k]))break;
   mid[k]=TO[k];n++;
 }
 if(n==COUNT&&matches(r,TO)==1){
  printk("<6>a7m3_d5_channel: " PROFILE " " ACTION "_OK changed regs=%08x,%08x,%08x,%08x,%08x,%08x; experimental MMIO\n",
     TO[0],TO[1],TO[2],TO[3],TO[4],TO[5]);return 0;
 }
 /* Native writer may have changed state. Roll back ONLY exact intermediate,
  * never overwrite unknown/mixed registers; no repeat or forced writes. */
 if(matches(r,mid)!=1)goto stop;
 while(n){
  if(matches(r,mid)!=1)goto stop;
  k=index_at(--n);
  if(write_word(r,k,FROM[k]))goto stop;
  mid[k]=FROM[k];
 }
 if(matches(r,FROM)!=1)goto stop;
 printk("<3>a7m3_d5_channel: " PROFILE " " ACTION "_FAILED reversed to exact input; STOP\n");return -1;
stop:
 printk("<2>a7m3_d5_channel: " PROFILE " " ACTION "_STOP ambiguous or changed state; do not repeat; normally reboot when idle\n");return -1;
}
int init_module(void){
 void *page;
 if(signatures()){
  printk("<4>a7m3_d5_channel: " PROFILE " " ACTION "_REFUSED signature; no register access\n");return -125;
 }
#ifndef RESTORE
 if(!source_gate()){
  printk("<4>a7m3_d5_channel: " PROFILE " PATCH_REFUSED source mismatch; no register access\n");return -125;
 }
#endif
 page=__arm_ioremap(0xf3445000UL,4096UL,0);
 if(!page){
  printk("<4>a7m3_d5_channel: " PROFILE " " ACTION "_REFUSED map fail; no register access\n");return -125;
 }
 /* No stop_machine: it cannot synchronize with RTOS and could stall Linux
  * display-related work during MMIO. Each write guarded by full snapshots. */
 printk("<6>a7m3_d5_channel: " PROFILE " " ACTION "_BEGIN one-shot exact register test\n");
 run((volatile unsigned int*)((unsigned long)page+0x300));
 __iounmap(page);
 return -125;
}
void cleanup_module(void){}
