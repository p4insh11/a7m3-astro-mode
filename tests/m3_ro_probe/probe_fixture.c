/* Host fixture. All target descriptors and proc metadata are synthetic. */
#ifndef __SIG_ATOMIC_TYPE__
#define __SIG_ATOMIC_TYPE__ int
#endif
#define main probe_main
#define fopen mock_fopen
#define fgets mock_fgets
#define fclose mock_fclose
#define feof mock_feof
#define ferror mock_ferror
#define pread mock_pread
#define alarm mock_alarm
#define sigprocmask mock_sigprocmask
#define __fxstat64 mock_fxstat64
#define __fxstatat64 mock_fxstatat64
#define __errno_location mock_errno
#include "../../tools/m3_ro_probe/probe.c"
#undef main
#undef alarm
extern unsigned alarm(unsigned);
extern int pause(void),puts(const char*);

#define IMAGES \
 "10000000-1084a000 r-xp 00000000 01:02 10 " VU "\nVmFlags: rd ex mr mw me \n" \
 "10851000-10a62000 rw-p 00849000 01:02 10 " VU "\nVmFlags: rd wr mr mw me ac \n" \
 "10a62000-10a8e000 rw-p 00000000 00:00 0\nVmFlags: rd wr mr mw me ac \n" \
 "12000000-13000000 r-xp 00000000 01:02 11 " CC "\nVmFlags: rd ex mr mw me \n" \
 "14000000-15000000 r-xp 00000000 01:02 12 " OBJ "\nVmFlags: rd ex mr mw me \n"
static const char maps_good[]=IMAGES
 "20000000-20001000 rw-p 00000000 00:00 0 [heap]\nVmFlags: rd wr mr mw me ac \n";
static const char maps_moved[]=IMAGES
 "20001000-20002000 rw-p 00000000 00:00 0 [heap]\nVmFlags: rd wr mr mw me ac \n";
static const char maps_io[]=IMAGES
 "20000000-20001000 rw-p 00000000 00:00 0 [heap]\nVmFlags: rd wr io pf \n";
static const char maps_no_flags[]=IMAGES
 "20000000-20001000 rw-p 00000000 00:00 0 [heap]\n";
static const char *source_maps=maps_good,*clock_line="1.00 0.00\n";
static int reads,relocate,expiry,mock_error;
static const char *cursor;

FILE *mock_fopen(const char *path,const char *mode){
 if(strcmp(mode,"r"))return 0;
 if(!strcmp(path,"/proc/163/stat")){
  cursor="163 (im.elf) S 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 42\n";
 }else if(!strcmp(path,"/proc/uptime"))cursor=clock_line;
 else if(!strcmp(path,"/proc/163/smaps"))cursor=source_maps;
 else return 0;
 return (FILE*)1;
}
char *mock_fgets(char *out,int size,FILE *file){
 if(file!=(FILE*)1||!*cursor)return 0;
 int i=0;
 while(*cursor&&i<size-1){
  if((out[i++]=*cursor++)=='\n')break;
 }
 out[i]=0;
 return out;
}
int mock_fclose(FILE *file){return file!=(FILE*)1;}
int mock_ferror(FILE *file){return file!=(FILE*)1;}
int mock_feof(FILE *file){return file==(FILE*)1&&!*cursor;}
int mock_pread(int input,void *out,unsigned length,long offset){
 (void)offset;
 if(input!=pm)return -1;
 reads++;
 for(unsigned i=0;i<length;i++)((unsigned char*)out)[i]=0;
 if(relocate)source_maps=maps_moved;
 if(expiry)clock_line="151.00 0.00\n";
 return (int)length;
}
int mock_fxstat64(int version,int input,void *out){(void)version;(void)input;(void)out;return -1;}
int mock_fxstatat64(int v,int f,const char *p,void *o,int flags){
 (void)p;(void)flags;return mock_fxstat64(v,f,o);
}
int *mock_errno(void){return &mock_error;}
int mock_sigprocmask(int how,const void *set,void *old){
 return how==1&&set&&!old?0:-1;
}
unsigned mock_alarm(unsigned limit){
 if(limit!=155)return 0;
 return alarm(1);
}

