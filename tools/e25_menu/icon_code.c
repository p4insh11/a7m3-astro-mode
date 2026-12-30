/* Original ASTRO icon helper for the E25 native seventh slot.
 * Runs from a separate target RX page copied verbatim from this ELF section.
 * No static data, libc calls or relocations: all native APIs are addressed
 * through the runtime libObj base in struct e25_params. M3 4.03 offsets:
 *   CreateImageParam::CreateImageParam(u16,u16,int)  libObj+0x82071a
 *   ResourceManager::createImage(param, ImageData*)  libObj+0x5df608
 *   ImageData::ImageData / ~ImageData                libObj+0x81cef6/0x81d036
 *   ImageData::sys_getImageData/getWidth/getHeight   libObj+0x81cf64/0x81d1e6/0x81d1ca
 *   ImageData::getResID                              libObj+0x81d13a
 *   GraphicsImage::sys_getInternalObject             libObj+0x611c40
 *   bitmap lock/unlock wrappers (GEN_QRCode path)    libObj+0x669c0c/0x669c3c
 * Any failure leaves the stock star path untouched and records a counter. */
#include "preview.h"
#include "root_contract.h"

#define ICON_FN __attribute__((section(".text.e25icon"),noinline))

typedef void (*param_ctor_fn)(void*,u32,u32,u32);
typedef u32 (*create_image_fn)(const void*,void*);
typedef void (*img_ctor_fn)(void*);
typedef void (*img_dtor_fn)(void*);
typedef void* (*img_image_fn)(void*);
typedef u32 (*img_dim_fn)(void*);
typedef u32 (*img_id_fn)(void*);
typedef void* (*get_internal_fn)(void*);
typedef int (*lock_fn)(void*,int,void**);
typedef int (*unlock_fn)(void*);

static ICON_FN u32 icon_state(const struct e25_params *p, struct e25_native *nv, u32 st) {
    u32 bit=1u<<st;
    u32 obj=p->obj;
    u32 *img=&nv->icon_img[st*2u];
    u32 param[8] __attribute__((aligned(8)));
    u32 i;
    if(nv->icon_custom_ready&bit)return nv->icon_custom_id[st];
    if(nv->icon_custom_failed&bit)return 0;
    img[0]=0;img[1]=0;
    for(i=0;i<8;i++)param[i]=0;
    ((img_ctor_fn)(obj+0x81cef7u))((void*)img);
    ((param_ctor_fn)(obj+0x82071bu))((void*)param,E25_ICON_TEX_WIDTH,E25_ICON_TEX_HEIGHT,7u);
    if(!((create_image_fn)(obj+0x5df609u))((const void*)param,(void*)img))goto fail;
    void*gi=((img_image_fn)(obj+0x81cf65u))((void*)img);
    if(!gi)goto fail;
    u32 w=((img_dim_fn)(obj+0x81d1e7u))((void*)img);
    u32 h=((img_dim_fn)(obj+0x81d1cbu))((void*)img);
    u32 rid=((img_id_fn)(obj+0x81d13bu))((void*)img);
    if(w!=E25_ICON_TEX_WIDTH||h!=E25_ICON_TEX_HEIGHT||rid==0u||rid==0xffffffffu)goto fail;
    void*internal=((get_internal_fn)(obj+0x611c41u))(gi);
    if(!internal)goto fail;
    void*dst=0;
    if(((lock_fn)(obj+0x669c0du))(internal,-1,&dst)!=0)goto fail;
    if(dst){
        const unsigned char*src=(const unsigned char*)(p->hook+E25_ICON_TEX_PAGE*E25_PAGE)
            +st*E25_ICON_TEX_BYTES;
        unsigned char*d=dst;
        for(i=0;i<E25_ICON_TEX_BYTES;i++)d[i]=src[i];
    }
    ((unlock_fn)(obj+0x669c3du))(internal);
    if(!dst)goto fail;
    nv->icon_custom_id[st]=rid;
    nv->icon_custom_ready|=bit;
    nv->icon_custom_seen|=bit;
    nv->icon_custom_create++;
    return rid;
fail:
    ((img_dtor_fn)(obj+0x81d037u))((void*)img);
    img[0]=0;img[1]=0;
    nv->icon_custom_failed|=bit;
    nv->icon_custom_fail++;
    return 0;
}

static ICON_FN u32 restore_owned_root(const struct e25_params *p, struct e25_native *nv){
    volatile u32*r=(void*)p->root;
    if(!e25_root_owned(r,nv->flags,p->cc+0x918ec8u,(u32)&nv->top[0],nv->stock_depth))return 0;
    if(r[6]<1u||r[6]>6u)r[6]=nv->root_publish_selection;
    r[2]=6u;
    __asm__ volatile("dmb ish" ::: "memory");
    r[1]=nv->stock_children;
    __asm__ volatile("dmb ish" ::: "memory");
    return r[0]==p->cc+0x918ec8u&&r[1]==nv->stock_children&&r[2]==6u&&
           r[5]==nv->stock_depth&&r[6]>=1u&&r[6]<=6u;
}

ICON_FN __attribute__((visibility("hidden")))
u32 e25_icon_helper(const struct e25_params *p, struct e25_native *nv, u32 mode) {
    if(mode<2u)return icon_state(p,nv,mode);
    if(mode==E25_HELPER_RESTORE_ROOT)return restore_owned_root(p,nv);
    if(mode==3u){
        const volatile u32 *table=(const volatile u32*)nv->stock_children;
        for(unsigned i=0;i<6u;i++)if(table[i]!=nv->top[i])return 0;
        for(unsigned i=0;i<6u;i++){
            const volatile u32 *node=(const volatile u32*)nv->top[i];
            if(node[0]!=p->cc+0x918ec8u||node[4]!=p->root)return 0;
        }
        return 1;
    }
    u32 obj=p->obj;
    for(u32 st=0;st<2u;st++){
        u32 bit=1u<<st;
        if(nv->icon_custom_ready&bit){
            ((img_dtor_fn)(obj+0x81d037u))((void*)&nv->icon_img[st*2u]);
            nv->icon_img[st*2u]=0;
            nv->icon_img[st*2u+1u]=0;
            nv->icon_custom_ready&=~bit;
            nv->icon_custom_release++;
        }
    }
    nv->icon_custom_failed=0;
    return 1;
}
