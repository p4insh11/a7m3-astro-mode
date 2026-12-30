#ifndef E25_ROOT_CONTRACT_H
#define E25_ROOT_CONTRACT_H
/* Field offsets come from the native ABI. Six distinct stock categories are
 * required for this seventh-category build. The table address is discovered. */
static inline int e25_root_header(const u32 r[10],u32 vptr){
    return r[0]==vptr&&r[2]==6u&&r[4]==0u&&
           r[6]>=1u&&r[6]<=r[2];
}
static inline int e25_root_owned(const volatile u32 *r,u32 flags,u32 vptr,u32 table,u32 depth){
    return (flags&E25_NF_PUBLISHED)&&r[0]==vptr&&r[1]==table&&
           (r[2]==6u||r[2]==7u)&&r[5]==depth;
}
#endif
