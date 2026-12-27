/* Observer only: original event always receives unchanged arguments.
 * No native owner pointer retained for dereference, no UI or settings writes. */
#include "preview.h"
#define W(p,o) (*(volatile u32*)((unsigned char*)(p)+(o)))
#define B(p,o) (*(volatile unsigned char*)((unsigned char*)(p)+(o)))
#define BAR() __asm__ volatile("dmb ish":::"memory")
__attribute__((section(".text.e19blob"),noinline,visibility("hidden")))
void e19_preview(void *self,u32 event,const struct e19_params*p){
    volatile struct e19_marker*m=(void*)p->marker;
    if(m->request||!self||W(self,0)!=p->vptr||
       W(self,0x28)!=p->vu+0x87b778u||W(self,0x74)!=0xaadca2c7u||
       W(self,0x184)!=p->root)return;
    u32 expected=0;
    if(!__atomic_compare_exchange_n(&m->phase,&expected,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
    if(m->request)goto out;
    u32 mode=W(self,0x130),cat=W(self,0x134),page=W(self,0x138),row=W(self,0x13c);
    u32 flags=(u32)B(self,0x194)|((W(self,0x188)!=0)<<8);
    u32 seq=++m->total;
    /* Unique state/event records; repeated ambient inputs cannot fill all slots. */
    for(unsigned i=0;i<m->count&&i<E19_CAP;i++){
        volatile struct e19_event*e=&m->events[i];
        if(e->event==event&&e->owner==(u32)self&&e->mode==mode&&e->cat==cat&&e->page==page&&e->row==row&&e->flags==flags){
            e->last=seq;e->count++;goto out;
        }
    }
    if(m->count>=E19_CAP){m->overflow++;goto out;}
    volatile struct e19_event*e=&m->events[m->count];
    e->event=event;e->owner=(u32)self;e->mode=mode;e->cat=cat;e->page=page;e->row=row;e->flags=flags;
    e->first=seq;e->last=seq;e->count=1;
    BAR();m->count++;
out:
    BAR();m->phase=0;
}
