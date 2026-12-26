#include <fstream>
#include <iostream>
#include <vector>
#include <array>
#include <cstdint>
#include <stdexcept>
int main(int argc,char**argv){
 if(argc!=5)return 2;
 std::ifstream f(argv[1],std::ios::binary);if(!f)return 3;
 auto off=std::stoll(argv[2]); auto w=std::stoi(argv[3]); auto h=std::stoi(argv[4]);
 f.seekg(off);
 std::vector<uint16_t> row(w);std::array<uint64_t,4> count{};
 for(int y=0;y<h;y++){
  f.read((char*)row.data(),w*2);if(!f)return 4;
  for(auto i:row) count[i&3]++;
 }
 for(auto c:count)std::cout<<c<<" ";
}
