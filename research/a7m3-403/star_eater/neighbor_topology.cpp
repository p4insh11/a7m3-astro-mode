// Exact uncompressed little-endian ARW integer-strip statistics, no demosaic.
// Same-ROI layout as baseline; phases 1/2 are green for RGGB only.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#include <string>
using U=uint16_t;
struct Stats {
    uint64_t n=0,gt=0,eq=0,gt4=0,bright8=0,bright8gt=0,bright8eq=0,bright16=0,bright16gt=0,bright16eq=0;
    void add(int v,int m,int black) {
        ++n;gt+=v>m;eq+=v==m;gt4+=v>m+4;
        if(v>=black+8){++bright8;bright8gt+=v>m;bright8eq+=v==m;}
        if(v>=black+16){++bright16;bright16gt+=v>m;bright16eq+=v==m;}
    }
    void emit() const {
        std::cout<<n<<','<<gt<<','<<eq<<','<<gt4<<','<<bright8<<','<<bright8gt<<','<<bright8eq<<','<<bright16<<','<<bright16gt<<','<<bright16eq<<'\n';
    }
};
int main(int argc,char**argv) {
    if(argc!=9 && argc!=10)return 2;
    bool full=argc==10 && std::string(argv[9])=="--full";
    if(argc==10&&!full)return 2;
    int w=std::stoi(argv[2]),h=std::stoi(argv[3]);
    auto offset=std::stoll(argv[4]); std::array<int,4> bl;
    for(int i=0;i<4;i++)bl[i]=std::stoi(argv[5+i]);
    if(w<1600||h<1600||offset<0)return 3;
    std::vector<U> img(size_t(w)*h);
    std::ifstream f(argv[1],std::ios::binary);f.seekg(offset);
    f.read(reinterpret_cast<char*>(img.data()),img.size()*sizeof(U));if(!f)return 4;
    struct Roi {int y,x,height,width;};
    std::vector<Roi> roi={{(h-1024)/2/2*2,(w-1024)/2/2*2,1024,1024},{256,256,1024,1024},{h-1280,w-1280,1024,1024}};
    // Full interior excludes 128 pixels at each edge; retain same-phase parity.
    if(full)roi={{128,128,((h-256)/2)*2,((w-256)/2)*2}};
    std::array<std::array<Stats,4>,4> st{};
    for(auto [y0,x0,rh,rw]:roi)for(int p=0;p<4;p++) {
        bool g=p==1||p==2;
        for(int y=y0+p/2;y<y0+rh;y+=2)for(int x=x0+p%2;x<x0+rw;x+=2){
            const U* a=&img[size_t(y)*w+x];
            int v=*a,m4=std::max({a[-2*w],a[2*w],a[-2],a[2]});
            int m8=std::max({m4,(int)a[-2*w-2],(int)a[-2*w+2],(int)a[2*w-2],(int)a[2*w+2]});
            st[p][0].add(v,m4,bl[p]);st[p][1].add(v,m8,bl[p]);
            if(g){
                int d4=std::max({a[-w-1],a[-w+1],a[w-1],a[w+1]});
                st[p][2].add(v,std::max(m4,d4),bl[p]);
                st[p][3].add(v,std::max(m8,d4),bl[p]);
            }
        }
    }
    const char*names[]={"same_phase_4","same_phase_8","green_cross_8","green_cross_12"};
    for(int p=0;p<4;p++)for(int k=0;k<4;k++)if(st[p][k].n){
        std::cout<<p<<','<<names[k]<<',';st[p][k].emit();
    }
}
