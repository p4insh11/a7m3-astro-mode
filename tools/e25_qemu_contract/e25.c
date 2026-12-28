/*
 * Standalone E25 lifecycle contract runner. No camera integration.
 * All events and backend outcomes are synthetic; no device files or IPC.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

enum { OFF, M1, M2 };
enum { MED, HIGH };
enum { MODE, LEVEL, EVF, BULB_TEST };
typedef struct { int mode, level, evf, test; } Settings;
typedef struct {
    Settings draft, target, applied, sent;
    unsigned generation, rev, applied_rev, sent_rev, ticket, next_ticket;
    int open, pending, blocked;
} State;
static unsigned long checks, failures;
static const char *scenario;
static void expect(int ok, const char *name) {
    ++checks;
    if (!ok) {
        ++failures;
        printf("FAIL scenario=%s check=%s\n", scenario, name);
    }
}
static int eq(Settings a, Settings b) {
    return a.mode==b.mode && a.level==b.level && a.evf==b.evf && a.test==b.test;
}
static Settings initial(void) { Settings a={OFF,MED,0,0}; return a; }
static State init(void) {
    State s;
    memset(&s,0,sizeof(s));
    s.target=s.draft=s.applied=initial();
    return s;
}
static unsigned enter(State *s) {
    if (!s->open) { ++s->generation; s->open=1; s->draft=s->target; }
    return s->generation;
}
static int valid(State *s,unsigned g) { return s->open && s->generation==g; }
static int edit(State *s,unsigned g,int field,int value) {
    if (!valid(s,g)) return 0;
    switch(field) {
    case MODE: if(value<OFF || value>M2) return 0; s->draft.mode=value; break;
    case LEVEL: if(s->draft.mode==OFF || value<MED || value>HIGH) return 0; s->draft.level=value; break;
    case EVF: if(s->draft.mode==OFF || value<0 || value>1) return 0; s->draft.evf=value; break;
    case BULB_TEST: if(value<0 || value>1) return 0; s->draft.test=value; break;
    default: return 0;
    }
    return 1;
}
static int confirm(State *s,unsigned g) {
    if (!valid(s,g)) return 0;
    if (!eq(s->target,s->draft)) { s->target=s->draft; ++s->rev; }
    return 1;
}
static int close_view(State *s,unsigned g) {
    if (!valid(s,g)) return 0;
    s->draft=s->target; s->open=0; return 1;
}
static unsigned dispatch(State *s) {
    if(s->pending || s->blocked || s->applied_rev==s->rev) return 0;
    s->sent=s->target; s->sent_rev=s->rev;
    s->pending=1; s->ticket=++s->next_ticket; return s->ticket;
}
static int receipt(State *s,unsigned ticket,int verified) {
    if(!s->pending || ticket!=s->ticket) return 0;
    s->pending=0;
    if(!verified) { s->blocked=1; return 1; }
    s->applied=s->sent; s->applied_rev=s->sent_rev; return 1;
}
static void set_all(State *s,unsigned g,Settings a) {
    /* Dependents can only change with displaying enabled. */
    expect(edit(s,g,MODE,M1),"enable staging");
    expect(edit(s,g,LEVEL,a.level),"level");
    expect(edit(s,g,EVF,a.evf),"EVF");
    expect(edit(s,g,BULB_TEST,a.test),"BULB TEST");
    expect(edit(s,g,MODE,a.mode),"mode");
}
static void settle(State *s) {
    unsigned t=dispatch(s);
    if(t) expect(receipt(s,t,1),"mock verified receipt");
    expect(eq(s->target,s->applied),"applied matches target");
    expect(s->rev==s->applied_rev,"revision caught up");
}
static void matrix(void) {
    unsigned cases=0; int mode,level,evf,test,exit_type,ok;
    scenario="matrix";
    for(mode=0;mode<3;mode++) for(level=0;level<2;level++)
    for(evf=0;evf<2;evf++) for(test=0;test<2;test++)
    for(exit_type=0;exit_type<4;exit_type++) for(ok=0;ok<2;ok++){
        State s=init(); Settings a={mode,level,evf,test};
        unsigned g=enter(&s),g2;
        set_all(&s,g,a);
        if(ok) expect(confirm(&s,g),"confirm");
        /* Exit types are only labels: MENU, HALF_PRESS, PLAYBACK, MAGNIFY. */
        expect(close_view(&s,g),"close");
        g2=enter(&s);
        expect(g2!=g,"new generation");
        expect(eq(s.draft,ok?a:initial()),"draft on reentry");
        expect(!edit(&s,g,MODE,M2),"old generation edit rejected");
        expect(!confirm(&s,g),"old generation confirm rejected");
        expect(!close_view(&s,g),"old generation close rejected");
        expect(s.open,"current remains open");
        settle(&s);
        ++cases;
    }
    printf("CASE matrix=%u labels=MENU,HALF_PRESS,PLAYBACK,MAGNIFY synthetic=1\n",cases);
}
static void dependencies(void) {
    State s=init(); unsigned g=enter(&s);
    scenario="dependencies";
    expect(!edit(&s,g,LEVEL,HIGH),"disabled level");
    expect(!edit(&s,g,EVF,1),"disabled EVF");
    expect(edit(&s,g,MODE,M2),"M2");
    expect(edit(&s,g,LEVEL,HIGH),"HIGH");
    expect(edit(&s,g,EVF,1),"EVF");
    expect(confirm(&s,g),"confirm enabled");
    settle(&s);
    expect(edit(&s,g,MODE,OFF),"OFF");
    expect(confirm(&s,g),"confirm OFF");
    expect(!edit(&s,g,LEVEL,MED),"OFF disabled");
    expect(close_view(&s,g),"close OFF");
    g=enter(&s);
    expect(edit(&s,g,MODE,M1),"M1");
    expect(s.draft.level==HIGH && s.draft.evf==1,"dependent memory");
    expect(confirm(&s,g),"confirm remembered");
    settle(&s);
}
static void wheel(void) {
    State s=init(); unsigned g=enter(&s); int i;
    scenario="wheel";
    expect(edit(&s,g,MODE,M2),"M2");
    for(i=0;i<200;i++) {
        int v=(i<100)? (i&1) : ((199-i)&1);
        expect(edit(&s,g,LEVEL,v),"synthetic wheel edit");
        expect(s.open && s.generation==g,"same open generation");
        expect(s.rev==0,"no implicit confirmation");
    }
    expect(confirm(&s,g),"single confirmation");
    settle(&s);
}
static void backend(void) {
    State s=init(); unsigned g=enter(&s),t,u;
    scenario="backend";
    expect(edit(&s,g,MODE,M1)&&confirm(&s,g),"confirm M1");
    t=dispatch(&s); expect(t!=0,"dispatch first");
    expect(edit(&s,g,MODE,M2)&&confirm(&s,g),"confirm M2");
    expect(edit(&s,g,LEVEL,HIGH)&&confirm(&s,g),"confirm HIGH");
    expect(!dispatch(&s),"serial dispatch");
    expect(!receipt(&s,t+10,1),"foreign ticket");
    expect(receipt(&s,t,1),"accept old but actual result");
    expect(s.applied.mode==M1 && s.applied_rev<s.rev,"actual old state");
    u=dispatch(&s); expect(u!=0 && u!=t,"coalesced next request");
    expect(s.sent.mode==M2 && s.sent.level==HIGH,"latest snapshot");
    expect(!receipt(&s,t,1),"duplicate receipt rejected");
    expect(receipt(&s,u,0),"unknown/failure");
    expect(s.blocked && s.applied.mode==M1,"last verified state retained");
    expect(edit(&s,g,MODE,OFF)&&confirm(&s,g),"new target");
    expect(!dispatch(&s),"blocked after unknown");
}
static int manual(void) {
    State s=init(); unsigned g=0,t=0; char line[80],cmd[24]; int value;
    puts("MANUAL synthetic=1 commands: enter, mode 0|1|2, level 0|1, evf 0|1, test 0|1, confirm, close, dispatch, ok, fail, status, quit");
    while(fgets(line,sizeof(line),stdin)) {
        int n=sscanf(line,"%23s %d",cmd,&value),r=0;
        if(n<1) continue;
        if(!strcmp(cmd,"quit")) break;
        if(!strcmp(cmd,"enter")) {g=enter(&s);r=1;}
        else if(!strcmp(cmd,"mode")&&n==2) r=edit(&s,g,MODE,value);
        else if(!strcmp(cmd,"level")&&n==2) r=edit(&s,g,LEVEL,value);
        else if(!strcmp(cmd,"evf")&&n==2) r=edit(&s,g,EVF,value);
        else if(!strcmp(cmd,"test")&&n==2) r=edit(&s,g,BULB_TEST,value);
        else if(!strcmp(cmd,"confirm")) r=confirm(&s,g);
        else if(!strcmp(cmd,"close")) r=close_view(&s,g);
        else if(!strcmp(cmd,"dispatch")) {unsigned next=dispatch(&s); if(next){t=next;r=1;}}
        else if(!strcmp(cmd,"ok")) r=receipt(&s,t,1);
        else if(!strcmp(cmd,"fail")) r=receipt(&s,t,0);
        else if(!strcmp(cmd,"status")) r=1;
        printf("EVENT=%s accepted=%d generation=%u open=%d target=%d,%d,%d,%d draft=%d,%d,%d,%d applied=%d,%d,%d,%d rev=%u applied_rev=%u pending=%d ticket=%u blocked=%d\n",
          cmd,r,s.generation,s.open,s.target.mode,s.target.level,s.target.evf,s.target.test,
          s.draft.mode,s.draft.level,s.draft.evf,s.draft.test,s.applied.mode,s.applied.level,s.applied.evf,s.applied.test,
          s.rev,s.applied_rev,s.pending,s.ticket,s.blocked);
    }
    return 0;
}
int main(int argc,char **argv) {
    puts("E25 CONTRACT RUNNER v0.1 backend=synthetic camera_integration=none");
    if(argc==2 && !strcmp(argv[1],"--manual")) return manual();
    if(argc!=1 && !(argc==2 && !strcmp(argv[1],"--selftest"))) {
        fprintf(stderr,"usage: %s [--selftest|--manual]\n",argv[0]);return 2;
    }
    matrix(); dependencies(); wheel(); backend();
    printf("RESULT checks=%lu failed=%lu status=%s\n",checks,failures,failures?"FAIL":"PASS");
    return failures?1:0;
}
