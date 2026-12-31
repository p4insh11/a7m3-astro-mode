/* Stock seventh-category resources and root operations on the auxiliary RX page. */
#include "preview.h"
#include "root_contract.h"
#define ICON_FN __attribute__((section(".text.e25icon"),noinline))
#define ICON_WORD(p,o) (*(volatile u32*)((p)+(o)))
#define ICON_BYTE(p,o) (*(volatile unsigned char*)((p)+(o)))

/* 4.03 Widget/Element getter disassembly identifies these exact fields.
 * Geometry words carry IEEE float bits in the firmware soft-float call ABI. */
static ICON_FN u32 icon_geometry(u32 w,unsigned i){
    return ICON_WORD(w,i<2u?0x4cu+4u*i:0x80u+4u*i);
}

static ICON_FN u32 stock_icon(const struct e25_params *p, struct e25_native *nv, u32 mode){
    u32 w=nv->widget,vp=p->obj+0x121e7f0u;
    u32 icon=w+0x1840u;
    if(!w||ICON_WORD(vp,0x104)!=p->obj+0x123861u||
       ICON_WORD(vp,0x18)!=p->obj+0x5e255du||ICON_WORD(vp,0x20)!=p->obj+0x5e24edu||
       ICON_WORD(vp,0x2c)!=p->obj+0x123ae3u){nv->icon_failure=0x10u+mode;return 0;}
    if(ICON_WORD(icon,0)!=vp){
        nv->icon_failure=0x20u+4u*mode;
        nv->icon_actual_id=ICON_WORD(icon,0);
        return 0;
    }
    if(mode==0u){
        nv->icon_id=ICON_WORD(icon,0x210);
        nv->icon_flag=ICON_BYTE(icon,0x207);
        nv->icon_mode=ICON_BYTE(icon,0x21);
        for(unsigned j=0;j<4u;j++)nv->icon_geometry[j]=icon_geometry(icon,j);
        nv->icon_saved=1;
        nv->icon_failure=0;
        return 1;
    }
    if(mode==1u)
        ((void(*)(void*,void*,const short*,int))(p->vu+0x58186bu))((void*)w,(void*)icon,nv->icon_rect,1);
    u32 id=nv->icon_id;
    if(mode==1u){
        id=(nv->flags&E25_NF_STAR_SELECTED)?e25_stock_star_resource(ICON_WORD(w,0x1d4),1u):E25_STOCK_STAR;
    }
    u32 flag=mode==1u?1u:nv->icon_flag;
    if(ICON_WORD(icon,0x210)!=id||ICON_BYTE(icon,0x207)!=flag)
        ((void(*)(void*,u32,u32))(p->obj+0x123861u))((void*)icon,id,flag);
    if(mode==2u){
        u32 *saved=nv->icon_geometry;
        if(icon_geometry(icon,0)!=saved[0]||icon_geometry(icon,1)!=saved[1])
            ((void(*)(void*,const u32*))(p->obj+0x5e24edu))((void*)icon,saved);
        if(icon_geometry(icon,2)!=saved[2]||icon_geometry(icon,3)!=saved[3])
            ((void(*)(void*,u32,u32))(p->obj+0x123ae3u))((void*)icon,saved[2],saved[3]);
        if(ICON_BYTE(icon,0x21)!=nv->icon_mode)
            ((void(*)(void*,u32))(p->obj+0x5e255du))((void*)icon,nv->icon_mode);
        for(unsigned j=0;j<4u;j++)if(icon_geometry(icon,j)!=saved[j]){nv->icon_failure=0x50u;return 0;}
        if(ICON_BYTE(icon,0x21)!=nv->icon_mode){nv->icon_failure=0x54u;return 0;}
    }
    if(ICON_WORD(icon,0x210)!=id||ICON_BYTE(icon,0x207)!=flag){
        nv->icon_failure=mode==1u?0x30u:0x40u;
        nv->icon_actual_id=ICON_WORD(icon,0x210);
        nv->icon_actual_flag=ICON_BYTE(icon,0x207);
        return 0;
    }
    if(mode==1u){
        nv->icon_failure=0;
        nv->icon_last_rendered_id=id;
        if(id==E25_STOCK_STAR_SELECTED)nv->icon_selected++;
    }
    return 1;
}

static ICON_FN u32 restore_owned_root(const struct e25_params *p, struct e25_native *nv){
    volatile u32*r=(void*)p->root;
    if(!e25_root_owned(r,nv->flags,p->cc+0x918ec8u,(u32)&nv->top[0],nv->stock_depth))return 0;
    if(r[6]<1u||r[6]>6u)r[6]=nv->root_publish_selection;
    r[2]=6u;
    __asm__ volatile("dmb ish" ::: "memory");
    r[1]=nv->stock_children;
    __asm__ volatile("dmb ish" ::: "memory");
    return r[0]==p->cc+0x918ec8u&&r[1]==nv->stock_children&&r[2]==6u&&
           r[5]==nv->stock_depth&&r[6]>=1u&&r[6]<=6u;
}

static ICON_FN u32 arm_text(const struct e25_params *p, struct e25_native *nv){
    volatile u32 *slot=(volatile u32*)(p->vu+E25_LABEL_GOT);
    if(nv->text_guard!=E25_TEXT_CLOSED)return *slot==nv->text_entry;
    if(!e25_label_value_ok(nv->text_original,*slot,p->vu+0x157824u,p->obj+0x10dcc5u))return 0;
    *slot=nv->text_entry;
    __asm__ volatile("dmb ish" ::: "memory");
    if(*slot!=nv->text_entry)return 0;
    __atomic_store_n(&nv->text_guard,0,__ATOMIC_RELEASE);
    return 1;
}

ICON_FN __attribute__((visibility("hidden")))
u32 e25_icon_helper(const struct e25_params *p, struct e25_native *nv, u32 mode) {
    if(mode<=2u)return stock_icon(p,nv,mode);
    if(mode==E25_HELPER_ARM_TEXT)return arm_text(p,nv);
    if(mode==E25_HELPER_RESTORE_ROOT)return restore_owned_root(p,nv);
    if(mode==3u){
        const volatile u32 *table=(const volatile u32*)nv->stock_children;
        for(unsigned i=0;i<6u;i++)if(table[i]!=nv->top[i])return 0;
        for(unsigned i=0;i<6u;i++){
            const volatile u32 *node=(const volatile u32*)nv->top[i];
            if(node[0]!=p->cc+0x918ec8u||node[4]!=p->root)return 0;
        }
        return 1;
    }
    return 0;
}
