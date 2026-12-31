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
typedef void (*place_fn)(void*,void*,const short*,int);
typedef u32 (*mgr_fn)(u32,u32,u32);
typedef u32 (*icon_fn)(void*,void*,u32);

static LOCAL int lock(volatile struct e25_marker*m){
    u32 z=0;
    if(!__atomic_compare_exchange_n(&m->phase,&z,1u,1,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
        return 0;
    m->callback_enter++;
    return 1;
}
static LOCAL void unlock(volatile struct e25_marker*m){
    m->callback_exit++;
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
static LOCAL int paint_icon(const struct e25_params*p,volatile struct e25_native*nv){
    if(!((icon_fn)(u32)nv->icon_ops)((void*)p,(void*)nv,1u))return 0;
    nv->icon_render++;
    return 1;
}
static LOCAL int restore_icon(void*w,const struct e25_params*p,
                              volatile struct e25_marker*m,volatile struct e25_native*nv){
    if(!nv->icon_saved)return 1;
    if(!widget_ok(w,p)||!((icon_fn)(u32)nv->icon_ops)((void*)p,(void*)nv,2u))return 0;
    nv->icon_saved=0;
    nv->icon_restore++;m->icon_restore++;m->restore_mask|=0x20u;
    return 1;
}
extern const char *e25_title(u32 index);
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
void e25_trial_label(void*self,u32 id,const struct e25_params*p){
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    u32 index=id-E25_TEXT_TITLE_BASE;
    if(index<2u){
        u32 idle=0;
        if(__atomic_compare_exchange_n(&nv->text_guard,&idle,E25_TEXT_BUSY,1,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
            ((void(*)(void*,const char*))(p->obj+0x10d26bu))(self,e25_title(index));
            nv->text_hits[index]++;
            __atomic_fetch_and(&nv->text_guard,~E25_TEXT_BUSY,__ATOMIC_RELEASE);
            return;
        }
        if(!(idle&E25_TEXT_CLOSED))nv->text_reentry++;
        id=nv->label_ids[index];
    }
    ((void(*)(void*,u32))(p->obj+0x10dcc5u))(self,id);
}

static LOCAL void close_mgr_call(const struct e25_params*p,int extension){
    volatile struct e25_marker*m=(void*)p->marker;
    u32 stage=m->close_stage;
    if(stage!=1u&&stage!=2u)return;
    if(extension)m->close_mgr_extension++;
    else m->close_mgr_stock++;
}
static LOCAL u32 fwd(const struct e25_params*p,u32 off,u32 a,u32 b,u32 c){
    close_mgr_call(p,0);
    u32 fn=W(p->vu,0x87f720u+off);
    return ((mgr_fn)fn)(a,b,c);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_event(void*self,u32 event,const struct e25_params*p){
    volatile struct e25_marker*m=(void*)p->marker;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(!lock(m))return 0;
    if(m->request>=2u||((nv->flags&(E25_NF_MULTICYCLE|E25_NF_DEFER_WIDGET))==
       (E25_NF_MULTICYCLE|E25_NF_DEFER_WIDGET)&&
       (m->close_stage!=3u||m->request||event==15u))){unlock(m);return 0;}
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
        }else if(cat==7u&&!(nv->flags&E25_NF_DEFER_WIDGET)){
            if(!(nv->flags&E25_NF_ACTIVE)){
                nv->flags|=E25_NF_ACTIVE;m->enter++;nv->enter_count++;
            }
            m->active=1;
        }
        u32 prev=W(self,0x14c);
        int entering=!(m->err&E25_ERR_OWNER_CHANGED)&&!(nv->flags&E25_NF_DEFER_WIDGET)&&
                     ((event==4u&&cat==6u)||(event==5u&&cat==1u))&&topbar(p,nv);
        int astro=(cat==7u||prev>6u||entering);
        if(guard_apply(self,nv,0,astro))nv->save_guard++;
        if(event==15u){
            u32 c15=W(self,0x134);
            int a15=(c15>6u||W(self,0x14c)>6u);
            if(guard_apply(self,nv,1,a15))nv->close_guard++;
            if(nv->flags&E25_NF_PUBLISHED){
                if(m->close_stage==0u||m->close_stage==3u)m->close_stage=5u;
            }else nv->flags&=~E25_NF_MENU_OPEN;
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
u32 e25_close_pre(void*self,const struct e25_params*p){
    volatile struct e25_marker*m=(void*)p->marker;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(!lock(m))return !!((nv->flags&E25_NF_CLOSE_STOCK)&&(nv->flags&(E25_NF_PUBLISHED|E25_NF_MGR_PATCHED)));
    u32 cancel=0;
    if(m->request<2u&&view_ok(self,p)){
        u32 cat=W(self,0x134),prev=W(self,0x14c);
        if(cat>=1u&&cat<=6u)nv->last_cat=cat;
        int astro=(cat>6u||prev>6u);
        if(guard_apply(self,nv,1,astro))nv->close_guard++;
        int current=(nv->view==0||nv->view==(u32)self);
        if(!current&&nv->widget)m->err|=E25_ERR_OWNER_CHANGED;
        u32 replaced=m->err&E25_ERR_OWNER_CHANGED;
        if(current||replaced){
            if(nv->render_count&&(nv->flags&(E25_NF_CLOSE_DIAG|E25_NF_CLOSE_STOCK)))nv->flags|=E25_NF_DEFER_WIDGET;
            if(current&&(nv->flags&E25_NF_CLOSE_STOCK)&&(nv->render_count||(nv->flags&E25_NF_TEXT_TRIAL)||!(nv->flags&E25_NF_CLOSE_DIAG))&&
               (nv->flags&(E25_NF_PUBLISHED|E25_NF_MGR_PATCHED))){
                if((nv->flags&E25_NF_TEXT_TRIAL)&&
                   (__atomic_fetch_or(&nv->text_guard,E25_TEXT_CLOSED,__ATOMIC_ACQ_REL)&E25_TEXT_BUSY)){
                    nv->flags|=E25_NF_MENU_OPEN;
                    m->err|=4u;
                    unlock(m);return 1;
                }
                nv->flags|=E25_NF_DEFER_WIDGET;
                m->close_prep=1u;
                u32 mgr=nv->mgr,cur=W(mgr,0);
                u32 fake=(u32)&nv->fake_vtbl[0];
                if((cur==fake||cur==nv->stock_vtbl)&&
                   ((nv->flags&E25_NF_PUBLISHED)?restore_root_stock(p,nv):root_stock_ok(p,nv))){
                    nv->flags&=~E25_NF_PUBLISHED;
                    m->close_prep=2u;
                    if(cur==fake)W(mgr,0)=nv->stock_vtbl;
                    BAR();
                    if(W(mgr,0)==nv->stock_vtbl){
                        nv->flags&=~E25_NF_MGR_PATCHED;
                        BAR();
                        if(nv->flags&E25_NF_MULTICYCLE){
                            m->close_cycle++;
                            if(nv->icon_saved)m->widget_unconfirmed++;
                        }
                        m->close_prep=3u;
                        if(nv->flags&E25_NF_TEXT_TRIAL){
                            if(nv->text_guard!=E25_TEXT_CLOSED||W(p->vu,E25_LABEL_GOT)!=nv->text_entry)cancel=1;
                            else{
                                W(p->vu,E25_LABEL_GOT)=nv->text_original;
                                BAR();
                                if(e25_label_value_ok(nv->text_original,W(p->vu,E25_LABEL_GOT),p->vu+0x157824u,p->obj+0x10dcc5u))nv->text_restored=1;
                                else cancel=1;
                            }
                            if(cancel)m->err|=4u;
                        }
                    }else {m->err|=4u;cancel=1;}
                }else {m->err|=4u;cancel=1;}
            }
            if(cancel||(!current&&(nv->flags&E25_NF_CLOSE_STOCK)&&
                        (nv->flags&(E25_NF_PUBLISHED|E25_NF_MGR_PATCHED)))){
                nv->flags|=E25_NF_MENU_OPEN;
                unlock(m);return 1;
            }
            if(nv->widget&&!replaced&&!(nv->flags&E25_NF_DEFER_WIDGET)){
                u32 w=nv->widget;
                if(nv->icon_saved&&!restore_icon((void*)w,p,m,nv))m->icon_error++;
                if(!nv->label_mask&&!nv->icon_saved)nv->widget=0;
            }
            if(nv->flags&E25_NF_ACTIVE){
                nv->flags&=~E25_NF_ACTIVE;m->leave++;nv->leave_count++;
            }
            nv->flags&=~E25_NF_MENU_OPEN;
            m->active=0;
            nv->view=0;
            if((m->request||replaced)&&!(nv->flags&E25_NF_DEFER_WIDGET)){
                if(nv->flags&E25_NF_PUBLISHED){
                    if(restore_root_stock(p,nv))nv->flags&=~E25_NF_PUBLISHED;
                    else m->err|=4;
                }
                nv->flags|=E25_NF_CLEANED;
            }
        }
        BAR();
    }
    if((nv->flags&E25_NF_CLOSE_STOCK)&&(nv->flags&(E25_NF_PUBLISHED|E25_NF_MGR_PATCHED)))cancel=1;
    unlock(m);
    return cancel;
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
int e25_render_pre(void*w,const struct e25_params*p){
    volatile struct e25_marker*m=(void*)p->marker;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(!lock(m))return 0;
    if(m->request>=2u||!widget_ok(w,p)){unlock(m);return 0;}
    if(nv->flags&E25_NF_DEFER_WIDGET){
        if(!(nv->flags&E25_NF_MULTICYCLE)||!(nv->flags&E25_NF_MENU_OPEN)||!nv->view||
           m->request||m->backend_busy||m->err||m->icon_error||m->close_stage!=3u||
           !m->close_cycle||m->rearm_cycle!=m->close_cycle){unlock(m);return 0;}
        nv->widget=0;
        nv->icon_saved=0;
        nv->flags&=~(E25_NF_DEFER_WIDGET|E25_NF_CLEANED|E25_NF_CLEAN_PEND);
        m->close_prep=0;
        m->close_stage=0;
    }
    if(nv->widget&&nv->widget!=(u32)w)m->err|=E25_ERR_OWNER_CHANGED;
    if(m->err&E25_ERR_OWNER_CHANGED){unlock(m);return 0;}
    nv->widget=(u32)w;
    if(m->request&&(nv->flags&E25_NF_CLOSE_STOCK)&&(nv->flags&E25_NF_MENU_OPEN)){
        unlock(m);return 0;
    }
    if(m->request){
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
        if(!nv->icon_saved&&!((icon_fn)(u32)nv->icon_ops)((void*)p,(void*)nv,0u)){
            m->err|=1;BAR();return 1;
        }
        if((nv->flags&E25_NF_TEXT_TRIAL)&&
           !((icon_fn)(u32)nv->icon_ops)((void*)p,(void*)nv,E25_HELPER_ARM_TEXT)){
            m->err|=4u;BAR();return 1;
        }
        volatile u32*r=(void*)p->root;
        m->close_stage=0;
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
        if(!paint_icon(p,nv))m->icon_error++;else m->icon_render++;
    }else{
        if(nv->flags&E25_NF_ACTIVE){
            nv->flags&=~E25_NF_ACTIVE;m->leave++;nv->leave_count++;
        }
        m->active=0;
        if(!paint_icon(p,nv))m->icon_error++;else m->icon_render++;
    }
    unlock(m);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_mgr_get(u32 self,u32 proc,u32 out,u32 pa){
    struct e25_params*p=(void*)pa;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(e25_native_ext(proc)){
        close_mgr_call(p,1);
        if(out)*(volatile u32*)out=proc==E25_EXT_BULB?nv->bulb_val:nv->lim28_val;
        return 1;
    }
    return fwd(p,0x0cu,self,proc,out);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_mgr_set(u32 self,u32 proc,u32 val,u32 pa){
    struct e25_params*p=(void*)pa;
    volatile struct e25_marker*m=(void*)p->marker;
    volatile struct e25_native*nv=(void*)(p->marker+E25_PAGE);
    if(e25_native_ext(proc)){
        close_mgr_call(p,1);
        if(!(nv->flags&E25_NF_MULTICYCLE))return 0;
        if(val>1u||!lock(m))return 0;
        int r=0;
        if(!m->request&&!m->backend_busy&&!m->close_stage&&(nv->flags&E25_NF_PUBLISHED))
            r=e25_native_set((struct e25_lifecycle*)&m->lc,proc,val);
        if(r>0){
            if(proc==E25_EXT_BULB)nv->bulb_val=val;else nv->lim28_val=val;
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
    if(e25_native_ext(proc)){close_mgr_call(p,1);return 0;}
    return fwd(p,0x34u,self,proc,arg);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_mgr_valdisable(u32 self,u32 proc,u32 val,u32 pa){
    struct e25_params*p=(void*)pa;
    if(e25_native_ext(proc)){close_mgr_call(p,1);return 0;}
    return fwd(p,0x38u,self,proc,val);
}
__attribute__((section(".text.e25blob"),noinline,visibility("hidden")))
u32 e25_mgr_exec(u32 self,u32 proc,u32 arg,u32 pa){
    struct e25_params*p=(void*)pa;
    if(e25_native_ext(proc)){close_mgr_call(p,1);return 1;}
    return fwd(p,0x54u,self,proc,arg);
}

