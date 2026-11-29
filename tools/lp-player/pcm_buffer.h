// USB PCM transport: little-endian signed 16-bit stereo, one pair per uint32_t.
#pragma once
#include <stdint.h>
struct LpPcmBuffer {
 static constexpr uint32_t Rate=31250,Capacity=8192,Block=256,Prefill=4096;
 alignas(4) uint32_t ring[Capacity],dma[2][Block];
 volatile uint32_t readAt=0,writeAt=0,scheduled=0,total=0,underruns=0;
 volatile bool running=false,finished=false;
 bool last[2]={false,false};
 void reset(uint32_t frames){readAt=writeAt=scheduled=underruns=0;total=frames;running=finished=false;last[0]=last[1]=false;}
 uint32_t freeFrames()const{return Capacity-uint32_t(writeAt-readAt);}
 // Producer writes samples before publishing writeAt; consumer runs in I2S IRQ.
 void copyPacket(const uint32_t* packet,uint32_t count){const uint32_t base=writeAt;for(uint32_t i=0;i<count;i++)ring[(base+i)&(Capacity-1)]=packet[i];}
 void publish(uint32_t count){writeAt+=count;}
 void fill(uint8_t index){
  last[index]=false;
  for(uint32_t i=0;i<Block;i++){
   uint32_t frame=0;
   if(running&&scheduled<total){
    if(readAt!=writeAt){frame=ring[readAt&(Capacity-1)];++readAt;if(++scheduled==total)last[index]=true;}
    else ++underruns;
   }
   dma[index][i]=frame;
  }
 }
};
