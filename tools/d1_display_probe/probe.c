/* Read-only A7M3 4.03 panel selector + native matrix source snapshot.
 * No MMIO, no RTOS command, no writes to camera or persistent configuration.
 * Signature gate and -ECANCELED self-rejection. */
#include "expected.h"
extern long probe_kernel_read(void *dst,const void *src,unsigned long size);
extern int printk(const char *fmt,...);
struct snapshot { unsigned int dev; unsigned char ready,def_ready; unsigned short mat[9]; };
static int get(struct snapshot *s)
{
    /* Values 0..4 have independent branches in the native matrix loader. */
    static const unsigned long source[5]={0x646303daUL,0x64630d7aUL,0x646302f8UL,0x646318baUL,0x64630a10UL};
    unsigned int i;
    if(probe_kernel_read(&s->dev,(const void*)0x6439c594UL,4) ||
       probe_kernel_read(&s->ready,(const void*)0x6468bc88UL,1) ||
       probe_kernel_read(&s->def_ready,(const void*)0x6468b586UL,1))return -1;
    if(s->dev>4)return -2;
    if(!s->ready || (s->dev==0 && !s->def_ready)){
        for(i=0;i<9;i++)s->mat[i]=(i==0||i==4||i==8)?512:0;
    }else if(probe_kernel_read(s->mat,(const void*)source[s->dev],18))return -3;
    return 0;
}
int init_module(void)
{
    unsigned char buf[96];unsigned int i,j;struct snapshot a,b;int r;
    for(i=0;i<sizeof(sigs)/sizeof(sigs[0]);i++){
        if(sigs[i].len>sizeof(buf)||probe_kernel_read(buf,(const void*)sigs[i].addr,sigs[i].len)){
            printk("<4>a7m3_d1_display: SIGNATURE_READ_FAIL index=%u; no write\n",i);return -125;
        }
        for(j=0;j<sigs[i].len;j++)if(buf[j]!=sigs[i].data[j]){
            printk("<4>a7m3_d1_display: SIGNATURE_MISMATCH index=%u; no write\n",i);return -125;
        }
    }
    r=get(&a);if(!r)r=get(&b);
    if(r){printk("<4>a7m3_d1_display: SNAPSHOT_FAIL rc=%d; no write\n",r);return -125;}
    if(a.dev!=b.dev||a.ready!=b.ready||a.def_ready!=b.def_ready)goto unstable;
    for(i=0;i<9;i++)if(a.mat[i]!=b.mat[i])goto unstable;
    printk("<6>a7m3_d1_display: MATCH selector=%u ready=%u default_ready=%u ccm=%04x,%04x,%04x,%04x,%04x,%04x,%04x,%04x,%04x; source only, no MMIO, no write\n",
        a.dev,(unsigned)a.ready,(unsigned)a.def_ready,(unsigned)a.mat[0],(unsigned)a.mat[1],(unsigned)a.mat[2],(unsigned)a.mat[3],(unsigned)a.mat[4],(unsigned)a.mat[5],(unsigned)a.mat[6],(unsigned)a.mat[7],(unsigned)a.mat[8]);
    return -125;
unstable:
    printk("<4>a7m3_d1_display: UNSTABLE snapshot; no write\n");return -125;
}
void cleanup_module(void){}
