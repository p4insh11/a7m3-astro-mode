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
    u32 controls[3]={w+0x1840u,w+0x2720u,w+0x960u};
    if(!w||ICON_WORD(vp,0x104)!=p->obj+0x123861u||
       ICON_WORD(vp,0x18)!=p->obj+0x5e255du||ICON_WORD(vp,0x20)!=p->obj+0x5e24edu||
       ICON_WORD(vp,0x2c)!=p->obj+0x123ae3u){nv->icon_failure=0x10u+mode;return 0;}
    for(unsigned i=0;i<3u;i++){
        if(ICON_WORD(controls[i],0)!=vp){
            nv->icon_failure=0x20u+4u*mode+i;
            nv->icon_actual_id=ICON_WORD(controls[i],0);
            return 0;
        }
    }
    if(mode==0u){
        for(unsigned i=0;i<3u;i++){
            nv->icon_id[i]=ICON_WORD(controls[i],0x210);
            nv->icon_flag[i]=ICON_BYTE(controls[i],0x207);
            nv->icon_mode[i]=ICON_BYTE(controls[i],0x21);
            for(unsigned j=0;j<4u;j++)nv->icon_geometry[i][j]=icon_geometry(controls[i],j);
        }
        nv->icon_saved=1;
        nv->icon_failure=0;
        return 1;
    }
    /* Use the same placement-before-image sequence as the first stock build. */
    if(mode==1u)
        for(unsigned i=0;i<2u;i++)
            ((void(*)(void*,void*,const short*,int))(p->vu+0x58186bu))((void*)w,(void*)controls[i],nv->icon_rect,1);
    for(unsigned i=0;i<3u;i++){
        u32 id,flag;
        if(mode==2u){id=nv->icon_id[i];flag=nv->icon_flag[i];}
        else if(i==0u){id=E25_STOCK_STAR;flag=1;}
        else if(i==1u){id=E25_STOCK_FOREGROUND;flag=1;}
        else {id=E25_STOCK_BACKGROUND;flag=0;}
        if(ICON_WORD(controls[i],0x210)!=id||ICON_BYTE(controls[i],0x207)!=flag)
            ((void(*)(void*,u32,u32))(p->obj+0x123861u))((void*)controls[i],id,flag);
        if(mode==2u){
            u32 *saved=nv->icon_geometry[i];
            if(icon_geometry(controls[i],0)!=saved[0]||icon_geometry(controls[i],1)!=saved[1])
                ((void(*)(void*,const u32*))(p->obj+0x5e24edu))((void*)controls[i],saved);
            if(icon_geometry(controls[i],2)!=saved[2]||icon_geometry(controls[i],3)!=saved[3])
                ((void(*)(void*,u32,u32))(p->obj+0x123ae3u))((void*)controls[i],saved[2],saved[3]);
            if(ICON_BYTE(controls[i],0x21)!=nv->icon_mode[i])
                ((void(*)(void*,u32))(p->obj+0x5e255du))((void*)controls[i],nv->icon_mode[i]);
            for(unsigned j=0;j<4u;j++)if(icon_geometry(controls[i],j)!=saved[j]){nv->icon_failure=0x50u+i;return 0;}
            if(ICON_BYTE(controls[i],0x21)!=nv->icon_mode[i]){nv->icon_failure=0x54u+i;return 0;}
        }
        if(ICON_WORD(controls[i],0x210)!=id||ICON_BYTE(controls[i],0x207)!=flag){
            nv->icon_failure=(mode==1u?0x30u:0x40u)+i;
            nv->icon_actual_id=ICON_WORD(controls[i],0x210);
            nv->icon_actual_flag=ICON_BYTE(controls[i],0x207);
            return 0;
        }
    }
    if(mode==1u)nv->icon_failure=0;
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

ICON_FN __attribute__((visibility("hidden")))
u32 e25_icon_helper(const struct e25_params *p, struct e25_native *nv, u32 mode) {
    if(mode<=2u)return stock_icon(p,nv,mode);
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
