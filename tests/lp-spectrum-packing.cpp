#include <cassert>
#include <fstream>
#include <iterator>
#include <vector>
#include "spectrum.h"
int main(int argc,char** argv){
 assert(argc==3);std::ifstream original(argv[1],std::ios::binary),encoded(argv[2],std::ios::binary);
 std::vector<uint8_t> raw((std::istreambuf_iterator<char>(original)),std::istreambuf_iterator<char>()),packed((std::istreambuf_iterator<char>(encoded)),std::istreambuf_iterator<char>());
 assert(!raw.empty()&&raw.size()%20==0&&packed.size()==raw.size()*3/4);
 for(size_t i=0;i<raw.size();i++){
  const unsigned expected=(unsigned(raw[i])*34+127)/255;
  assert(lpSpectrumHeight(packed.data()+(i/20)*15,i%20)==expected);
 }
}
