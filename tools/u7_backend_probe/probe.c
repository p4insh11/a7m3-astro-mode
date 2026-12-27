/* Read-only, exact-session probe of ordinary private process memory.
 * Target mem is opened O_RDONLY, only lseek/read are used on it.
 * stdout receives candidate addresses/counts, never raw heap data.
 * No /dev access, ptrace, injection, GPU surface writes or flash operations.
 */
typedef unsigned int u32;
extern int sys3(int,int,int,int);
#define PTR(x) ((int)(unsigned long)(x))
#define BASE 0x065d8000u
#define LO 0x00016000u
#define HI 0x0027b000u
#define PAGE 4096
static char maps[131072];
static u32 buf[PAGE/4];
static const u32 vptr[5]={0x0782b340,0x0782b5f8,0x0782b858,0x0782afb0,0x0782b7f8};
static const u32 first[5]={BASE+0x80f6c9,BASE+0x8128e1,BASE+0x8142dd,BASE+0x809b8d,BASE+0x814005};
static const u32 second[5]={BASE+0x80f6ed,BASE+0x812971,BASE+0x814301,BASE+0x809bb1,BASE+0x81403d};
static const char *names[5]={"CTX_MUSASHI","CTX_OGL","SHADER_2D","SHADER_MUSASHI","SHADER_MUSASHI_YUV"};
static u32 counts[5];
static int len(const char*s){int n=0;while(s[n])n++;return n;}
static int eq(const char*a,const char*b,int n){int i;for(i=0;i<n;i++)if(a[i]!=b[i])return 0;return 1;}
static void out(const char*s){sys3(4,1,PTR(s),len(s));}
static void hex(u32 x){char b[11]="0x00000000";int i;for(i=0;i<8;i++){u32 d=(x>>(28-4*i))&15;b[2+i]=(char)(d<10?'0'+d:'a'+d-10);}out(b);}
static int readfile(const char*p,char*b,int cap){int fd=sys3(5,PTR(p),0,0),n=0,k;if(fd<0)return -1;while(n<cap){k=sys3(3,fd,PTR(b+n),cap-n);if(k<0){n=-1;break;}if(!k)break;n+=k;}sys3(6,fd,0,0);return n;}
static int line(int n,const char*s){int i,k=len(s);for(i=0;i+k<=n;i++)if((i==0||maps[i-1]=='\n')&&eq(maps+i,s,k))return 1;return 0;}
static int gate(void){char comm[32];int n=readfile("/proc/163/comm",comm,sizeof(comm));if(n!=7||!eq(comm,"im.elf\n",7))return 0;
 n=readfile("/proc/163/maps",maps,sizeof(maps));if(n<=0||n==(int)sizeof(maps))return 0;
 return line(n,"00016000-0027b000 rw-p 00000000 00:00 0          [heap]\n")&&line(n,"065d8000-077cd000 r-xp 00000000 fc:0f 16389      /usr/lib/libObj.so\n")&&line(n,"077d5000-078c8000 rw-p 011f5000 fc:0f 16389      /usr/lib/libObj.so\n");}
static int rd(int f,u32 addr,void*b,int size){if(sys3(19,f,addr,0)!=(int)addr)return 0;return sys3(3,f,PTR(b),size)==size;}
int main_entry(int*stack){
 int f,i,j;u32 a,check[2],pages=0;(void)stack;
 if(!gate()){out("STOP_MAP_OR_PID_CHANGED\n");return 2;}
 f=sys3(5,PTR("/proc/163/mem"),0,0);if(f<0){out("STOP_READ_OPEN\n");return 2;}
 for(i=0;i<5;i++){if(!rd(f,vptr[i],check,8)||check[0]!=first[i]||check[1]!=second[i]){out("STOP_VTABLE_MISMATCH ");out(names[i]);out("\n");sys3(6,f,0,0);return 2;}}
 out("U7B_VTABLE_MATCH 5/5; ordinary heap only\n");
 for(a=LO;a<HI;a+=PAGE){
  if((pages&63)==0&&!gate()){out("STOP_MAP_CHANGED\n");sys3(6,f,0,0);return 2;}
  if(!rd(f,a,buf,PAGE)){out("STOP_READ ");hex(a);out("\n");sys3(6,f,0,0);return 2;}
  pages++;
  for(j=0;j<PAGE/4;j++)for(i=0;i<5;i++)if(buf[j]==vptr[i]){
   counts[i]++;
   if(counts[i]<=16){out("CANDIDATE ");out(names[i]);out(" addr=");hex(a+4*j);
    if(i>=2 && j+7<PAGE/4){out(" idx=");hex(buf[j+7]);}
    out("\n");}
  }
 }
 sys3(6,f,0,0);
 if(!gate()){out("STOP_MAP_CHANGED\n");return 2;}
 for(i=0;i<5;i++){out("COUNT ");out(names[i]);out("=");hex(counts[i]);out("\n");}
 out("U7B_DONE pages=");hex(pages);out(" no target writes\n");return 0;
}
