typedef unsigned u32;
struct e20_params {u32 slot,stock,vptr,root,marker,hook,obj,cc,vu,renderstock,renderslot,renderhook;};
struct e20_marker {
 u32 phase,request,active,owner,widget,row,render,enter,leave,restore_mask,visited,err,unknown,owner_changed,up,down,ok1,ok10,ok104,values[3],ids[6];
};
