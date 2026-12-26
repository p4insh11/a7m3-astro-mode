/* A7M3 4.03 D2 experimental RAM-only display matrix SOURCE.
 * No hardware register access, no RTOS code edits, no file IO, no native calls.
 * Linux stop_machine DOES NOT stop RTOS. May be overwritten by native reload.
 * Stock source exact identity confirmed on this camera. Restore exact identity.
 */
#include "expected.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int guarded_store16(volatile unsigned short *dst,unsigned short val);
extern int printk(const char *fmt,...);
extern int stop_machine(int (*fn)(void *),void *data,const void *cpus);
#define TARGET 0x646303daUL
#define COUNT 5
static const unsigned short stock[9]={512,0,0,0,512,0,0,0,512};
/* First diagnostic: nominal half peak red and small residual green/blue.
 * Residual ensures some visibility even if channel order differs. */
static const unsigned short red[9]={54,183,19,0,16,0,0,0,16};
static const unsigned char order[COUNT]={1,2,0,4,8};
#ifdef RESTORE
#define FROM red
#define TO stock
#define ACTION "RESTORE"
#else
#define FROM stock
#define TO red
#define ACTION "OVERRIDE"
#endif
static int state=9;
static int same(const unsigned short *a,const unsigned short *b){
 unsigned int i;for(i=0;i<9;i++)if(a[i]!=b[i])return 0;return 1;
}
static int snap(unsigned short *a){return probe_kernel_read(a,(void*)TARGET,18);}
static int stable_eq(const unsigned short *want){
 unsigned short a[9],b[9];
 return !snap(a)&&!snap(b)&&same(a,b)&&same(a,want);
}
static int verify_signatures(void){
 unsigned char b[96];unsigned int i,j;
 for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
  if(sigs[i].len>sizeof(b)||probe_kernel_read(b,(void*)sigs[i].addr,sigs[i].len))return -1;
  for(j=0;j<sigs[i].len;j++)if(b[j]!=sigs[i].data[j])return -2;
 }
 return 0;
}
#ifndef RESTORE
static int gate(void){
 unsigned int sel=~0U; unsigned char a,b,c,d,e,f;
 if(probe_kernel_read(&sel,(void*)0x6439c594UL,4)||
    probe_kernel_read(&a,(void*)0x6468bc88UL,1)||
    probe_kernel_read(&b,(void*)0x6468b586UL,1)||
    probe_kernel_read(&c,(void*)0x6468b8b4UL,1)||
    probe_kernel_read(&d,(void*)0x6462fdfeUL,1)||
    probe_kernel_read(&e,(void*)0x6462d0c1UL,1)||
    probe_kernel_read(&f,(void*)0x6462fdffUL,1))return 0;
 return sel==0&&a==1&&b==1&&c==1&&d==1&&e==1&&f==0;
}
#endif
static unsigned int index_at(unsigned int i){
#ifdef RESTORE
 return order[COUNT-1-i];
#else
 return order[i];
#endif
}
static void publish(void){
 unsigned long a;
 __asm__ volatile(".inst 0xf57ff04f":::"memory");
 for(a=TARGET&~31UL;a<=((TARGET+17)&~31UL);a+=32)
  __asm__ volatile("mcr p15, 0, %0, c7, c10, 1"::"r"(a):"memory");
 __asm__ volatile(".inst 0xf57ff04f":::"memory");
}
static int run(void *unused){
 unsigned short mid[9];unsigned int i,k,n=0; (void)unused;
 if(verify_signatures()){state=2;return -22;}
#ifndef RESTORE
 if(!gate()){state=2;return -22;}
#endif
 if(stable_eq(TO)){state=1;return 0;}
 if(!stable_eq(FROM)){state=2;return -22;}
 for(i=0;i<9;i++)mid[i]=FROM[i];
 for(i=0;i<COUNT;i++){
  if(!stable_eq(mid))break;
  k=index_at(i);
  if(guarded_store16((volatile unsigned short*)(TARGET+2*k),TO[k]))break;
  mid[k]=TO[k];n++;
 }
 publish();
 if(n==COUNT&&stable_eq(TO)){state=0;return 0;}
 /* Reverse only the exact partial state we created. Never clobber a foreign state. */
 if(!stable_eq(mid)){state=4;return -5;}
 while(n){
  k=index_at(--n);
  if(guarded_store16((volatile unsigned short*)(TARGET+2*k),FROM[k])){
   publish();state=4;return -5;
  }
  mid[k]=FROM[k];
  if(!stable_eq(mid)){publish();state=4;return -5;}
 }
 publish();
 state=stable_eq(FROM)?3:4;
 return -5;
}
int init_module(void){
 int rc=stop_machine(run,0,0);
 if(!rc&&(state==0||state==1)&&stable_eq(TO))
  printk("<6>a7m3_d2_red: " ACTION "_OK %s source matrix verified; no MMIO; experimental\n",state?"already":"changed");
 else if(state==2)printk("<4>a7m3_d2_red: " ACTION "_REFUSED signature/gate/source mismatch; no write\n");
 else if(state==3)printk("<3>a7m3_d2_red: " ACTION "_FAILED reversed to input; STOP\n");
 else printk("<2>a7m3_d2_red: " ACTION "_STOP rc=%d state=%d; do not shoot, restore/reboot when idle\n",rc,state);
 return -125;
}
void cleanup_module(void){}
