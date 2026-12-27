/* No live node or widget writes. The stock callback is called first.
 * Private stack tree, fully independent fields, no stock child/property pointers. */
#include "preview.h"
typedef struct node node;
struct node {u32 vptr;node **children;int count;void *props;node *parent;int depth,selected,srnum,index,state;};
typedef int (*count_fn)(node*,int*);
typedef int (*select_fn)(node*,int);
typedef int (*sub_fn)(node*,int,node**);
typedef int (*selected_fn)(node*,node**);
typedef int (*resid_fn)(node*,int,u32*);
struct record {int key;u32 type,value;};
struct props {struct record *records;int count;};
#define W(p,o) (*(volatile u32*)((unsigned char*)(p)+(o)))
#define BAR() __asm__ volatile("dmb ish":::"memory")
_Static_assert(sizeof(node)==40,"node");
static __attribute__((always_inline)) inline void assign(node *n,u32 v,node *parent,int depth,int index,node **kids,int count,void *props){
 n->vptr=v;n->children=kids;n->count=count;n->props=props;n->parent=parent;n->depth=depth;
 n->selected=count?1:0;n->srnum=index;n->index=index;n->state=1;
}
static __attribute__((always_inline)) inline int check(node*n,int count,node*expected,int idx,const struct e15_params*p){
 int x=-1;node *out=0;
 if(!((count_fn)(p->cc+0x6828b9u))(n,&x)||x!=count)return 0;
 if(!((sub_fn)(p->cc+0x682939u))(n,idx,&out)||out!=expected)return 0;
 if(!((selected_fn)(p->cc+0x682951u))(n,&out)||out!=expected)return 0;
 return 1;
}
__attribute__((section(".text.e15blob"),noinline,visibility("hidden")))
void e15_preview(void *self,const struct e15_params*p){
 volatile struct e15_marker*m=(void*)p->marker;
 volatile u32*root=(void*)p->root;
 u32 v=p->cc+0x918ec8u;
 if(!self||W(self,0)!=p->vptr||W(self,0x181ac)!=p->root||W(self,0x1c8)!=6||
 root[0]!=v||root[2]!=6||root[1]!=p->vu+0x8f311cu||root[5]!=1||root[6]<1||root[6]>6)return;
 u32 phase=m->phase;
 if(phase==1||phase==3)return;
 if(!__atomic_compare_exchange_n(&m->phase,&phase,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
 if(m->request||phase==4){
  u32 exp=p->hook;
  m->restored=__atomic_compare_exchange_n((u32*)p->slot,&exp,p->stock,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)||exp==p->stock;
  BAR();m->phase=3;return;
 }
 register u32 tid __asm__("r0");
 register u32 nr __asm__("r7")=224;
 __asm__ volatile("svc #0":"=r"(tid):"r"(nr):"memory","cc");
 m->tid=tid;m->self=(u32)self;
 if(!m->cycles){
  /* The six dummy siblings, seventh category, page and five rows are all
   * private. Do not call init, destroy, manager, setter or original widgets. */
  node r,tabs[7],page,rows[5];node *tk[7],*pk[1],*rk[5];
  struct record rec[4];struct props props={rec,3};
  rec[0].key=0;rec[0].type=0;rec[0].value=0xffffffffu;
  rec[1].key=0x0e;rec[1].type=1;rec[1].value=0xffffffffu;
  rec[2].key=0x1d;rec[2].type=0;rec[2].value=0x020cc117u;
  rec[3].key=0x7fffffff;rec[3].type=0;rec[3].value=0;
  assign(&r,v,0,1,-1,tk,7,&props);
  for(int i=0;i<7;i++){tk[i]=&tabs[i];assign(tk[i],v,&r,2,i+1,0,0,&props);}
  pk[0]=&page;assign(&tabs[6],v,&r,2,7,pk,1,&props);
  assign(&page,v,&tabs[6],3,1,rk,5,&props);
  for(int i=0;i<5;i++){rk[i]=&rows[i];assign(rk[i],v,&page,4,i+1,0,0,&props);}
  tabs[0].state=2;page.state=2;rows[0].state=2;
  select_fn sel=(void*)(p->cc+0x682e59u);
  u32 res=0;
  m->stage=1;
  if(!((resid_fn)(p->cc+0x683261u))(&tabs[6],0x1d,&res)||res!=0x020cc117u)goto fail;
  for(int i=0;i<8;i++){
    m->stage=2;
    if(!sel(&r,7)||!check(&r,7,&tabs[6],7,p)||!check(&tabs[6],1,&page,1,p))goto fail;
    m->stage=3;
    for(int j=1;j<=5;j++){if(!sel(&page,j)||!check(&page,5,&rows[j-1],j,p))goto fail;}
    m->stage=4;
    if(!sel(&r,6)||!check(&r,7,&tabs[5],6,p)||!sel(&r,1)||!check(&r,7,&tabs[0],1,p))goto fail;
    m->cycles++;
  }
 }
 /* Only scalar cache reads; host installer collects bounded tree evidence. */
 u32 tab=root[6],cat=((volatile u32*)root[1])[tab-1];
 u32 a=W(self,0x1c8),b=W(self,0x1cc),c=W(self,0x1d0),d=W(self,0x1d4),e=W(self,0x1d8),f=W(self,0x1dc),g=W(self,0x1e0);
 u32 flags=*((volatile unsigned char*)self+0x1bc)|((*((volatile unsigned char*)self+0x1e4))<<8);
 if(m->ns<32){
  unsigned j=m->ns;
  volatile struct e15_sample*s=j?&m->samples[j-1]:0;
  if(!s||s->tab!=tab||s->cat!=cat||s->cache[1]!=b||s->cache[2]!=c||s->cache[3]!=d||s->cache[4]!=e||s->cache[5]!=f||s->cache[6]!=g||s->flags!=flags){
    s=&m->samples[j];s->tab=tab;s->cat=cat;s->page=0;s->row=0;
    s->cache[0]=a;s->cache[1]=b;s->cache[2]=c;s->cache[3]=d;s->cache[4]=e;s->cache[5]=f;s->cache[6]=g;s->flags=flags;
    BAR();m->ns=j+1;
  }
 }
 m->hits++;m->stage=5;BAR();m->phase=2;return;
fail:
 m->err=1;BAR();m->phase=4;
}
