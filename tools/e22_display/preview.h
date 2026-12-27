typedef unsigned u32;
struct e22_params {u32 slot,stock,vptr,root,marker,hook,obj,cc,vu,renderstock,renderslot,renderhook;};
struct e22_marker {
 u32 phase,request,active,owner,widget,row,render,enter,leave,restore_mask,visited,err,unknown,owner_changed,up,down,ok1,ok10,ok104,values[3],ids[6];
 u32 right,change_mask,icon_saved,icon_id,icon_flag,icon_render,icon_restore,icon_error,events[128];
 u32 dirty,pending,pending_owner,seq,req_mode,req_brightness,generation,req_generation,actual,backend_error;
};
