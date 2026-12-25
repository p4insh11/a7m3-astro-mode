// Compare repeated local peaks at identical mosaic coordinates across exposure groups.
#define main raw_pair_stats_main
#include "raw_pair_stats.cpp"
#undef main
int main(int argc,char**argv){
  if(argc!=35)return 2; // width,height, 8 paths+offsets for each group
  int w=std::stoi(argv[1]),h=std::stoi(argv[2]),n=1024;
  std::array<std::pair<int,int>,3> loc={{{(h-n)/2/2*2,(w-n)/2/2*2},{256,256},{h-n-256,w-n-256}}};
  std::array<vector<uint8_t>,2> counts={vector<uint8_t>(3*n*n),vector<uint8_t>(3*n*n)};
  for(int g=0;g<2;g++)for(int f=0;f<8;f++){
    int i=3+g*16+f*2;auto img=read(argv[i],w,h,std::stoll(argv[i+1]));
    for(int r=0;r<3;r++){
      auto [y0,x0]=loc[r];
      for(int y=0;y<n;y++)for(int x=0;x<n;x++)
        counts[g][(r*n+y)*n+x]+=img.at(y0+y,x0+x)>maxnbr(img,y0+y,x0+x)+4;
    }
  }
  std::cout<<"phase,threshold_pre,selected_3p2s,any_4s,all_4s,post_4s_occurrences\n";
  for(int ph=0;ph<4;ph++)for(int threshold:{4,6,8}){
    long long total=0,any=0,all=0,sum=0;
    for(int r=0;r<3;r++)for(int y=ph/2;y<n;y+=2)for(int x=ph%2;x<n;x+=2){
      auto idx=(r*n+y)*n+x;if(counts[0][idx]>=threshold){total++;any+=counts[1][idx]>0;all+=counts[1][idx]==8;sum+=counts[1][idx];}
    }
    std::cout<<ph<<","<<threshold<<","<<total<<","<<any<<","<<all<<","<<sum<<"\n";
  }
}
