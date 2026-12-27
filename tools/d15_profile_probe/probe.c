/* ILCE-7M3 4.03 native profile probe: read-only RAM, no native calls or MMIO. */
#include "expected.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int printk(const char *fmt,...);
struct state {
 unsigned int mode,index,selector;
 unsigned char request,gate,ready,config,fallback,ready2;
};
struct snapshot {
 struct state s;
 unsigned char working_gate[0x82], upstream_gate[0x82];
 unsigned char working_ccm[0x70], upstream_ccm[0x70];
};
static int same(const void *x,const void *y,unsigned int n)
{
 const unsigned char *a=x,*b=y;unsigned int i;
 for(i=0;i<n;i++)if(a[i]!=b[i])return 0;
 return 1;
}
static int state(struct state *s)
{
 return probe_kernel_read(&s->mode,(void*)0x6439a69c,4)||
 probe_kernel_read(&s->index,(void*)0x6439c590,4)||
 probe_kernel_read(&s->selector,(void*)0x6439c594,4)||
 probe_kernel_read(&s->request,(void*)0x6465155d,1)||
 probe_kernel_read(&s->gate,(void*)0x6462fdff,1)||
 probe_kernel_read(&s->ready,(void*)0x6468bc88,1)||
 probe_kernel_read(&s->config,(void*)0x6468bc90,1)||
 probe_kernel_read(&s->fallback,(void*)0x6468b453,1)||
 probe_kernel_read(&s->ready2,(void*)0x6468b8b4,1);
}
static unsigned int group(const struct state *s)
{
 unsigned int conf=s->ready?s->config:0;
 if(s->mode>=1&&s->mode<=3)return s->mode;
 return (conf?(conf>>4):s->fallback)?4:0;
}
static unsigned int index(const struct state *s) {return s->index<=15?s->index:0;}
static int ssame(const struct state *a,const struct state *b)
{
 return a->mode==b->mode&&a->index==b->index&&a->selector==b->selector&&
 a->request==b->request&&a->gate==b->gate&&a->ready==b->ready&&
 a->config==b->config&&a->fallback==b->fallback&&a->ready2==b->ready2;
}
static int sample(struct snapshot *a)
{
 struct state end;unsigned int g,i;
 if(state(&a->s))return -1;
 g=group(&a->s);i=index(&a->s);
 if(probe_kernel_read(a->working_gate,(void*)0x6462fd8a,0x82)||
 probe_kernel_read(a->upstream_gate,(void*)gate_addr[g],0x82)||
 probe_kernel_read(a->working_ccm,(void*)0x646303b0,0x70)||
 probe_kernel_read(a->upstream_ccm,(void*)ccm_addr[g][i],0x70)||
 state(&end))return -1;
 return ssame(&a->s,&end)?0:-2;
}
int init_module(void)
{
 unsigned int i,g,k;unsigned char buf[96];struct snapshot a,b;
 for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
  if(sigs[i].len>sizeof(buf)||probe_kernel_read(buf,(void*)sigs[i].addr,sigs[i].len)){
   printk("<4>a7m3_d15_profile: SIGNATURE_READ_FAIL %u; no write\n",i);return -125;
  }
  if(!same(buf,sigs[i].data,sigs[i].len)){
   printk("<4>a7m3_d15_profile: SIGNATURE_MISMATCH %u; no write\n",i);return -125;
  }
 }
 if(sample(&a)||sample(&b)||!ssame(&a.s,&b.s)||
 !same(a.working_gate,b.working_gate,0x82)||!same(a.upstream_gate,b.upstream_gate,0x82)||
 !same(a.working_ccm,b.working_ccm,0x70)||!same(a.upstream_ccm,b.upstream_ccm,0x70)){
  printk("<4>a7m3_d15_profile: SNAPSHOT_FAIL_OR_UNSTABLE; no write\n");return -125;
 }
 g=group(&a.s);k=index(&a.s);
 printk("<6>a7m3_d15_profile: MATCH request=%02x gate=%02x mode=%u idx=%u selector=%u ready=%u,%u config=%02x fallback=%02x group=%u table=%u\n",
 (unsigned)a.s.request,(unsigned)a.s.gate,a.s.mode,a.s.index,a.s.selector,(unsigned)a.s.ready,(unsigned)a.s.ready2,
 (unsigned)a.s.config,(unsigned)a.s.fallback,g,k);
 printk("<6>a7m3_d15_profile: sources gate=%08lx ccm=%08lx gate_equal=%u ccm_equal=%u matrix_equal=%u; RAM only no write\n",
 gate_addr[g],ccm_addr[g][k],same(a.working_gate,a.upstream_gate,0x82),same(a.working_ccm,a.upstream_ccm,0x70),same(a.working_ccm+0x2a,a.upstream_ccm+0x2a,18));
 return -125;
}
void cleanup_module(void){}
