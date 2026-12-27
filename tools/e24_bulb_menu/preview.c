/* Private display request model; never changes native setting IDs, root or backup.
 * Two native slots were independently exercised in E18 and E19.
 * First native page serves as temporary canvas; no genuine seventh root yet. */
#include "preview.h"
#define W(p,o) (*(volatile u32*)((unsigned char*)(p)+(o)))
#define B(p,o) (*(volatile unsigned char*)((unsigned char*)(p)+(o)))
#define BAR() __asm__ volatile("dmb ish":::"memory")
#define LOCAL __attribute__((section(".text.e24blob"),noinline))
typedef u32 (*get_fn)(void*);
typedef void (*set_fn)(void*,u32);
typedef void (*direct_fn)(void*,const char*);
typedef void* (*widget_fn)(void*,u32);
typedef void (*place_fn)(void*,void*,const short*,int);
typedef void (*image_fn)(void*,u32,int);
extern const char *e24_text(unsigned);
static LOCAL int owner_ok(void*self,const struct e24_params*p){
 return self&&W(self,0)==p->vptr&&W(self,0x28)==p->vu+0x87b778u&&W(self,0x74)==0xaadca2c7u&&W(self,0x184)==p->root;
}
static LOCAL int root_ok(const struct e24_params*p){
 volatile u32*r=(void*)p->root;
 return r[0]==p->cc+0x918ec8u&&r[1]==p->vu+0x8f311cu&&r[2]==6&&r[5]==1&&r[6]>=1&&r[6]<=6;
}
static LOCAL int labels(void*w,const struct e24_params*p,void**ls){
 if(!w||!root_ok(p)||W(p->root,24)!=1||W(w,0)!=p->vu+0x8d5498u||W(w,0x181ac)!=p->root||W(w,0x1c8)!=6||W(w,0x1d0)!=6||W(w,0x1d4)!=1||W(w,0x1d8)!=1)return 0;
 u32 cat=W(p->vu+0x8f311cu,0);
 if(cat!=p->vu+0xa69c88u||W(cat,24)!=1)return 0;
 for(unsigned i=0;i<6;i++){
  unsigned char*r=(unsigned char*)w+0x9298+0x10a8*i;
  ls[i]=r+0x7a8;
  if(W(r,0)!=p->vu+0x8ddd68u||W(ls[i],0)!=p->obj+0x121d578u||W(r+0xb18,0)!=p->obj+0x121d578u)return 0;
 }
 return 1;
}
/* E14 established the preallocated seventh icon; repeat only on active canvas.
 * No changes to the native highlighted bar, root, or neighbor icons. */
