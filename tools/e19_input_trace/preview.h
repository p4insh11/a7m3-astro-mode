typedef unsigned u32;
#define E19_CAP 96
struct e19_params {u32 slot,stock,vptr,root,marker,hook,obj,cc,vu;};
struct e19_event {u32 event,owner,mode,cat,page,row,flags,first,last,count;};
struct e19_marker {u32 phase,request,total,count,overflow;struct e19_event events[E19_CAP];};
_Static_assert(sizeof(struct e19_marker)<=4096,"marker exceeds page");
