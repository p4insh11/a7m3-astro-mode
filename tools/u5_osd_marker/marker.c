/* One-shot U5 UI marker: existing process mappings only; no ptrace attach,
 * new physical mapping, executable writes, persistent setting or flash writes.
 * Never accepts a user-provided address. Exact template hash (local capture)
 * and current-region checks; native compositor is concurrent, not paused. */
#include "template.h"
typedef unsigned int u32;
typedef unsigned short u16;
extern int sys3(int,int,int,int);
#define PTR(x) ((int)(unsigned long)(x))
#define PIXELS (W*H)
static const u32 base[2]={0x0d809000,0x17e0c000};
static char maps[131072];
static u16 original[2][PIXELS],modified[2][PIXELS],expected[2][PIXELS],scratch[PIXELS];
static unsigned char touched[2][PIXELS];
static int fd=-1;
static int len(const char *s){int i=0;while(s[i])i++;return i;}
static void log(const char *s){sys3(4,1,PTR(s),len(s));}
static void hex(u32 x){char out[11]="0x00000000";int i;for(i=0;i<8;i++){unsigned d=(x>>(28-4*i))&15;out[2+i]=(char)(d<10?'0'+d:'a'+d-10);}log(out);}
static int same(const void *a,const void *b,int n){const unsigned char *p=a,*q=b;int i;for(i=0;i<n;i++)if(p[i]!=q[i])return 0;return 1;}
static int find(const char *b,int n,const char *s){int k=len(s),i;for(i=0;i+k<=n;i++)if((i==0||b[i-1]=='\n')&&same(b+i,s,k))return 1;return 0;}
static int readfile(const char *path,char *b,int cap){int f=sys3(5,PTR(path),0,0),n=0,k;if(f<0)return -1;
 while(n<cap){k=sys3(3,f,PTR(b+n),cap-n);if(k<0){n=-1;break;}if(k==0)break;n+=k;}sys3(6,f,0,0);return n;}
static int gate(void){char comm[32];int n=readfile("/proc/163/comm",comm,32);
 if(n!=7||!same(comm,"im.elf\n",7))return 0;
 n=readfile("/proc/163/maps",maps,sizeof(maps));
 if(n<=0||n==(int)sizeof(maps))return 0;
 return find(maps,n,"0d809000-0d89f000 rw-s 22a80000 fc:07 267        /dev/stream\n")&&
        find(maps,n,"17e0c000-17ea2000 rw-s 22b16000 fc:07 267        /dev/stream\n");}
static int io(int wr,u32 addr,void *buf,int n){
 if(sys3(19,fd,addr,0)!=(int)addr)return -1;
 return sys3(wr?4:3,fd,PTR(buf),n)==n?0:-1;
}
static u32 addr(int s,int i){return base[s]+2*((Y+i/W)*640+X+i%W);}
static int region(int s,u16 *out){int y;for(y=0;y<H;y++)if(io(0,addr(s,y*W),out+y*W,W*2))return -1;return 0;}
static u32 hash(const u16 *p){u32 h=2166136261u;int i;for(i=0;i<PIXELS;i++){h=(h^(p[i]&255))*16777619u;h=(h^(p[i]>>8))*16777619u;}return h;}
static u16 tint(u16 v){unsigned r=v>>12,g=(v>>8)&15,b=(v>>4)&15,a=v&15;
 if(!a||r!=g||r!=b||r<5)return v;
 /* Dim red, preserving alpha exactly. */ return (u16)((((r*3+2)/5)<<12)|a);}
static void copy(u16 *d,const u16 *s){int i;for(i=0;i<PIXELS;i++)d[i]=s[i];}
static int run(int s){
 int i;u16 now;
 /* Exact region before this surface; individual pixels verified just before store. */
 if(region(s,scratch)||!same(scratch,original[s],sizeof(scratch)))return -1;
 for(i=0;i<PIXELS;i++){
  if(modified[s][i]==original[s][i])continue;
  if(io(0,addr(s,i),&now,2)||now!=original[s][i])return -1;
  if(io(1,addr(s,i),&modified[s][i],2))return -1;
  touched[s][i]=1;expected[s][i]=modified[s][i];
 }
 return 0;
}
static void restore(int s){
 int i,any=0;u16 now;
 for(i=0;i<PIXELS;i++)if(touched[s][i])any=1;
 if(!any)return;
 /* If native redraw changed the region, do not restore stale pixels. */
 if(region(s,scratch)){log("RESTORE_READ_FAIL\n");return;}
 if(same(scratch,original[s],sizeof(scratch))){log("RESTORE_NATIVE_STOCK\n");return;}
 if(!same(scratch,expected[s],sizeof(scratch))){log("RESTORE_SKIPPED_NATIVE_CHANGED; refresh display\n");return;}
 for(i=0;i<PIXELS;i++)if(touched[s][i]){
  if(io(0,addr(s,i),&now,2)||now!=modified[s][i]||io(1,addr(s,i),&original[s][i],2)){
    log("RESTORE_INTERRUPTED; refresh display\n");return;}
 }
 if(!region(s,scratch)&&same(scratch,original[s],sizeof(scratch)))log("RESTORE_OK\n");
 else log("RESTORE_READBACK_CHANGED; refresh display\n");
}
int main_entry(int *stack){
 int s,i,check=1,rc=0;u32 ts[2]={3,0};char **argv=(char **)(stack+1);
 if(stack[0]==2&&len(argv[1])==4&&same(argv[1],"test",4))check=0;
 else if(stack[0]!=2||len(argv[1])!=5||!same(argv[1],"check",5)){log("USAGE: check or test\n");return 2;}
 if(!gate()){log("REFUSED_MAP\n");return 2;}
 fd=sys3(5,PTR("/proc/163/mem"),check?0:2,0);
 if(fd<0){log("REFUSED_OPEN\n");return 2;}
 for(s=0;s<2;s++){
  if(region(s,original[s])){log("REFUSED_READ\n");goto fail;}
  log(s?"B hash=":"A hash=");hex(hash(original[s]));log("\n");
  if(hash(original[s])!=EXPECTED_HASH){log("REFUSED_TEMPLATE; no write\n");goto fail;}
  copy(expected[s],original[s]);
  for(i=0;i<PIXELS;i++)modified[s][i]=tint(original[s][i]);
 }
 if(!gate()){log("REFUSED_MAP_CHANGED; no write\n");goto fail;}
 if(check){log("CHECK_OK; no write\n");sys3(6,fd,0,0);return 0;}
 for(s=0;s<2;s++){
  if(run(s)){log("PATCH_STOP; native changed or write failed\n");rc=3;break;}
  if(!region(s,scratch)&&same(scratch,modified[s],sizeof(scratch)))log(s?"B MARKER_OK\n":"A MARKER_OK\n");
  else log("NATIVE_CHANGED_AFTER_WRITE\n");
 }
 if(!rc)sys3(162,PTR(ts),0,0);
 /* A changed mapping is not safe to touch. */
 if(gate()){restore(0);restore(1);}else log("RESTORE_SKIPPED_MAP_CHANGED\n");
 sys3(6,fd,0,0);return rc;
fail:
 sys3(6,fd,0,0);return 2;
}
