typedef unsigned u32;
struct e15_params {u32 slot,stock,vptr,root,marker,hook,icon_vptr,cc,vu;};
struct e15_sample {u32 tab,cat,page,row,cache[7],flags;};
struct e15_marker {
    u32 phase,request,hits,err,self,tid,restored,cycles,stage,ns;
    struct e15_sample samples[32];
};