static int parse_benchmark(void){
 static char data[262144];
 unsigned used=(unsigned)snprintf(data,sizeof(data),"%s",maps_good);
 const char stats[]="Size: 4 kB\nRss: 4 kB\nPss: 4 kB\nShared_Clean: 0 kB\n"
  "Shared_Dirty: 0 kB\nPrivate_Clean: 4 kB\nPrivate_Dirty: 0 kB\n"
  "Referenced: 4 kB\nAnonymous: 4 kB\nSwap: 0 kB\nKernelPageSize: 4 kB\n"
  "MMUPageSize: 4 kB\nVmFlags: rd wr mr mw me ac \n";
 for(unsigned i=0;i<200;i++){
  unsigned a=0x30000000u+i*0x2000u;
  used+=(unsigned)snprintf(data+used,sizeof(data)-used,
    "%08x-%08x rw-p 00000000 00:00 0\n%s",a,a+0x1000u,stats);
 }
 source_maps=data;
 for(unsigned i=0;i<1000;i++){
  maps_lines=0;
  if(!parse_maps(0)||nm!=206)return 21;
 }
 return 0;
}

int main(int argc,char **argv){
 (void)argv;
 for(unsigned i=0;i<3;i++)backing[i]=(struct backing){1,2,10+i};
 if(argc==3)return parse_benchmark();
 if(argc==2){
  if(!arm_deadline())return 10;
  for(;;)pause();
 }
 epoch0=epoch();
 if(epoch0!=42||!load_maps())return 1;
 initial_nm=nm;initial_vu=vu;initial_cc=cc;initial_obj=obj;
 for(unsigned i=0;i<nm;i++)initial_maps[i]=maps[i];
 if(!session_ok()||!allowed(vu+ROOT,40,VIEW_DATA)||allowed(vu+ROOT,40,RAM))return 2;
 source_maps=maps_io;
 if(session_ok())return 3;
 source_maps=maps_no_flags;
 if(session_ok()||!maps_reason||strcmp(maps_reason,"vmflags_unavailable")||reads)return 4;
 source_maps="10000000-1084a000 r-xp 00000000 01:02 10 " VU "\nSize: 64 kB\n";
 if(parse_maps(1)||!maps_reason||strcmp(maps_reason,"vmflags_unavailable")||reads)return 11;
 source_maps=maps_good;
 backing[0].inode=99;
 if(session_ok())return 5;
 backing[0].inode=10;
 pm=4;
 u32 owner_result=1,widget_result=1;
 start=100;
 relocate=1;
 if(locate(&owner_result,&widget_result,1000)!=0||reads!=1||owner_result||widget_result)return 6;
 relocate=0;
 source_maps=maps_good;
 reads=0;
 clock_line="2.00 0.00\n";
 if(locate(&owner_result,&widget_result,200)!=0||reads)return 7;
 clock_line="151.00 0.00\n";
 if(locate(&owner_result,&widget_result,16000)!=2||reads)return 8;
 clock_line="10.00 0.00\n";
 maps_window=1000;maps_calls=0;maps_wall=MAP_WALL_MAX;maps_lines=0;
 if(session_ok()||!maps_reason||strcmp(maps_reason,"smaps_time_budget"))return 12;
 maps_calls=MAP_CALLS_MAX;
 if(load_maps()||strcmp(maps_reason,"smaps_call_budget"))return 13;
 maps_calls=0;maps_wall=0;maps_lines=MAP_LINES_MAX;
 if(load_maps()||strcmp(maps_reason,"smaps_line_budget"))return 14;
 stop_requested(15);
 if(load_maps()||reads)return 15;
 puts("fixture passed");
 return 0;
}
