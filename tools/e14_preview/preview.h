typedef unsigned u32;
struct e14_params {u32 slot,stock,vptr,root,marker,hook,icon_vptr,cc,vu;};
struct e14_marker {
    u32 phase,request,hits,err,self,tid,shadow_count,child7,iconid,barid,restored,root_before,root_after,count_after;
    u32 spare[18];
    u32 shadow[10],kids[7],child[10];
};
