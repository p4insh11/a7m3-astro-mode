/* D16: one halfword in LCD profile RAM cache. No RTOS code edits, native calls,
 * MMIO, backup or filesystem API. Persistence/writeback absence not proven.
 * ON requires exact D15 LCD state and full matching source/cache. OFF restores
 * only exact marker matrix, independent of current output. */
#include "expected.h"
#include "extra.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int printk(const char *fmt,...);
#define LCD 0x64632312UL
#define EVF 0x6462e522UL
#define WORK 0x646303b0UL
#define TARGET (LCD+0x3aUL)
#define GATE 0x6462fd8aUL
#define LCD_GATE 0x6462fef2UL
static const unsigned short stock[9]={512,0,0,0,512,0,0,0,512};
static const unsigned short marker[9]={512,0,0,0,512,0,0,0,128};
static int same(const void *x,const void *y,unsigned int n){
 const unsigned char *a=x,*b=y;unsigned int i;
 for(i=0;i<n;i++)if(a[i]!=b[i])return 0;
 return 1;
}
static int signatures(void){
 unsigned char buf[96];unsigned int i;
 for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++)
  if(sigs[i].len>sizeof(buf)||probe_kernel_read(buf,(void*)sigs[i].addr,sigs[i].len)||!same(buf,sigs[i].data,sigs[i].len))return 0;
 for(i=0;i<sizeof(extra)/sizeof(extra[0]);i++)
  if(extra[i].len>sizeof(buf)||probe_kernel_read(buf,(void*)extra[i].addr,extra[i].len)||!same(buf,extra[i].data,extra[i].len))return 0;
 return 1;
}
struct state {unsigned int mode,idx,sel;unsigned char req,gate,r1,r2,config,fallback;};
static int state(struct state *s){
 return probe_kernel_read(&s->mode,(void*)0x6439a69c,4)||
 probe_kernel_read(&s->idx,(void*)0x6439c590,4)||
 probe_kernel_read(&s->sel,(void*)0x6439c594,4)||
 probe_kernel_read(&s->req,(void*)0x6465155d,1)||
 probe_kernel_read(&s->gate,(void*)0x6462fdff,1)||
 probe_kernel_read(&s->r1,(void*)0x6468bc88,1)||
 probe_kernel_read(&s->r2,(void*)0x6468b8b4,1)||
 probe_kernel_read(&s->config,(void*)0x6468bc90,1)||
 probe_kernel_read(&s->fallback,(void*)0x6468b453,1);
}
static int ssame(const struct state *a,const struct state *b){
 return a->mode==b->mode&&a->idx==b->idx&&a->sel==b->sel&&a->req==b->req&&a->gate==b->gate&&
 a->r1==b->r1&&a->r2==b->r2&&a->config==b->config&&a->fallback==b->fallback;
}
static int cls(const unsigned short *m){return same(m,stock,18)?0:(same(m,marker,18)?1:2);}
static int mat(unsigned long base,unsigned short *m){return probe_kernel_read(m,(void*)(base+0x2a),18);}
#ifdef READ
struct snap {struct state s;unsigned short lcd[9],evf[9],work[9];};
static int snap(struct snap *a){
 struct state end;
 return state(&a->s)||mat(LCD,a->lcd)||mat(EVF,a->evf)||mat(WORK,a->work)||state(&end)||!ssame(&a->s,&end);
}
int init_module(void){
 struct snap a,b;
 if(!signatures()){printk("<4>a7m3_d16_lcd: SIGNATURE_MISMATCH; no write\n");return -125;}
 if(snap(&a)||snap(&b)||!ssame(&a.s,&b.s)||!same(a.lcd,b.lcd,18)||!same(a.evf,b.evf,18)||!same(a.work,b.work,18)){
  printk("<4>a7m3_d16_lcd: SNAPSHOT_UNSTABLE; no write\n");return -125;}
 printk("<6>a7m3_d16_lcd: READ request=%02x gate=%02x mode=%u idx=%u selector=%u classes lcd=%d evf=%d work=%d last=%04x,%04x,%04x; no write\n",
 (unsigned)a.s.req,(unsigned)a.s.gate,a.s.mode,a.s.idx,a.s.sel,cls(a.lcd),cls(a.evf),cls(a.work),
 (unsigned)a.lcd[8],(unsigned)a.evf[8],(unsigned)a.work[8]);
 return -125;
}
#else
extern int guarded_store16(volatile unsigned short *,unsigned short);
extern int stop_machine(int (*fn)(void *),void *,const void *);
#ifdef OFF
#define FROM marker
#define TO stock
#define ACTION "RESTORE"
#else
#define FROM stock
#define TO marker
#define ACTION "MARKER"
#endif
static int result=9;
static int stable_mat(unsigned long base,const unsigned short *expected){
 unsigned short a[9],b[9];
 return !mat(base,a)&&!mat(base,b)&&same(a,b,18)&&same(a,expected,18);
}
#ifndef OFF
static int lcd_gate(void){
 struct state a,b;
 unsigned char l[0x70],w[0x70],g[0x82],h[0x82];
 if(state(&a)||a.mode!=0||a.idx!=14||a.sel!=0||a.req!=1||a.gate!=0||a.r1!=1||a.r2!=1||a.config||a.fallback)return 0;
 if(probe_kernel_read(l,(void*)LCD,0x70)||probe_kernel_read(w,(void*)WORK,0x70)||
 probe_kernel_read(g,(void*)LCD_GATE,0x82)||probe_kernel_read(h,(void*)GATE,0x82)||state(&b))return 0;
 return ssame(&a,&b)&&same(l,w,0x70)&&same(g,h,0x82)&&stable_mat(EVF,stock);
}
#endif
static void publish(void){
 unsigned long addr=TARGET&~31UL;
 __asm__ volatile(".inst 0xf57ff04f":::"memory");
 __asm__ volatile("mcr p15, 0, %0, c7, c10, 1"::"r"(addr):"memory");
 __asm__ volatile(".inst 0xf57ff04f":::"memory");
}
static int run(void *unused){
 (void)unused;
 if(!signatures()){result=2;return -22;}
#ifndef OFF
 if(!lcd_gate()){result=2;return -22;}
#endif
 if(stable_mat(LCD,TO)){result=1;return 0;}
 if(!stable_mat(LCD,FROM)){result=2;return -22;}
 if(guarded_store16((volatile unsigned short*)TARGET,TO[8])){result=4;return -5;}
 publish();
 if(stable_mat(LCD,TO)){result=0;return 0;}
 /* Exact stock state may be a native reload. Do not overwrite unknown contents. */
 if(stable_mat(LCD,FROM)){result=3;return -5;}
 result=4;return -5;
}
int init_module(void){
 int rc=stop_machine(run,0,0);
 if(!rc&&(result==0||result==1)&&stable_mat(LCD,TO))
  printk("<6>a7m3_d16_lcd: " ACTION "_OK %s LCD upstream last=%04x; one halfword, experimental\n",result?"already":"changed",(unsigned)TO[8]);
 else if(result==2)printk("<4>a7m3_d16_lcd: " ACTION "_REFUSED signature/state/source mismatch; no write\n");
 else if(result==3)printk("<4>a7m3_d16_lcd: " ACTION "_FAILED original state observed; STOP\n");
 else printk("<2>a7m3_d16_lcd: " ACTION "_STOP rc=%d state=%d; no further writes\n",rc,result);
 return -125;
}
#endif
void cleanup_module(void){}
