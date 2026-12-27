typedef unsigned u32;
struct e18_params {u32 slot,stock,vptr,root,marker,hook,obj,cc,vu;};
struct e18_marker {
    u32 phase,request,hits,err,self,tid,shadow_count,child7,iconid,barid,restored,root_before,root_after,count_after;
    u32 spare[18];
    u32 shadow[10],kids[7],child[10];
};
