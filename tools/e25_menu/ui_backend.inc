/* E23B uses the U20 identity/stock/dirty contract, with an in-process
 * read-only U13-equivalent observation gate before the first UI color write.
 * No physical-memory writes; no effective-cache writes. */
#define UI_LOCAL 0x000ed92cu
#define UI_DIRTY 0x000ed8f8u
#define UI_WHITE 0xffffffffu
#define UI_MED 0xff101080u
#define UI_HIGH 0xff1818c0u
static int phys=-1;
static u32 ui_prev,ui_cal,ui_last_panel,ui_last_profile,ui_owned,ui_levels,ui_evf,ui_lcd,ui_off;
static unsigned ui_wait,ui_follow;
extern long lseek(int,long,int);
static int phys_read(u32 address,void *p,unsigned n){
    return phys>=0&&lseek(phys,(long)address,0)==(long)address&&read(phys,p,n)==(int)n;
}
static int physical_ok(void){
    static const unsigned char sig[]={0xfa,0xb1,0x23,0x78,0x01,0x2b,0x0a,0xd0,0x02,0xd3,0x02,0x2b};
    unsigned char got[12];
    return phys_read(0x036b7ff4u,got,12)&&same(sig,got,12);
}
static int panel(void){
    unsigned char p=0;
    return physical_ok()&&phys_read(0x0465155du,&p,1)&&(p==1||p==2)?p:0;
}
static int ui_maps(void){
    char l[512],perm[5],path[256];u32 a,b,off;unsigned flags=0;
    FILE*f=fopen("/proc/163/maps","r");if(!f)return 0;
    while(fgets(l,sizeof(l),f)){
        path[0]=0;
        int n=sscanf(l,"%x-%x %4s %x %*s %*s %255s",&a,&b,perm,&off,path);
        if(n==5&&!strcmp(path,OBJ)){
            if(a==0x065d8000u&&b==0x077cd000u&&!off&&!strcmp(perm,"r-xp"))flags|=1;
            if(a==0x077d5000u&&b==0x078c8000u&&off==0x11f5000u&&!strcmp(perm,"rw-p"))flags|=2;
        }
        if(n==4&&a==0x078c8000u&&b==0x07907000u&&!off&&!strcmp(perm,"rw-p")&&strstr(l,"00:00 0"))flags|=4;
        if(n==5&&!strcmp(path,"[heap]")&&a==0x16000u&&b>=0xed938u&&!off&&!strcmp(perm,"rw-p")&&strstr(l,"00:00 0"))flags|=8;
    }
    fclose(f);return flags==15&&obj==0x065d8000u;
}
static int ui_identity(void){
    u32 s,link,h[3],node;
    return epoch()==epoch0&&ui_maps()&&
        word(0x078cb290u,&s)&&s==0x93aa8u&&word(0xed8c4u,&link)&&link==0xed8d0u&&
        rd(0xed8d0u,h,12)&&h[0]==0x07822a48u&&h[1]==0&&h[2]==0xe49fac92u&&
        word(0xed8f0u,&node)&&node==0x07822ad0u;
}
static int ui_dirty_valid(u32 *v){return word(UI_DIRTY,v)&&(*v==2||*v==3);}
static int ui_dirty_sample(u32 *v){
    if(!word(UI_DIRTY,v)){note("E25_UI_DIRTY_READ_FAILED");return 0;}
    if(*v==2||*v==3)return 1;
    if(*v==1)return 2; /* hidden, stock repaint pending */
    hex("E25_UI_DIRTY_UNEXPECTED",*v);return 0;
}
static int ui_dirty(void){
    u32 v,newv=3;
    if(!ui_identity()){note("E25_UI_DIRTY_IDENTITY_CHANGED");return 0;}
    int rc=ui_dirty_sample(&v);
    if(rc!=1)return rc;
    if(v==2){
        rc=ui_dirty_sample(&v);
        if(rc!=1)return rc;
        /* Stock may have already requested the same redraw. */
        if(v==3)return 1;
        if(!wr(UI_DIRTY,&newv,4)){note("E25_UI_DIRTY_WRITE_FAILED");return 0;}
    }
    return ui_dirty_sample(&v);
}
static int ui_known(u32 v){
    return v==UI_WHITE||(v==UI_MED&&(ui_owned&1))||(v==UI_HIGH&&(ui_owned&2));
}
static void ui_sample(const char *label){
    u32 c[3];
    note(label);
    if(ui_identity()&&rd(UI_LOCAL,c,12)){hex("E25_UI_LOCAL",c[0]);hex("E25_UI_ADJ1",c[1]);hex("E25_UI_ADJ2",c[2]);}
}
static int ui_stock(void){
    u32 v[2],dirty;
    return ui_identity()&&rd(UI_LOCAL,v,8)&&v[0]==UI_WHITE&&v[1]==UI_WHITE&&ui_dirty_valid(&dirty);
}
static int ui_begin(void){
    if(phys<0)phys=open("/dev/mem",0);
    if(!ui_stock()||panel()!=1){note("E25_UI_PREFLIGHT_REFUSED");return 0;}
    ui_prev=ui_cal=ui_last_panel=ui_last_profile=ui_owned=0;
    ui_wait=ui_follow=0;
    note("E25_UI_PREFLIGHT_OK_LCD_TO_EVF_TO_LCD");
    return 1;
}
static int ui_apply(u32 p,u32 profile){
    u32 v,d,desired=p==2?UI_WHITE:profile==3?UI_MED:UI_HIGH;
    if(!ui_identity()){note("E25_UI_APPLY_IDENTITY_CHANGED");return 0;}
    int rc=ui_dirty_sample(&d);
    if(rc!=1)return rc;
    if(!word(UI_LOCAL,&v)){note("E25_UI_APPLY_LOCAL_READ_FAILED");return 0;}
    if(!ui_known(v)){hex("E25_UI_APPLY_LOCAL_UNEXPECTED",v);return 0;}
    if(panel()!=(int)p)return 2; /* panel moved; wait for next stable pair */
    if(v!=desired){
        if(!word(UI_LOCAL,&d)||d!=v)return 0;
        if(desired==UI_MED)ui_owned|=1;
        if(desired==UI_HIGH)ui_owned|=2;
        if(!wr(UI_LOCAL,&desired,4)||!word(UI_LOCAL,&v)||v!=desired)return 0;
    }
    rc=ui_dirty();
    if(rc!=1)return rc;
    if(p==1){ui_lcd++;ui_levels|=1u<<(profile-3);note(profile==3?"E25_UI_LCD_MED":"E25_UI_LCD_HIGH");}
    else{ui_evf++;note("E25_UI_EVF_WHITE");}
    ui_sample("E25_UI_APPLIED");ui_follow=8;
    return 1;
}
static int ui_tick(u32 profile){
    u32 p=(u32)panel();
    if(!p){note("E25_UI_PANEL_UNKNOWN");return 0;}
    if(p!=ui_prev){hex("E25_UI_PANEL_OBSERVED",p);}
    if(!ui_cal||ui_cal<3){
        if(++ui_wait>160){note("E25_UI_CALIBRATION_TIMEOUT");return 0;}
        if(p==ui_prev){
            if(ui_cal==0&&p==1){ui_cal=1;note("E25_UI_CAL_LCD1");}
            else if(ui_cal==1&&p==2){ui_cal=2;note("E25_UI_CAL_EVF");}
            else if(ui_cal==2&&p==1){if(!ui_stock()){note("E25_UI_CAL_STOCK_CHANGED");return 0;}ui_cal=3;note("E25_UI_CAL_LCD2_OK");}
        }
    }
    if(ui_follow&&p==ui_prev){if(!--ui_follow)ui_sample("E25_UI_FOLLOWUP");}
    if(ui_cal==3&&p==ui_prev&&(p!=ui_last_panel||profile!=ui_last_profile)){
        int rc=ui_apply(p,profile);
        if(!rc){note("E25_UI_APPLY_FAILED");return 0;}
        if(rc==1){ui_last_panel=p;ui_last_profile=profile;}
    }
    ui_prev=p;
    return 1;
}
static int ui_restore(void){
    u32 v,w=UI_WHITE;
    if(!ui_owned){if(ui_stock()){note("E25_UI_STOCK_PAIR_OK_NO_COLOR_WRITE");return 1;}return 0;}
    if(!ui_identity()||!word(UI_LOCAL,&v)||!ui_known(v)){note("E25_UI_RESTORE_REFUSED");return 0;}
    u32 prior=v;
    if(v!=w&&(!word(UI_LOCAL,&v)||v!=prior||!wr(UI_LOCAL,&w,4)||!word(UI_LOCAL,&v)||v!=w)){note("E25_UI_RESTORE_WRITE_FAILED");return 0;}
    int redraw=0, hidden=0;
    for(int i=0;i<40;i++){
        if(!redraw){
            int rc=ui_dirty();
            if(!rc){note("E25_UI_RESTORE_DIRTY_FAILED");return 0;}
            if(rc==2&&!hidden){note("E25_UI_RESTORE_WAIT_VISIBLE");hidden=1;}
            redraw=rc==1;
        }
        if(redraw&&ui_stock()){note("E25_UI_STOCK_PAIR_OK");ui_sample("E25_UI_FINAL");ui_owned=0;ui_off++;return 1;}
        if(epoch()!=epoch0)return 0;
        usleep(250000);
    }
    note("E25_UI_STOCK_PAIR_UNCONFIRMED");return 0;
}
