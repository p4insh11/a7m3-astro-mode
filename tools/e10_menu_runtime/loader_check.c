/* Standalone glibc process only. No access to im.elf, /dev, or camera memory. */
#include "../e9_menu_core/menu_core.h"
extern void *dlopen(const char *,int);
extern void *dlsym(void *,const char *);
extern int dlclose(void *);
extern char *dlerror(void);
extern int puts(const char *);
extern int fflush(void *);
extern void *malloc(__SIZE_TYPE__);
extern void free(void *);
#ifndef MODEL_PATH
#define MODEL_PATH "/tmp_network/e10b_model.so"
#endif
typedef int (*tree_test_fn)(void);
typedef void (*defaults_fn)(struct astro_settings *);
typedef int (*select_fn)(struct astro_settings *,unsigned,unsigned);
typedef unsigned (*value_fn)(const struct astro_settings *,unsigned);
static int report(const char *s,int rc) {puts(s);fflush(0);return rc;}
int main(int argc,char **argv) {
    void *h;
    struct astro_settings *s;
    unsigned i;
    defaults_fn defaults;
    select_fn select;
    value_fn value;
    tree_test_fn tree;
    (void)argv;
    if(argc!=1) return report("E10B_STOP_ARGS",1);
    report("E10B_PROCESS_OK",0);
    for(i=0;i<3;i++) {
        h=dlopen(MODEL_PATH,2); /* RTLD_NOW | RTLD_LOCAL */
        if(!h) {const char *e=dlerror();if(e) puts(e);return report("E10B_STOP_DLOPEN",2);}
        report("E10B_DLOPEN_OK",0);
        defaults=(defaults_fn)dlsym(h,"astro_defaults");
        select=(select_fn)dlsym(h,"astro_select");
        value=(value_fn)dlsym(h,"astro_value");
        tree=(tree_test_fn)dlsym(h,"tree_selftest");
        if(!defaults||!select||!value||!tree) {dlclose(h);return report("E10B_STOP_SYMBOL",3);}
        report("E10B_SYMBOLS_OK",0);
        s=malloc(sizeof(*s));
        if(!s) {dlclose(h);return report("E10B_STOP_ALLOC",4);}
        defaults(s);
        if(value(s,ASTRO_DISPLAY)!=ASTRO_STOCK ||
           select(s,ASTRO_DISPLAY,ASTRO_UI_RED)!=ASTRO_OK ||
           value(s,ASTRO_DISPLAY)!=ASTRO_UI_RED ||
           select(s,ASTRO_FILTER,0)!=ASTRO_UNAVAILABLE ||
           select(s,ASTRO_BRIGHTNESS,2)!=ASTRO_INVALID) {
            free(s);dlclose(h);return report("E10B_STOP_MODEL",5);
        }
        report("E10B_SETTINGS_OK",0);
        report("E10B_TREE_BEGIN",0);
        if(tree()!=0) {free(s);dlclose(h);return report("E10B_STOP_TREE",7);}
        report("E10B_TREE_OK",0);
        free(s);
        if(dlclose(h)!=0) return report("E10B_STOP_CLOSE",6);
        report("E10B_LOAD_MODEL_CLOSE_OK",0);
    }
    return report("E10B_PASS_ISOLATED_ONLY",0);
}
