/* A7M3 4.03 passive menu owner audit. No device, process or firmware writes.
 * Scan only resident pages in ordinary anonymous private mappings; retain no
 * raw page data. Stop on any identity or mapping failure. */
typedef unsigned u32;
typedef unsigned long long u64;
typedef void FILE;
extern FILE *fopen(const char*,const char*);
extern char *fgets(char*,int,FILE*);
extern int fclose(FILE*),sscanf(const char*,const char*,...);
extern int strcmp(const char*,const char*);
extern char *strstr(const char*,const char*);
extern unsigned long strtoul(const char*,char**,int);
extern int open(const char*,int,...),close(int),read(int,void*,unsigned),write(int,const void*,unsigned);
extern int pread(int,void*,unsigned,long),usleep(unsigned);
#define VU "/usr/lib/viewUnified2.so"
#define CC "/usr/lib/CautionConfig.so"
#define PAGE 4096u
#define MAXMAP 1024u
#define ROOT 0xa673dcu
#define CHILDREN 0x8f311cu
struct map {u32 a,b,kind;};
static struct map maps[MAXMAP];
static unsigned nm;
static u32 vu,cc,epoch0;
static int fd=-1,pm=-1;
static u32 page[PAGE/4];
static u64 present[256];
static void note(const char*s){unsigned n=0;while(s[n])n++;write(1,s,n);write(1,"\n",1);}
static void hex(const char*s,u32 x){char b[9];const char*h="0123456789abcdef";for(int i=7;i>=0;i--){b[i]=h[x&15];x>>=4;}b[8]=0;note(s);note(b);}
static u32 epoch(void){
 char l[1024];FILE*f=fopen("/proc/163/stat","r");if(!f)return 0;
 int ok=fgets(l,sizeof(l),f)!=0;fclose(f);if(!ok)return 0;
 char*p=strstr(l,"163 (im.elf) ");if(p!=l)return 0;p+=13;
 for(int i=3;i<22;i++){while(*p&&*p!=' ')p++;while(*p==' ')p++;if(!*p)return 0;}
 return (u32)strtoul(p,0,10);
}
static int file_id(const char*p,u32 size,u32 want){
 int f=open(p,0),n;u32 h=2166136261u,total=0;
 if(f<0)return 0;
 while((n=read(f,page,sizeof(page)))>0){unsigned char*b=(unsigned char*)page;for(int i=0;i<n;i++)h=(h^b[i])*16777619u;total+=(u32)n;if(total>size){close(f);return 0;}}
 close(f);return n==0&&total==size&&h==want;
}
static int load_maps(void){
 FILE*f=fopen("/proc/163/maps","r");char l[512],perm[5],path[256];u32 a,b,off;
 if(!f)return 0;nm=0;vu=cc=0;
 while(fgets(l,sizeof(l),f)){
  path[0]=0;int n=sscanf(l,"%x-%x %4s %x %*s %*s %255s",&a,&b,perm,&off,path);
  if(n<4||a>=b||b>0x70000000u)continue;
  u32 k=0;
  if(n==5&&!strcmp(perm,"r-xp")&&off==0){
   if(!strcmp(path,VU)){vu=a;k=2;}
   if(!strcmp(path,CC)){cc=a;k=2;}
  }
  if(!strcmp(perm,"rw-p")){
   if(n==4||!strcmp(path,"[heap]"))k=1;
   else if(!strcmp(path,VU)||!strcmp(path,CC))k=3;
  }
  if(k){if(nm==MAXMAP){fclose(f);return 0;}maps[nm++]=(struct map){a,b,k};}
 }
 fclose(f);return vu&&cc&&nm;
}
static int allowed(u32 a,u32 n,u32 mask){
 if(!n||a<0x10000||a>0x70000000u-n)return 0;
 for(unsigned i=0;i<nm;i++)if((mask&(1u<<maps[i].kind))&&a>=maps[i].a&&a+n<=maps[i].b)return 1;
 return 0;
}
static int rd(u32 a,void*p,unsigned n,u32 mask){return allowed(a,n,mask)&&pread(fd,p,n,(long)a)==(int)n;}
#define DATA ((1u<<1)|(1u<<3))
#define ALL (DATA|(1u<<2))
static int word(u32 a,u32*p){return rd(a,p,4,ALL);}
static int root_ok(void){
 u32 r[10];return rd(vu+ROOT,r,40,DATA)&&r[0]==cc+0x918ec8u&&r[1]==vu+CHILDREN&&r[2]==6&&r[5]==1&&r[6]>=1&&r[6]<=6;
}
static int owner(u32 a,u32 *v){
 /* Read only fields in the same validated map, not pointers from unknown pages. */
 if(!rd(a,v,0x198,DATA))return 0;
 return v[0]==vu+0x87b600u&&v[0x28/4]==vu+0x87b778u&&v[0x74/4]==0xaadca2c7u;
}
static int node(u32 a,u32 *v,u32 parent,u32 depth){
 u32 code;
 if((a&3)||!rd(a,v,40,DATA)){note("NODE_READ_SKIP");return 0;}
 if(v[2]>128){note("NODE_COUNT_SKIP");return 0;}
 if(v[4]!=parent){note("NODE_PARENT_SKIP");return 0;}
 if(v[5]!=depth){hex("NODE_DEPTH_SKIP",v[5]);return 0;}
 if(!allowed(v[0],8,1u<<3)){note("NODE_VPTR_SKIP");return 0;}
 if(!word(v[0],&code)||!allowed(code&~1u,2,1u<<2)){note("NODE_CODE_SKIP");return 0;}
 return 1;
}
static void props(u32 *v){
 u32 d[2],r[3];
 if(!rd(v[3],d,8,ALL)||d[1]>32||!d[1]||!allowed(d[0],d[1]*12,ALL)){note("PROP_SKIP");return;}
 for(unsigned j=0;j<d[1];j++){if(!rd(d[0]+12*j,r,12,ALL))break;hex("KEY",r[0]);hex("TYPE",r[1]);hex("VALUE",r[2]);}
}
static void tree(void){
 u32 r[10],cat[10],a;
 if(!rd(vu+ROOT,r,40,DATA)||!root_ok()){note("ROOT_SKIP");return;}
 for(unsigned j=0;j<6;j++){
  hex("CATEGORY",j+1);
  if(!word(r[1]+4*j,&a)||!node(a,cat,vu+ROOT,2)){note("CATEGORY_SKIP");continue;}
  hex("CAT_COUNT",cat[2]);props(cat);
 }
}
static int locate(u32 *out){
 u32 candidates=0,found=0,scanned=0,v[0x198/4];
 /* Up to 384 MiB of resident anonymous pages. No file/device mappings,
  * stacks, raw outputs, or reads of nonresident pages. */
 for(unsigned i=0;i<nm;i++){
  if(maps[i].kind!=1)continue;
  for(u32 a=maps[i].a;a<maps[i].b;){
   u32 num=(maps[i].b-a)/PAGE;if(num>256)num=256;if(!num)break;
   if(epoch()!=epoch0){note("STOP_EPOCH");return 1;}
   if(pread(pm,present,8*num,(long)((a/PAGE)*8))!=(int)(8*num)){note("STOP_PAGEMAP");return 1;}
   for(u32 j=0;j<num;j++){
    if(!(present[j]>>63))continue;
    u32 addr=a+j*PAGE;
    if(scanned>=98304u){note("STOP_SCAN_LIMIT");return 1;}
    scanned++;
    if(!rd(addr,page,PAGE,DATA))continue;
    for(unsigned k=0;k<PAGE/4;k++)if(page[k]==vu+0x87b600u){
     if(owner(addr+4*k,v)&&v[0x184/4]==vu+ROOT){found=addr+4*k;candidates++;hex("OWNER_CANDIDATE",found);}
    }
   }
   a+=num*PAGE;
   /* Let the UI service its own work between chunks. */
   usleep(1000);
  }
 }
 hex("PAGES_SCANNED",scanned);hex("OWNER_COUNT",candidates);
 if(epoch()!=epoch0||candidates!=1)return 0;
 *out=found;return 1;
}
static void snapshot(u32 a){
 u32 v[0x198/4],r[10];
 if(!root_ok()||!rd(vu+ROOT,r,40,DATA)){note("ROOT_NOT_STOCK");return;}
 hex("ROOT_SELECTED",r[6]);
 if(!owner(a,v)){note("OWNER_ABSENT_OR_REUSED");return;}
 hex("OWNER",a);hex("VIEW_MODE",v[0x130/4]);
 hex("VIEW_CATEGORY",v[0x134/4]);hex("VIEW_PAGE",v[0x138/4]);
 hex("VIEW_ROW",v[0x13c/4]);hex("PREVIOUS_CATEGORY",v[0x14c/4]);
 hex("VIEW_ROOT_IS_STOCK",v[0x184/4]==vu+ROOT);
 hex("CURRENT_NODE_PRESENT",v[0x188/4]!=0);
}
int main(void){
 note("E17_PASSIVE_BEGIN");
 epoch0=epoch();
 if(!epoch0||!file_id(VU,10854816u,0xce4f06d8u)||!file_id(CC,10206464u,0xfb61b21fu)||!load_maps()){note("STOP_ID");return 1;}
 u32 orig_vu=vu,orig_cc=cc,a=0;
 fd=open("/proc/163/mem",0);pm=open("/proc/163/pagemap",0);
 if(fd<0||pm<0||!root_ok()){note("STOP_READ_OR_ROOT");return 1;}
 note("SIGNATURES_OK");hex("EPOCH",epoch0);
 if(!locate(&a)){note("STOP_INITIAL_OWNER");return 1;}
 for(unsigned stage=0;stage<5;stage++){
  if(stage)for(int t=0;t<50;t++)usleep(500000);
  if(epoch()!=epoch0||!load_maps()||vu!=orig_vu||cc!=orig_cc){note("STOP_ID_CHANGED");return 1;}
  hex("STAGE",stage);
  {char line[80];FILE *f=fopen("/proc/uptime","r");if(f){if(fgets(line,sizeof(line),f))note(line);fclose(f);}}
  if(stage==4){u32 fresh=0;if(locate(&fresh)){hex("OWNER_SAME",fresh==a);a=fresh;}else{note("REENTRY_OWNER_UNCONFIRMED");continue;}}
  snapshot(a);
  if(!stage)tree();
 }
 if(epoch()!=epoch0){note("STOP_EPOCH");return 1;}
 note("E17_END_READ_ONLY");close(pm);close(fd);return 0;
}
