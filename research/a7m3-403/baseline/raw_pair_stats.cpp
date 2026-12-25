// Read-only, exact little-endian uncompressed ARW strip analysis.
// Each invocation reads two frames, with geometry supplied by inspect_arw.py.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>
using std::vector;
using std::uint16_t;
struct Img {
  int w,h; vector<uint16_t> a;
  uint16_t at(int y,int x)const{return a[(size_t)y*w+x];}
};
Img read(const char *f,int w,int h,long long off) {
  std::ifstream in(f,std::ios::binary); if(!in)throw std::runtime_error("open");
  Img im{w,h,vector<uint16_t>((size_t)w*h)};
  in.seekg(off);in.read((char*)im.a.data(),im.a.size()*2);
  if(!in)throw std::runtime_error("short strip");
  return im;
}
struct Stats {
  long long n=0;double sum=0,sq=0;std::array<long long,4> res{};
  int low=65535,high=0;long long greater=0,equal=0,greater4=0;
  std::array<int,65536> hist{};
  void add(int v,int mx){
    n++;sum+=v;sq+=(double)v*v;res[v%4]++;low=std::min(low,v);high=std::max(high,v);hist[v]++;
    greater+=v>mx;equal+=v==mx;greater4+=v>mx+4;
  }
  void emit(int frame,int phase,int roi)const{
    int last=-1,gcd=0,unique=0,p99=0,p999=0;long long cum=0;
    for(int i=low;i<=high;i++)if(hist[i]){
      cum+=hist[i];if(!p99&&cum>=n*.99)p99=i;if(!p999&&cum>=n*.999)p999=i;
      if(last>=0)gcd=std::gcd(gcd,i-last);last=i;unique++;
    }
    const double avg=sum/n;
    std::cout<<"raw,"<<frame<<","<<roi<<","<<phase<<","<<n<<","<<low<<","<<high<<","<<avg<<","<<sqrt(std::max(0.,sq/n-avg*avg))<<","<<unique<<","<<gcd;
    for(auto r:res)std::cout<<","<<(double)r/n;
    std::cout<<","<<(double)greater/n<<","<<(double)equal/n<<","<<(double)greater4/n<<","<<p99<<","<<p999<<"\n";
  }
};
struct Corr {
  long long n=0;double a=0,b=0,aa=0,bb=0,ab=0;
  void add(int x,int y){n++;a+=x;b+=y;aa+=(double)x*x;bb+=(double)y*y;ab+=(double)x*y;}
  double corr()const{double v1=aa/n-(a/n)*(a/n),v2=bb/n-(b/n)*(b/n);return v1>0&&v2>0?(ab/n-a/n*b/n)/sqrt(v1*v2):0;}
  double noise()const{double m=a/n;return sqrt(std::max(0.,aa/n-m*m)/2);}
};
int maxnbr(const Img& im,int y,int x){
  int v=0;for(int dy=-2;dy<=2;dy+=2)for(int dx=-2;dx<=2;dx+=2)if(dx||dy)v=std::max(v,(int)im.at(y+dy,x+dx));return v;
}
int main(int argc,char**argv){
  if(argc!=7) return 2;
  int w=std::stoi(argv[3]),h=std::stoi(argv[4]);
  auto a=read(argv[1],w,h,std::stoll(argv[5])),b=read(argv[2],w,h,std::stoll(argv[6]));
  const int nroi=1024;
  std::array<std::pair<int,int>,3> loc={{{(h-nroi)/2/2*2,(w-nroi)/2/2*2},{256,256},{h-nroi-256,w-nroi-256}}};
  std::cout.precision(10);
  for(int roi=0;roi<3;roi++){
    auto [y0,x0]=loc[roi];
    for(int ph=0;ph<4;ph++){
      Stats sa,sb;Corr hor,ver;
      for(int y=y0+ph/2;y<y0+nroi;y+=2)for(int x=x0+ph%2;x<x0+nroi;x+=2){
        int v=a.at(y,x),z=b.at(y,x);sa.add(v,maxnbr(a,y,x));sb.add(z,maxnbr(b,y,x));
        int d=z-v;
        hor.add(d,(int)b.at(y,x+2)-(int)a.at(y,x+2));
        ver.add(d,(int)b.at(y+2,x)-(int)a.at(y+2,x));
      }
      sa.emit(0,ph,roi);sb.emit(1,ph,roi);
      std::cout<<"pair,0,"<<roi<<","<<ph<<","<<hor.n<<","<<hor.noise()<<","<<hor.corr()<<","<<ver.corr()<<"\n";
    }
  }
  return 0;
}