static LOCAL int icon_set(void*w,const struct e24_params*p,volatile struct e24_marker*m,int on){
 unsigned char*icon=(unsigned char*)w+0x1840;
 u32 vp=p->obj+0x121e7f0u;
 if(W(icon,0)!=vp||W(vp,0x104)!=p->obj+0x123861u)return 0;
 place_fn place=(void*)(p->vu+0x58186bu);
 image_fn image=(void*)W(vp,0x104);
 short r[4];
 if(on){
  if(!m->icon_saved){m->icon_id=W(icon,0x210);m->icon_flag=B(icon,0x207);m->icon_saved=1;}
  r[0]=533;r[1]=0;r[2]=91;r[3]=66;
  if(W(icon,0x210)!=0x020cc12fu)image(icon,0x020cc12fu,0);
  if(W(icon,0x210)!=0x020cc12fu)return 0;
  place(w,icon,r,1);m->icon_render++;return 1;
 }
 if(!m->icon_saved)return 1;
 r[0]=r[1]=r[2]=r[3]=0;
 place(w,icon,r,0);image(icon,m->icon_id,m->icon_flag);
 if(W(icon,0x210)!=m->icon_id)return 0;
 m->icon_restore++;m->icon_saved=0;return 1;
}
static LOCAL int paint(void*w,const struct e24_params*p,volatile struct e24_marker*m){
 void*ls[6];if(!labels(w,p,ls))return 0;
 get_fn get=(void*)(p->obj+0x10d24fu);
 direct_fn direct=(void*)(p->obj+0x10d26bu);
 if(!m->widget){
  for(unsigned i=0;i<6;i++){u32 id=get(ls[i]);if(!id||id==~0u||id!=W(ls[i],0x2dc))return 0;m->ids[i]=id;}
  m->widget=(u32)w;
 } else if(m->widget!=(u32)w)return 0;
 for(unsigned i=0;i<6;i++)if(W(ls[i],0x2dc)!=m->ids[i])return 0;
 for(unsigned i=0;i<6;i++){
  unsigned n=i==0?0:i==1?3:i==2?5+m->values[2]:i==3?(m->bulb_confirm?15:7):i==5?(m->backend_error?14:9):i+4;
  if(n>=16)return 0;
  const char*s=e24_text(n);
  char text[32];for(unsigned j=0;j<32;j++)text[j]=s[j];
  if(i<5&&i==m->row)text[0]='>';
  direct(ls[i],text);
 }
 m->visited|=1u<<m->row;m->render++;
 if(!icon_set(w,p,m,1))m->icon_error++;
 return 1;
}
static LOCAL int clear(void*w,const struct e24_params*p,volatile struct e24_marker*m){
 if(m->widget){
  void*ls[6];if(m->widget!=(u32)w||!labels(w,p,ls))return 0;
  get_fn get=(void*)(p->obj+0x10d24fu);
  set_fn set=(void*)(p->obj+0x10dcc5u);
  for(unsigned i=0;i<6;i++)if(W(ls[i],0x2dc)!=m->ids[i])return 0;
  u32 mask=0;
  for(unsigned i=0;i<6;i++){set(ls[i],m->ids[i]);if(get(ls[i])==m->ids[i])mask|=1u<<i;}
  m->restore_mask=mask;if(mask!=63)return 0;
  if(m->icon_saved&&!icon_set(w,p,m,0)){m->icon_error++;return 0;}
 }
 m->active=0;m->widget=0;m->owner=0;m->leave++;return 1;
}
static LOCAL void* widget(void*self,const struct e24_params*p){
 return ((widget_fn)(p->vu+0x158768u))(self,0xa056f604u);
}
__attribute__((section(".text.e24blob"),noinline,visibility("hidden")))
void e24_render(void*w,const struct e24_params*p){
 volatile struct e24_marker*m=(void*)p->marker;
 if(!m->active)return;
 u32 z=0;if(!__atomic_compare_exchange_n(&m->phase,&z,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
 if(m->active){
  if(m->request){if(!m->widget||m->widget==(u32)w){if(!clear(w,p,m))m->err|=4;}}
  else if(root_ok(p)&&W(p->root,24)==1){if(!paint(w,p,m)&&m->widget)m->err|=2;}
 }
 BAR();m->phase=0;
}
__attribute__((section(".text.e24blob"),noinline,visibility("hidden")))
u32 e24_event(void*self,u32 event,const struct e24_params*p){
 volatile struct e24_marker*m=(void*)p->marker;
 if(!owner_ok(self,p)||!root_ok(p))return 0;
 u32 z=0;if(!__atomic_compare_exchange_n(&m->phase,&z,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
  return m->active&&(event==1||event==2||event==3||event==4||event==5||event==10||event==104);
 u32 consume=0;
 if(event<128&&(m->active||m->pending))m->events[event]++;
 if(m->active&&(m->owner!=(u32)self||event==0)){
   /* New owner: old canvas died. No old pointer access. */
   m->owner_changed++;if(m->values[2]!=m->bulb_actual)m->canceled_bulb++;m->bulb_confirm=0;m->dirty=0;m->pending=0;m->active=0;m->widget=0;m->owner=0;m->icon_saved=0;
 }
 if(!m->active){
  if(event==0){m->generation++;m->pending=0;}
  if(event==15&&m->pending&&m->pending_owner==(u32)self){
   m->pending=0;
   if(!m->request&&!m->err&&!m->backend_error){
    m->req_mode=0;m->req_brightness=0;m->req_bulb=m->pending_bulb;m->req_generation=m->generation;BAR();m->seq++;
   }
  }
  if(!m->request&&!m->err&&event==4&&W(self,0x130)==1&&W(self,0x134)==6&&W(self,0x138)==1&&W(self,0x13c)==0&&W(p->root,24)==6&&!B(self,0x194)){
   m->pending=0;m->dirty=0;m->bulb_confirm=0;m->values[2]=m->bulb_actual;m->owner=(u32)self;m->widget=0;m->row=0;m->icon_saved=0;m->active=1;m->enter++;
   /* Pass original wrap to first stock page; native renderer then paints. */
  }
  goto out;
 }
 if(m->request||event==5||event==15){
  u32 commit=event==5&&!m->request&&m->bulb_confirm;
  m->last_exit_event=event;
  if(event!=5){m->direct_exit++;if(m->values[2]!=m->bulb_actual)m->canceled_bulb++;}
  m->pending_bulb=m->bulb_confirm?m->values[2]:m->bulb_actual;
  if(!clear(widget(self,p),p,m)){m->err|=8;consume=event!=15;}
  else {if(commit){m->pending=1;m->pending_owner=(u32)self;}m->bulb_confirm=0;m->dirty=0;consume=event==4||event==1||event==10||event==104||event==2||event==3;}
  goto out;
 }
 if(event==2||event==3||event==4||event==1||event==10||event==104){
  consume=1;
  if(event==2){m->down++;m->row=m->row==4?0:m->row+1;}
  else if(event==3){m->up++;m->row=m->row==0?4:m->row-1;}
  else {
   if(event==4)m->right++;else if(event==1)m->ok1++;else if(event==10)m->ok10++;else m->ok104++;
   if(m->row==2&&!m->backend_error){m->values[2]^=1;m->bulb_confirm=0;m->change_mask|=4;}
   else if(m->row==3&&!m->backend_error){m->bulb_confirm=m->values[2]!=m->bulb_actual;}
  }
  if(!paint(widget(self,p),p,m))m->err|=16;
  goto out;
 }
 /* Known non-key notifications observed in E19; allow stock refresh, and
    renderer reapplies only on validated first page. */
 if(event==26||event==28||event==32||event==35||event==36||event==111||event==112)goto out;
 m->unknown=event;m->last_exit_event=event;m->direct_exit++;if(m->values[2]!=m->bulb_actual)m->canceled_bulb++;m->bulb_confirm=0;
 if(!clear(widget(self,p),p,m)){m->err|=32;consume=1;}
out:
 BAR();m->phase=0;return consume;
}
