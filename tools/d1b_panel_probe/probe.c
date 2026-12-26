/* Read-only native PNL request and matrix gate candidate snapshot, not physical power state. */
#include "expected.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int printk(const char *fmt,...);
struct sample {unsigned int sel; unsigned char request,lcd,evf,ready,ready2,gate_default,gate_special,gate_next;};
static int sample(struct sample *s){
 return probe_kernel_read(&s->sel,(void*)0x6439c594,4) ||
 probe_kernel_read(&s->request,(void*)0x6465155d,1) ||
 probe_kernel_read(&s->lcd,(void*)0x6465268e,1) ||
 probe_kernel_read(&s->evf,(void*)0x64652a0a,1) ||
 probe_kernel_read(&s->ready,(void*)0x6468bc88,1) ||
 probe_kernel_read(&s->ready2,(void*)0x6468b8b4,1) ||
 probe_kernel_read(&s->gate_default,(void*)0x6462fdfe,1) ||
 probe_kernel_read(&s->gate_special,(void*)0x6462d0c1,1) ||
 probe_kernel_read(&s->gate_next,(void*)0x6462fdff,1);
}
int init_module(void){
 unsigned int i,j;unsigned char buf[96];struct sample a,b;
 for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
   if(sigs[i].len>sizeof(buf)||probe_kernel_read(buf,(void*)sigs[i].addr,sigs[i].len)){
     printk("<4>a7m3_d1b_panel: SIGNATURE_READ_FAIL %u; no write\n",i);return -125;
   }
   for(j=0;j<sigs[i].len;j++)if(buf[j]!=sigs[i].data[j]){
     printk("<4>a7m3_d1b_panel: SIGNATURE_MISMATCH %u; no write\n",i);return -125;
   }
 }
 if(sample(&a)||sample(&b)){printk("<4>a7m3_d1b_panel: SNAPSHOT_FAIL; no write\n");return -125;}
 if(a.sel!=b.sel||a.request!=b.request||a.lcd!=b.lcd||a.evf!=b.evf||
 a.ready!=b.ready||a.ready2!=b.ready2||a.gate_default!=b.gate_default||
 a.gate_special!=b.gate_special||a.gate_next!=b.gate_next){
  printk("<4>a7m3_d1b_panel: UNSTABLE; no write\n");return -125;
 }
 printk("<6>a7m3_d1b_panel: MATCH selector=%u request=%02x lcd_mode=%02x evf_mode=%02x gate_ready=%u,%u gate_cfg=%02x,%02x,%02x; request/config only, no MMIO, no write\n",a.sel,(unsigned)a.request,(unsigned)a.lcd,(unsigned)a.evf,(unsigned)a.ready,(unsigned)a.ready2,(unsigned)a.gate_default,(unsigned)a.gate_special,(unsigned)a.gate_next);
 return -125;
}
void cleanup_module(void){}
