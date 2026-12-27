/* Executed only in actual native menu callback. The globally owned root is
 * never changed. A private shadow is queried but never published. */
#include "preview.h"
typedef int (*count_fn)(void*,int*);
typedef int (*sub_fn)(void*,int,void**);
typedef void (*place_fn)(void*,void*,const short*,int);
typedef void (*image_fn)(void*,u32,int);
#define WORD(p,o) (*(volatile u32*)((unsigned char*)(p)+(o)))
#define BAR() __asm__ volatile("dmb ish":::"memory")
__attribute__((section(".text.e14blob"),noinline,visibility("hidden")))
void e14_preview(void *self,const struct e14_params*p){
    volatile struct e14_marker*m=(void*)p->marker;
    volatile u32*root=(void*)p->root;
    if(!self||WORD(self,0)!=p->vptr||WORD(self,0x181ac)!=p->root||
       WORD(self,0x1c8)!=6||root[0]!=p->cc+0x918ec8u||root[2]!=6||
       root[1]!=p->vu+0x8f311cu||root[5]!=1||root[6]<1||root[6]>6||
       WORD(self,0x1840)!=p->icon_vptr||WORD(self,0x2720)!=p->icon_vptr||
       WORD(p->icon_vptr,0x104)!=p->icon_vptr-0x121e7f0u+0x123861u)return;
    u32 phase=m->phase;
    if(phase==1||phase==3)return;
    /* Acquire exclusive callback ownership; other threads still call stock. */
    if(!__atomic_compare_exchange_n(&m->phase,&phase,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
    place_fn place=(void*)(p->vu+0x58186bu);
    unsigned char*icon=(unsigned char*)self+0x1840;
    unsigned char*bar=(unsigned char*)self+0x2720;
    image_fn image=(void*)WORD(p->icon_vptr,0x104);
    short r[4];
    r[0]=533;r[1]=0;r[2]=91;r[3]=66;
    if(m->request||phase==4){
        r[0]=r[1]=r[2]=r[3]=0;
        if(m->spare[3]&&m->self==(u32)self){
            place(self,icon,r,0);
            image(icon,m->spare[0],m->spare[1]);
            m->spare[2]=WORD(icon,0x210)==m->spare[0];
        }
        u32 expected=p->hook;
        m->restored=__atomic_compare_exchange_n((u32*)p->slot,&expected,p->stock,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)||expected==p->stock;
        BAR();m->phase=3;return;
    }
    if(m->hits&&m->self!=(u32)self)goto fail;
    if(!m->hits){m->spare[0]=WORD(icon,0x210);m->spare[1]=*((volatile unsigned char*)icon+0x207);}
    m->self=(u32)self;
    m->root_before=WORD(self,0x181ac);
    register u32 tid __asm__("r0");
    register u32 nr __asm__("r7")=224;
    __asm__ volatile("svc #0":"=r"(tid):"r"(nr):"memory","cc");
    m->tid=tid;
    const volatile u32*origkids=(void*)root[1];
    /* Verify each known native category is still the one owned by this root. */
    if(origkids[0]!=p->vu+0xa69c88u||origkids[1]!=p->vu+0xa67274u||
       origkids[2]!=p->vu+0xa6c388u||origkids[3]!=p->vu+0xa6c3b0u||
       origkids[4]!=p->vu+0xa6c3d8u||origkids[5]!=p->vu+0xa6c400u)goto fail;
    for(unsigned i=0;i<6;i++){
        volatile u32*c=(void*)origkids[i];
        if(c[0]!=root[0]||c[4]!=p->root||c[5]!=2||c[7]!=i+1||c[8]!=i+1)goto fail;
        m->kids[i]=origkids[i];
    }
    for(unsigned i=0;i<10;i++)m->shadow[i]=root[i];
    volatile u32*c6=(void*)origkids[5];
    for(unsigned i=0;i<10;i++)m->child[i]=c6[i];
    /* Empty independent category, only borrows stock read-only property descriptor.
     * No child array or stock page is borrowed by the new leaf. */
    m->child[1]=0;m->child[2]=0;m->child[4]=(u32)m->shadow;
    m->child[5]=2;m->child[6]=0;m->child[7]=7;m->child[8]=7;m->child[9]=1;
    m->kids[6]=(u32)m->child;m->shadow[1]=(u32)m->kids;m->shadow[2]=7;
    int count=-1;void*child=0;
    if(!((count_fn)(p->cc+0x6828b9u))((void*)m->shadow,&count)||count!=7||
       !((sub_fn)(p->cc+0x682939u))((void*)m->shadow,7,&child)||child!=(void*)m->child)goto fail;
    m->shadow_count=(u32)count;m->child7=(u32)child;
    /* Do not publish shadow to live widget. Use only the pre-existing seventh
     * icon, through the same virtual setter and placement used by stock. */
    m->root_after=WORD(self,0x181ac);m->count_after=WORD(self,0x1c8);
    if(m->root_after!=p->root||m->count_after!=6||root[2]!=6)goto fail;
    m->spare[3]=1;
    image(icon,0x020cc117u,0);
    m->iconid=WORD(icon,0x210);m->barid=WORD(bar,0x210);
    if(m->iconid!=0x020cc117u)goto fail;
    place(self,icon,r,1);
    m->hits++;BAR();m->phase=2;return;
fail:
    m->err=1;BAR();m->phase=4;
}
