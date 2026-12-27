/* Only native menu owner callback, first stock category/page.
 * No new native menu entries, no confirm handling, no settings writes.
 * Resource IDs are verified before any text call. */
#include "preview.h"
typedef u32 (*get_fn)(void*);
typedef void (*set_fn)(void*,u32);
typedef void (*direct_fn)(void*,const char*);
#define W(p,o) (*(volatile u32*)((unsigned char*)(p)+(o)))
#define BAR() __asm__ volatile("dmb ish":::"memory")
extern const char *e18_text(unsigned);
__attribute__((section(".text.e18blob"),noinline,visibility("hidden")))
void e18_preview(void *self,const struct e18_params*p){
    volatile struct e18_marker*m=(void*)p->marker;
    volatile u32*root=(void*)p->root;
    if(!self||W(self,0)!=p->vptr||W(self,0x181ac)!=p->root||
       W(self,0x1c8)!=6||root[0]!=p->cc+0x918ec8u||root[2]!=6||
       root[1]!=p->vu+0x8f311cu||root[5]!=1)return;
    u32 phase=m->phase;
    if(phase==1||phase==3||phase==4)return;
    if(!__atomic_compare_exchange_n(&m->phase,&phase,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
    /* No old pointer dereference. If owner/category changed, stop. */
    if(m->hits&&m->self!=(u32)self)goto fail;
    if(root[6]!=1||W(self,0x1d4)!=1||W(self,0x1d8)!=1||W(self,0x1d0)!=6){
        if(m->hits)goto fail;
        m->phase=0;return;
    }
    u32 cat=((volatile u32*)root[1])[0];
    if(cat!=p->vu+0xa69c88u||W(cat,24)!=1)goto fail;
    const u32 label_vptr=p->obj+0x121d578u;
    const u32 popup_vptr=p->vu+0x8ddd68u;
    get_fn get=(void*)(p->obj+0x10d24fu);
    set_fn set=(void*)(p->obj+0x10dcc5u);
    direct_fn direct=(void*)(p->obj+0x10d26bu);
    void* labels[6];
    for(unsigned i=0;i<6;i++){
        unsigned char *row=(unsigned char*)self+0x9298+0x10a8*i;
        labels[i]=row+0x7a8;
        if(W(row,0)!=popup_vptr||W(labels[i],0)!=label_vptr||
           W(row+0xb18,0)!=label_vptr)goto fail;
    }
    if(!m->hits){
        if(m->request){m->phase=4;return;}
        for(unsigned i=0;i<6;i++){
            u32 id=get(labels[i]);
            if(id!=W(labels[i],0x2dc)||id==0xffffffffu||id==0)goto fail;
            m->spare[i]=id;
        }
        m->self=(u32)self;
    }
    if(m->request){
        for(unsigned i=0;i<6;i++){
            set(labels[i],m->spare[i]);
            if(get(labels[i])==m->spare[i])m->spare[7]|=1u<<i;
        }
        u32 expected=p->hook;
        m->restored=__atomic_compare_exchange_n((u32*)p->slot,&expected,p->stock,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)||expected==p->stock;
        BAR();m->phase=3;return;
    }
    m->root_before=W(self,0x181ac);
    u32 row=W(self,0x1dc);if(row<6)m->spare[8]|=1u<<row;
    /* On first or subsequent native callback, text may have been reset.
       Reapply only when the underlying cached resource still matches. */
    for(unsigned i=0;i<6;i++)if(W(labels[i],0x2dc)!=m->spare[i])goto fail;
    for(unsigned i=0;i<6;i++){
        direct(labels[i],e18_text(i));
        m->spare[6]|=1u<<i;
    }
    m->root_after=W(self,0x181ac);m->count_after=W(self,0x1c8);
    m->hits++;BAR();m->phase=2;return;
fail:
    m->err=1;BAR();m->phase=4;
}
