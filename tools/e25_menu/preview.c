/* ILCE-7M3 4.03 only. Native seventh category (ASTRO) blob hooks.
 * Installer builds the 7-node branch and fake manager vtable in the data page.
 * The blob only swaps the active root inside the widget update callback,
 * dispatches two RAM extension IDs, restores labels/icon, and guards the
 * three stock save fields. No Flash or persistent storage access. */
#include "preview.h"
#define E25_LC_ATTR static inline __attribute__((always_inline))
#include "e25_lifecycle.inc"
#undef E25_LC_ATTR

#define W(p,o) (*(volatile u32*)((u32)(p)+(o)))
#define B(p,o) (*(volatile unsigned char*)((u32)(p)+(o)))
#define BAR() __asm__ volatile("dmb ish":::"memory")
#define LOCAL __attribute__((section(".text.e25blob"),noinline))
typedef void (*direct_fn)(void*,const char*);
typedef void (*set_fn)(void*,u32);
typedef void (*place_fn)(void*,void*,const short*,int);
typedef u32 (*mgr_fn)(u32,u32,u32);
typedef u32 (*icon_fn)(void*,void*,u32);
extern const char *e25_text(unsigned);

static LOCAL int lock(volatile struct e25_marker*m){
    for(int i=0;i<200000;i++){
        u32 z=0;
        if(__atomic_compare_exchange_n(&m->phase,&z,1u,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return 1;
        __asm__ volatile("nop":::"memory");
    }
    return 0;
}
static LOCAL void unlock(volatile struct e25_marker*m){
    BAR();m->phase=0;
}
static LOCAL int view_ok(void*s,const struct e25_params*p){
    return s && W(s,0)==p->vu+0x87b600u && W(s,0x28)==p->vu+0x87b778u &&
           W(s,0x74)==0xaadca2c7u && W(s,0x184)==p->root;
}
static LOCAL int widget_ok(void*w,const struct e25_params*p){
    return w && W(w,0)==p->vu+0x8d5498u && W(w,0x181ac)==p->root;
}
static LOCAL int root_stock_ok(const struct e25_params*p,volatile struct e25_native*nv){
    volatile u32*r=(void*)p->root;
    return r[0]==p->cc+0x918ec8u && r[1]==nv->stock_children &&
           r[2]==6u && r[5]==nv->stock_depth && r[6]>=1u && r[6]<=6u;
}
static LOCAL int root_pub_ok(const struct e25_params*p,volatile struct e25_native*nv){
    volatile u32*r=(void*)p->root;
    return r[0]==p->cc+0x918ec8u && r[1]==(u32)&nv->top[0] &&
           r[2]==7u && r[5]==nv->stock_depth && r[6]>=1u && r[6]<=7u;
}
static LOCAL int restore_root_stock(const struct e25_params*p,volatile struct e25_native*nv){
    return ((icon_fn)(u32)nv->icon_ops)((void*)p,(void*)nv,E25_HELPER_RESTORE_ROOT);
}
static LOCAL int topbar(const struct e25_params*p,volatile struct e25_native*nv){
    u32 w=nv->widget;
    return w && widget_ok((void*)w,p) && B(w,0x1bc)!=0;
}
static LOCAL u32 guard_apply(void*self,volatile struct e25_native*nv,int clamp,int astro){
    u32 cat=W(self,0x134),prev=W(self,0x14c),cond=(u32)B(self,0x155);
    u32 oc,op,od;
    u32 ch=e25_native_guard(clamp,cat,prev,cond,astro,nv->last_cat,&oc,&op,&od);
    if(ch&1u)W(self,0x134)=oc;
    if(ch&2u)W(self,0x14c)=op;
    if(ch&4u)B(self,0x155)=(unsigned char)od;
    if(ch)BAR();
    return ch;
}
static LOCAL int icon_ok(void*w,const struct e25_params*p,unsigned char**out){
    unsigned char*icon=(unsigned char*)w+0x1840;
    u32 vp=p->obj+0x121e7f0u;
    if(W(icon,0)!=vp || W(vp,0x104)!=p->obj+0x123861u)return 0;
    *out=icon;
    return 1;
}
static LOCAL int paint_icon(void*w,const struct e25_params*p,
                            volatile struct e25_native*nv,int selected){
    unsigned char*icon;
    if(!icon_ok(w,p,&icon))return 0;
    if(!nv->icon_saved){
        nv->icon_id=W(icon,0x210);
        nv->icon_flag=B(icon,0x207);
        nv->icon_saved=1;
    }
    place_fn place=(void*)(p->vu+0x58186bu);
    u32 vp=p->obj+0x121e7f0u;
    typedef void (*image_fn)(void*,u32,int);
    image_fn image=(image_fn)(u32)W(vp,0x104);
    short r[4];
    for(unsigned i=0;i<4;i++)r[i]=nv->icon_rect[i];
    place(w,icon,r,1);
    u32 want=selected?0x020cc12fu:0x020cc117u;
    if(nv->icon_ops){
        u32 id=((icon_fn)(u32)nv->icon_ops)((void*)p,(void*)nv,(u32)selected);
        if(id&&id!=~0u)want=id;
    }
    if(W(icon,0x210)!=want||B(icon,0x207))image(icon,want,0);
    if(W(icon,0x210)!=want||B(icon,0x207))return 0;
    nv->icon_render++;
    return 1;
}
static LOCAL int restore_icon(void*w,const struct e25_params*p,
                              volatile struct e25_marker*m,volatile struct e25_native*nv){
    if(!nv->icon_saved)return 1;
    unsigned char*icon;
    if(!widget_ok(w,p))return 0;
    if(!icon_ok(w,p,&icon)){m->icon_error++;return 0;}
    place_fn place=(void*)(p->vu+0x58186bu);
    u32 vp=p->obj+0x121e7f0u;
    typedef void (*image_fn)(void*,u32,int);
    image_fn image=(image_fn)(u32)W(vp,0x104);
    short r[4];
    r[0]=r[1]=r[2]=r[3]=0;
    place(w,icon,r,0);
    image(icon,nv->icon_id,(int)nv->icon_flag);
    if(W(icon,0x210)!=nv->icon_id||B(icon,0x207)!=nv->icon_flag)return 0;
    if(nv->icon_ops)((icon_fn)(u32)nv->icon_ops)((void*)p,(void*)nv,2u);
    nv->icon_saved=0;
    nv->icon_restore++;m->icon_restore++;m->restore_mask|=0x20u;
    return 1;
}
static LOCAL int label_ok(void*w,int i,const struct e25_params*p,
                          unsigned char**t,unsigned char**v){
    unsigned char*r=(unsigned char*)w+0x9298+0x10a8*(u32)i;
    if(W(r,0)!=p->vu+0x8ddd68u)return 0;
    *t=r+0x7a8;*v=r+0xb18;
    return W(*t,0)==p->obj+0x121d578u && W(*v,0)==p->obj+0x121d578u;
}
static LOCAL int paint_text(void*w,const struct e25_params*p,
                            volatile struct e25_native*nv){
    direct_fn direct=(void*)(p->obj+0x10d26bu);
    for(int i=0;i<2;i++){
        unsigned char*t,*v;
        if(!label_ok(w,i,p,&t,&v))return 0;
        unsigned k=(unsigned)i*2u;
        if(!(nv->label_mask&(1u<<k))){
            nv->label_ids[k]=W(t,0x2dc);
            nv->label_mask|=1u<<k;
        }
        if(!(nv->label_mask&(1u<<(k+1u)))){
            nv->label_ids[k+1u]=W(v,0x2dc);
            nv->label_mask|=1u<<(k+1u);
        }
        u32 val=i==0?(nv->astro_val?1u:0u):(nv->bulb_val?1u:0u);
        direct(t,e25_text((unsigned)i));
        direct(v,e25_text(2u+val));
    }
    nv->label_render++;
    return 1;
}
static LOCAL void restore_text(void*w,const struct e25_params*p,
                               volatile struct e25_marker*m,volatile struct e25_native*nv){
    if(!nv->label_mask)return;
    if(!widget_ok(w,p)){
        m->err|=8;
        return;
    }
    set_fn set=(void*)(p->obj+0x10dcc5u);
    int on_astro=(W(w,0x1d4)==7u);
    for(unsigned i=0;i<2;i++){
        unsigned char*t,*v;
        if(!label_ok(w,(int)i,p,&t,&v)){m->err|=8;return;}
        unsigned char*lab[2];
        lab[0]=t;lab[1]=v;
        for(unsigned j=0;j<2;j++){
            unsigned bit=i*2u+j;
            if(!(nv->label_mask&(1u<<bit)))continue;
            u32 saved=nv->label_ids[bit];
            if(W(lab[j],0x2dc)==saved||on_astro){
                set(lab[j],saved);
                if(W(lab[j],0x2dc)==saved){
                    nv->label_mask&=~(1u<<bit);
                    m->restore_mask|=1u<<bit;
                    nv->label_restore++;
                }
            }else{
                /* Stock renderer already replaced this text resource. */
                nv->label_mask&=~(1u<<bit);
                m->restore_mask|=1u<<bit;
                nv->label_restore++;
            }
        }
    }
}
static LOCAL u32 fwd(const struct e25_params*p,u32 off,u32 a,u32 b,u32 c){
    u32 fn=W(p->vu,0x87f720u+off);
    return ((mgr_fn)fn)(a,b,c);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_event(void*self,u32 event,const struct e25_params*p){
    volatile struct e25_marker*m=(void*)p->marker;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(!lock(m))return 0;
    if(m->request>=2u){unlock(m);return 0;}
    if(view_ok(self,p)){
        if(nv->view&&nv->view!=(u32)self&&nv->widget)m->err|=E25_ERR_OWNER_CHANGED;
        nv->view=(u32)self;
        nv->flags|=E25_NF_MENU_OPEN;
        u32 cat=W(self,0x134);
        if(cat>=1u&&cat<=6u){
            nv->last_cat=cat;
            if(nv->flags&E25_NF_ACTIVE){
                nv->flags&=~E25_NF_ACTIVE;m->leave++;nv->leave_count++;m->active=0;
            }
        }else if(cat==7u){
            if(!(nv->flags&E25_NF_ACTIVE)){
                nv->flags|=E25_NF_ACTIVE;m->enter++;nv->enter_count++;
            }
            m->active=1;
        }
        u32 prev=W(self,0x14c);
        int entering=!(m->err&E25_ERR_OWNER_CHANGED)&&
                     ((event==4u&&cat==6u)||(event==5u&&cat==1u))&&topbar(p,nv);
        int astro=(cat==7u||prev>6u||entering);
        if(guard_apply(self,nv,0,astro))nv->save_guard++;
        if(event==15u){
            u32 c15=W(self,0x134);
            int a15=(c15>6u||W(self,0x14c)>6u);
            if(guard_apply(self,nv,1,a15))nv->close_guard++;
            nv->flags&=~E25_NF_MENU_OPEN;
            if(nv->flags&E25_NF_ACTIVE){
                nv->flags&=~E25_NF_ACTIVE;m->leave++;nv->leave_count++;
            }
            m->active=0;
        }
    }
    unlock(m);
    return 0;
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
void e25_close_pre(void*self,const struct e25_params*p){
    volatile struct e25_marker*m=(void*)p->marker;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(!lock(m))return;
    if(m->request<2u&&view_ok(self,p)){
        u32 cat=W(self,0x134),prev=W(self,0x14c);
        if(cat>=1u&&cat<=6u)nv->last_cat=cat;
        int astro=(cat>6u||prev>6u);
        if(guard_apply(self,nv,1,astro))nv->close_guard++;
        int current=(nv->view==0||nv->view==(u32)self);
        if(!current&&nv->widget)m->err|=E25_ERR_OWNER_CHANGED;
        u32 replaced=m->err&E25_ERR_OWNER_CHANGED;
        if(current||replaced){
            if(nv->widget&&!replaced){
                u32 w=nv->widget;
                if(nv->label_mask)restore_text((void*)w,p,m,nv);
                if(nv->icon_saved&&!restore_icon((void*)w,p,m,nv))m->icon_error++;
                if(!nv->label_mask&&!nv->icon_saved)nv->widget=0;
            }
            if(nv->flags&E25_NF_ACTIVE){
                nv->flags&=~E25_NF_ACTIVE;m->leave++;nv->leave_count++;
            }
            nv->flags&=~E25_NF_MENU_OPEN;
            m->active=0;
            nv->view=0;
            if(m->request||replaced){
                if(nv->flags&E25_NF_PUBLISHED){
                    if(restore_root_stock(p,nv))nv->flags&=~E25_NF_PUBLISHED;
                    else m->err|=4;
                }
                nv->flags|=E25_NF_CLEANED;
            }
        }
        BAR();
    }
    unlock(m);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
int e25_render_pre(void*w,const struct e25_params*p){
    volatile struct e25_marker*m=(void*)p->marker;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(!lock(m))return 0;
    if(m->request>=2u||!widget_ok(w,p)){unlock(m);return 0;}
    if(nv->widget&&nv->widget!=(u32)w)m->err|=E25_ERR_OWNER_CHANGED;
    if(m->err&E25_ERR_OWNER_CHANGED){unlock(m);return 0;}
    nv->widget=(u32)w;
    if(m->request){
        if(nv->label_mask)restore_text(w,p,m,nv);
        if(nv->icon_saved&&!restore_icon(w,p,m,nv))m->icon_error++;
        if(nv->flags&E25_NF_PUBLISHED){
            u32 v=nv->view;
            if(v&&view_ok((void*)v,p)){
                if(guard_apply((void*)v,nv,1,1))nv->close_guard++;
            }
            if(restore_root_stock(p,nv))nv->flags&=~E25_NF_PUBLISHED;
            else m->err|=4;
            if(nv->flags&E25_NF_ACTIVE){m->leave++;nv->leave_count++;}
            nv->flags&=~E25_NF_ACTIVE;
            nv->flags|=E25_NF_CLEAN_PEND;
            m->active=0;
        }else{
            nv->flags|=E25_NF_CLEANED;
            m->active=0;
        }
        BAR();
        return 1;
    }
    nv->flags|=E25_NF_MENU_OPEN;
    if(!(nv->flags&E25_NF_PUBLISHED)){
        if(!root_stock_ok(p,nv)||!((icon_fn)(u32)nv->icon_ops)((void*)p,(void*)nv,3u)){
            m->err|=E25_ERR_CHILD_CHANGED;BAR();return 1;
        }
        u32 mgr=p->vu+0xa61c18u;
        u32 cur=W(mgr,0);
        if(!cur){BAR();return 1;}
        u32 fake=(u32)&nv->fake_vtbl[0];
        if(!(nv->flags&E25_NF_MGR_PATCHED)){
            if(cur==nv->stock_vtbl){
                W(mgr,0)=fake;
                if(W(mgr,0)!=fake){m->err|=1;BAR();return 1;}
                nv->manager_patch++;
            }else if(cur!=fake){m->err|=1;BAR();return 1;}
            nv->flags|=E25_NF_MGR_PATCHED;
            BAR();
        }else if(cur!=fake){m->err|=1;BAR();return 1;}
        if(!nv->icon_saved){
            unsigned char*icon;
            if(!icon_ok(w,p,&icon)){m->err|=1;BAR();return 1;}
            nv->icon_id=W(icon,0x210);nv->icon_flag=B(icon,0x207);nv->icon_saved=1;
        }
        volatile u32*r=(void*)p->root;
        nv->root_publish_selection=r[6];
        nv->flags|=E25_NF_PUBLISHED;
        r[1]=(u32)&nv->top[0];
        BAR();
        r[2]=7u;
        BAR();
        if(r[1]!=(u32)&nv->top[0]||r[2]!=7u){
            if(restore_root_stock(p,nv))nv->flags&=~E25_NF_PUBLISHED;
            m->err|=1;BAR();return 1;
        }
        nv->flags|=E25_NF_PUBLISHED|E25_NF_PUBLISH_PEND;
    }
    BAR();
    return 1;
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
void e25_render(void*w,const struct e25_params*p){
    volatile struct e25_marker*m=(void*)p->marker;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(!widget_ok(w,p)){m->err|=1;unlock(m);return;}
    if(m->request){
        /* A request that arrived during stock rendering needs another pre pass. */
        if(nv->flags&E25_NF_PUBLISHED){unlock(m);return;}
        if(nv->flags&E25_NF_CLEAN_PEND){
            int ok=root_stock_ok(p,nv)&&
                   W(w,0x1c8)==6u&&W(w,0x1d4)>=1u&&W(w,0x1d4)<=6u;
            if(!ok)m->err|=4;
            nv->flags&=~E25_NF_CLEAN_PEND;
            nv->flags|=E25_NF_CLEANED;
        }else nv->flags|=E25_NF_CLEANED;
        m->active=0;
        unlock(m);return;
    }
    if(!(nv->flags&E25_NF_PUBLISHED)){unlock(m);return;}
    {
        volatile u32*r=(void*)p->root;
        int ok=root_pub_ok(p,nv)&&
               W(w,0x1c8)==7u&&W(w,0x1d4)>=1u&&W(w,0x1d4)<=7u&&
               W(w,0x1d4)==r[6];
        if(ok){
            if(nv->flags&E25_NF_PUBLISH_PEND)nv->publish_count++;
            nv->flags&=~E25_NF_PUBLISH_PEND;
        }else{
            if(restore_root_stock(p,nv))nv->flags&=~E25_NF_PUBLISHED;
            nv->flags&=~E25_NF_PUBLISH_PEND;
            nv->verify_fail++;m->err|=1;
            BAR();unlock(m);return;
        }
    }
    u32 cat=W(w,0x1d4);
    if(cat==7u){
        if(W(w,0x1cc)!=1u||W(w,0x1d0)!=2u)m->err|=2;
        if(!(nv->flags&E25_NF_ACTIVE)){
            nv->flags|=E25_NF_ACTIVE;m->enter++;nv->enter_count++;
        }
        m->active=1;m->render++;nv->render_count++;
        if(!paint_text(w,p,nv))m->err|=8;
        if(!paint_icon(w,p,nv,1))m->icon_error++;else m->icon_render++;
    }else{
        if(nv->flags&E25_NF_ACTIVE){
            nv->flags&=~E25_NF_ACTIVE;m->leave++;nv->leave_count++;
        }
        m->active=0;
        restore_text(w,p,m,nv);
        if(!paint_icon(w,p,nv,0))m->icon_error++;else m->icon_render++;
    }
    unlock(m);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_mgr_get(u32 self,u32 proc,u32 out,u32 pa){
    struct e25_params*p=(void*)pa;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(proc==E25_EXT_ASTRO||proc==E25_EXT_BULB){
        if(out)*(volatile u32*)out=(proc==E25_EXT_ASTRO)?(nv->astro_val?1u:0u):(nv->bulb_val?1u:0u);
        return 1;
    }
    return fwd(p,0x0cu,self,proc,out);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_mgr_set(u32 self,u32 proc,u32 val,u32 pa){
    struct e25_params*p=(void*)pa;
    volatile struct e25_marker*m=(void*)p->marker;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(proc==E25_EXT_ASTRO||proc==E25_EXT_BULB){
        if(val>1u||!lock(m))return 0;
        int r=0;
        if(!m->request&&!m->backend_busy)
            r=e25_native_set((struct e25_lifecycle*)&m->lc,proc,val);
        if(r>0){
            if(proc==E25_EXT_ASTRO)nv->astro_val=val;else nv->bulb_val=val;
            if(r==2)m->seq++;
        }
        unlock(m);
        return r>0?1u:0u;
    }
    return fwd(p,0x44u,self,proc,val);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_mgr_disable(u32 self,u32 proc,u32 arg,u32 pa){
    struct e25_params*p=(void*)pa;
    if(proc==E25_EXT_ASTRO||proc==E25_EXT_BULB)return 0;
    return fwd(p,0x34u,self,proc,arg);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_mgr_valdisable(u32 self,u32 proc,u32 val,u32 pa){
    struct e25_params*p=(void*)pa;
    if(proc==E25_EXT_ASTRO||proc==E25_EXT_BULB)return 0;
    return fwd(p,0x38u,self,proc,val);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_mgr_exec(u32 self,u32 proc,u32 arg,u32 pa){
    struct e25_params*p=(void*)pa;
    if(proc==E25_EXT_ASTRO||proc==E25_EXT_BULB)return 1;
    return fwd(p,0x54u,self,proc,arg);
}
