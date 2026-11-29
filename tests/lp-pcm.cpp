#include <cassert>
#include <cstdio>
#include "pcm_buffer.h"
static LpPcmBuffer pcm;
int main(){
 uint32_t packet[1024];for(uint32_t i=0;i<1024;i++)packet[i]=i+1;
 pcm.reset(20);pcm.fill(0);assert(pcm.scheduled==0&&pcm.underruns==0);
 pcm.copyPacket(packet,20);pcm.publish(20);pcm.running=true;pcm.fill(0);
 assert(pcm.scheduled==20&&pcm.last[0]&&pcm.underruns==0);
 for(unsigned i=0;i<20;i++)assert(pcm.dma[0][i]==i+1);
 for(unsigned i=20;i<256;i++)assert(pcm.dma[0][i]==0);
 pcm.fill(1);assert(!pcm.last[1]&&pcm.underruns==0);
 pcm.reset(512);pcm.copyPacket(packet,256);pcm.publish(256);pcm.running=true;
 pcm.fill(0);pcm.fill(1);assert(pcm.scheduled==256&&pcm.underruns==256);
 // Producer and consumer cursors wrap independently of ring indexing.
 pcm.reset(256);pcm.readAt=pcm.writeAt=0xffffff80u;
 pcm.copyPacket(packet,256);pcm.publish(256);pcm.running=true;pcm.fill(0);
 assert(pcm.freeFrames()==LpPcmBuffer::Capacity&&pcm.underruns==0);
 for(unsigned i=0;i<256;i++)assert(pcm.dma[0][i]==i+1);
 // Thousands of packets across many ring wraps preserve every stereo frame.
 const uint32_t total=100003;pcm.reset(total);pcm.running=true;
 uint32_t sent=0,played=0;unsigned index=0;
 while(played<total){
  while(sent<total&&pcm.freeFrames()>=1024){
   const uint32_t count=total-sent<1024?total-sent:1024;
   for(uint32_t i=0;i<count;i++)packet[i]=sent+i+1;
   pcm.copyPacket(packet,count);pcm.publish(count);sent+=count;
  }
  pcm.fill(index);
  for(uint32_t i=0;i<256;i++){
   if(played<total)assert(pcm.dma[index][i]==++played);
   else assert(pcm.dma[index][i]==0);
  }
  index^=1;
 }
 assert(pcm.scheduled==total&&pcm.underruns==0&&pcm.last[index^1]);
 puts("PASS: PCM prefill silence, tail padding, underrun accounting, cursor/ring wrap and frame ordering");
}
