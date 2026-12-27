/* D18 high: LCD-only upstream cache, five bounded halfwords. Partial stages are
 * explicitly recognized for reverse restoration. RTOS not stopped; no flash,
 * direct backup or MMIO writes. Read variant samples known VPH registers only. */
#include "expected.h"
#include "extra.h"
#include "stages.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int printk(const char *fmt,...);
#define LCD 0x64632312UL
#define EVF 0x6462e522UL
#define WORK 0x646303b0UL
#define TARGET (LCD+0x2aUL)
#define GATE 0x6462fd8aUL
#define LCD_GATE 0x6462fef2UL
#define stock stages[0]
#define red stages[5]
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
static int stage(const unsigned short *m){int i;for(i=0;i<6;i++)if(same(m,stages[i],18))return i;return -1;}
static int mat(unsigned long base,unsigned short *m){return probe_kernel_read(m,(void*)(base+0x2a),18);}
static int stable_stage(unsigned long base){
 unsigned short a[9],b[9];
 if(mat(base,a)||mat(base,b)||!same(a,b,18))return -1;
 return stage(a);
}
#ifdef READ
extern int guarded_mmio_read32(const volatile unsigned int *,unsigned int *);
extern void *__arm_ioremap(unsigned long,unsigned long,unsigned int);
extern void __iounmap(volatile void *);
struct snap {struct state s;unsigned short lcd[9],evf[9],work[9];unsigned char d3ready;};
static int snap(struct snap *a){
 struct state end;
 return state(&a->s)||mat(LCD,a->lcd)||mat(EVF,a->evf)||mat(WORK,a->work)||
 probe_kernel_read(&a->d3ready,(void*)0x6468b586UL,1)||state(&end)||!ssame(&a->s,&end);
}
static int eqsnap(const struct snap *a,const struct snap *b){
 return ssame(&a->s,&b->s)&&same(a->lcd,b->lcd,18)&&same(a->evf,b->evf,18)&&same(a->work,b->work,18)&&a->d3ready==b->d3ready;
}
int init_module(void){
 struct snap a,b,c;
 unsigned int x[6],y[6],i,orv=0,andv=~0U;
 unsigned short native[9];void *page;volatile unsigned int *r;
 int l,e,w;
 if(!signatures()){printk("<4>a7m3_d18_high: SIGNATURE_MISMATCH; no write\n");return -125;}
 if(snap(&a)||snap(&b)||!eqsnap(&a,&b)){printk("<4>a7m3_d18_high: SNAPSHOT_UNSTABLE; no write\n");return -125;}
 l=stage(a.lcd);e=stage(a.evf);w=stage(a.work);
 printk("<6>a7m3_d18_high: RAM request=%02x gate=%02x mode=%u idx=%u selector=%u stages lcd=%d evf=%d work=%d; no write\n",
 (unsigned)a.s.req,(unsigned)a.s.gate,a.s.mode,a.s.idx,a.s.sel,l,e,w);
 /* Same VPH mapping and readiness checks as tested D3, plus exact known
  * LCD/EVF states. No MMIO during an unknown profile or intermediate stage. */
 if(a.s.sel||a.s.r1!=1||a.s.r2!=1||a.d3ready!=1||a.s.config||a.s.fallback||e!=0||
    (l!=0&&l!=5)||(w!=0&&w!=5)||
    !((a.s.req==1&&a.s.gate==0&&a.s.mode==0&&a.s.idx==14)||
      (a.s.req==2&&a.s.gate==1&&a.s.mode==1&&a.s.idx==2))){
  printk("<4>a7m3_d18_high: VPH_SKIPPED state not validated; no MMIO\n");return -125;
 }
 page=__arm_ioremap(0xf3445000UL,4096UL,0);
 if(!page){printk("<4>a7m3_d18_high: VPH_MAP_FAIL\n");return -125;}
 r=(volatile unsigned int*)((unsigned long)page+0x300);
 for(i=0;i<6;i++){if(guarded_mmio_read32(r+i,x+i))goto fault;orv|=x[i];andv&=x[i];}
 if(!orv||andv==~0U){__iounmap(page);printk("<4>a7m3_d18_high: VPH_BAD_BUS_OR_ZERO; STOP\n");return -125;}
 for(i=0;i<6;i++)if(guarded_mmio_read32(r+i,y+i))goto fault;
 __iounmap(page);
 if(!same(x,y,24)||snap(&c)||!eqsnap(&a,&c)){printk("<4>a7m3_d18_high: VPH_UNSTABLE; no write\n");return -125;}
 for(i=0;i<8;i++)native[i]=(x[i/2]>>((i&1)?0:16))&0x7ff;
 native[8]=x[4]&0x7ff;
 printk("<6>a7m3_d18_high: VPH stage=%d en=%u regs=%08x,%08x,%08x,%08x,%08x,%08x; no write\n",
 stage(native),x[5]&1U,x[0],x[1],x[2],x[3],x[4],x[5]);return -125;
fault:
 __iounmap(page);printk("<4>a7m3_d18_high: MMIO_READ_FAULT; STOP\n");return -125;
}
#else
extern int guarded_store16(volatile unsigned short *,unsigned short);
extern int stop_machine(int (*fn)(void *),void *,const void *);
#ifdef OFF
#define DEST 0
#define ACTION "RESTORE"
#else
#define DEST 5
#define ACTION "PATCH"
#endif
static int result=9,start=-1,last=-1;
#ifndef OFF
static int lcd_gate(void){
 struct state a,b;unsigned char l[0x70],w[0x70],g[0x82],h[0x82];
 if(state(&a)||a.mode!=0||a.idx!=14||a.sel!=0||a.req!=1||a.gate!=0||a.r1!=1||a.r2!=1||a.config||a.fallback)return 0;
 if(probe_kernel_read(l,(void*)LCD,0x70)||probe_kernel_read(w,(void*)WORK,0x70)||
 probe_kernel_read(g,(void*)LCD_GATE,0x82)||probe_kernel_read(h,(void*)GATE,0x82)||state(&b))return 0;
 return ssame(&a,&b)&&same(l,w,0x70)&&same(g,h,0x82)&&stable_stage(EVF)==0&&stable_stage(WORK)==0;
}
#endif
static void publish(unsigned long addr){
 addr&=~31UL;
 __asm__ volatile(".inst 0xf57ff04f":::"memory");
 __asm__ volatile("mcr p15, 0, %0, c7, c10, 1"::"r"(addr):"memory");
 __asm__ volatile(".inst 0xf57ff04f":::"memory");
}
static int run(void *unused){
 int cur,next,j;unsigned long addr;(void)unused;
 if(!signatures()){result=2;return -22;}
 start=last=stable_stage(LCD);
 if(start<0){result=2;return -22;}
 if(start==DEST){result=1;return 0;}
#ifndef OFF
 if(start!=0||!lcd_gate()){result=2;return -22;}
#endif
 cur=start;
 while(cur!=DEST){
  if(stable_stage(LCD)!=cur){result=4;return -5;}
  next=cur+(DEST>cur?1:-1);
  j=order[DEST>cur?cur:next];addr=TARGET+2*j;
  if(guarded_store16((volatile unsigned short*)addr,stages[next][j])){result=4;return -5;}
  publish(addr);
  last=stable_stage(LCD);
  if(last!=next){result=4;return -5;}
  cur=next;
 }
 result=0;return 0;
}
int init_module(void){
 int rc=stop_machine(run,0,0);
 if(!rc&&(result==0||result==1)&&stable_stage(LCD)==DEST)
  printk("<6>a7m3_d18_high: " ACTION "_OK %s stage=%d; LCD source only, experimental\n",result?"already":"changed",DEST);
 else if(result==2)printk("<4>a7m3_d18_high: " ACTION "_REFUSED signature/state/source mismatch; no write\n");
 else printk("<2>a7m3_d18_high: " ACTION "_STOP rc=%d start=%d last=%d; no further writes\n",rc,start,last);
 return -125;
}
#endif
void cleanup_module(void){}
