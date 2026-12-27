#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <stdint.h>
typedef unsigned u32;
static const char *OBJ="/usr/lib/libObj.so";
static u32 obj=0x065d8000,epoch0=101,local=0xffffffffu,effective=0xffffffffu,dirtyword=2,physical_pos;
static int physical_panel=1,signature_valid=1,identity_valid=1,write_count=0;
static FILE *mock_maps(const char *name,const char *mode){
 (void)name;(void)mode;
 FILE*f=tmpfile();assert(f);
 fputs("065d8000-077cd000 r-xp 00000000 fc:0f 1 /usr/lib/libObj.so\n077d5000-078c8000 rw-p 011f5000 fc:0f 1 /usr/lib/libObj.so\n078c8000-07907000 rw-p 00000000 00:00 0\n00016000-00403000 rw-p 00000000 00:00 0 [heap]\n",f);
 rewind(f);return f;
}
static u32 epoch(void){return 101;}
static int word(u32 a,u32*v){
 switch(a){
 case 0x078cb290:*v=identity_valid?0x93aa8:0;break;
 case 0xed8c4:*v=0xed8d0;break;
 case 0xed8f0:*v=0x07822ad0;break;
 case 0xed8f8:*v=dirtyword;break;
 case 0xed92c:*v=local;break;
 default:return 0;
 }return 1;
}
static int rd(u32 a,void*p,unsigned n){
 u32 snap[3]={local,effective,0xffffffffu};
 if(a==0xed8d0){snap[0]=0x07822a48;snap[1]=0;snap[2]=0xe49fac92;}
 else if(a!=0xed92c)return 0;
 memcpy(p,snap,n);return 1;
}
static int wr(u32 a,const void*p,unsigned n){
 assert(n==4);u32 v;memcpy(&v,p,4);write_count++;
 if(a==0xed92c)local=v;
 else if(a==0xed8f8){dirtyword=2;effective=local;}
 else assert(0);
 return 1;
}
static int same(const void*a,const void*b,unsigned n){return !memcmp(a,b,n);}
static int mock_open(const char*p,int flags){assert(!strcmp(p,"/dev/mem")&&flags==0);return 1;}
static long mock_lseek(int fd,long a,int whence){assert(fd==1&&whence==0);physical_pos=(u32)a;return a;}
static int mock_read(int fd,void*p,unsigned n){
 assert(fd==1);
 unsigned char sig[]={0xfa,0xb1,0x23,0x78,0x01,0x2b,0x0a,0xd0,0x02,0xd3,0x02,0x2b};
 if(physical_pos==0x036b7ff4&&n==12){if(!signature_valid)sig[0]=0;memcpy(p,sig,n);}
 else if(physical_pos==0x0465155d&&n==1){*(unsigned char*)p=physical_panel;}
 else return -1;
 return n;
}
static int usleep(unsigned n){(void)n;return 0;}
static void note(const char*s){(void)s;}
static void hex(const char*s,u32 x){(void)s;(void)x;}
#define fopen mock_maps
#define open mock_open
#define lseek mock_lseek
#define read mock_read
#include "ui_backend.inc"
static void two(int p,u32 profile){physical_panel=p;assert(ui_tick(profile));assert(ui_tick(profile));}
int main(void){
 assert(ui_begin());two(1,3);assert(write_count==0);two(2,3);assert(write_count==0);two(1,3);assert(local==UI_MED&&effective==UI_MED);
 two(2,3);assert(local==UI_WHITE&&effective==UI_WHITE);
 two(1,3);assert(local==UI_MED);two(1,4);assert(local==UI_HIGH&&ui_levels==3);
 assert(ui_restore());assert(local==UI_WHITE&&effective==UI_WHITE&&ui_off==1);
 int prior=write_count;assert(ui_begin());signature_valid=0;assert(!ui_tick(3));assert(ui_restore());assert(write_count==prior);
 signature_valid=1;identity_valid=0;assert(!ui_begin());assert(write_count==prior);
 identity_valid=1;assert(ui_begin());two(1,3);two(2,3);two(1,3);
 prior=write_count;local=0x12345678;assert(!ui_restore());assert(write_count==prior);
 puts("E23B_UI_MOCK_PASS: calibrate/no-write, MED, EVF, LCD, HIGH, OFF, signature/identity/foreign-color refusal");
}
