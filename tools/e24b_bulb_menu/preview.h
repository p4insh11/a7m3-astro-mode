typedef unsigned u32;
struct e24b_params {u32 slot,stock,vptr,root,marker,hook,obj,cc,vu,renderstock,renderslot,renderhook;};
struct e24b_marker {
 u32 phase,request,active,owner,widget,row,render,enter,leave,restore_mask,visited,err,unknown,owner_changed,up,down,ok1,ok10,ok104,values[3],ids[6];
 u32 right,change_mask,icon_saved,icon_id,icon_flag,icon_render,icon_restore,icon_error,events[128];
 u32 dirty,pending,pending_owner,seq,req_mode,req_brightness,generation,req_generation,actual,backend_error;
 u32 bulb_actual,bulb_confirm,pending_bulb,req_bulb,direct_exit,canceled_bulb,last_exit_event,arm_count,pending_lost,last_pending_event;
};
