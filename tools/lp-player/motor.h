#pragma once
#include <stdint.h>
// Commanded motion only: no encoder, no stall or physical RPM measurement.
struct LpMotorRamp {
 bool running=false,fault=false;
 uint8_t phase=0;
 uint32_t startRpm,targetRpm,accel,stepsPerRev,rpm=0,nextUs=0,lastUs=0;
 uint32_t steps=0,lateEvents=0,maxLateUs=0;
 uint64_t remainder=0;
 LpMotorRamp(uint32_t start,uint32_t target,uint32_t acceleration,uint32_t stepsRev)
 :startRpm(start),targetRpm(target),accel(acceleration),stepsPerRev(stepsRev){}
 uint32_t intervalUs()const{return uint32_t(60000000000ULL/(uint64_t(rpm)*stepsPerRev));}
 void start(uint32_t now){
  if(running)return; // Repeated play notifications must not restart the ramp.
  running=true;fault=false;rpm=startRpm;remainder=0;lastUs=now;nextUs=now+intervalUs();
 }
 void stop(){running=false;rpm=0;remainder=0;}
 bool tick(uint32_t now){
  if(!running||int32_t(now-nextUs)<0)return false;
  const uint32_t late=now-nextUs;
  if(late>maxLateUs)maxLateUs=late;
  if(late>100)++lateEvents;
  // Never emit a burst of catch-up steps after a missed deadline.
  if(late>=intervalUs()){fault=true;stop();return false;}
  const uint32_t elapsed=now-lastUs;lastUs=now;
  phase=(phase+1)&7;++steps;
  if(rpm<targetRpm){
   const uint64_t amount=uint64_t(accel)*elapsed+remainder;
   const uint32_t delta=uint32_t(amount/1000000ULL);remainder=amount%1000000ULL;
   rpm=delta>=targetRpm-rpm?targetRpm:rpm+delta;
  }
  nextUs+=intervalUs();
  if(int32_t(nextUs-now)<100){fault=true;stop();return false;}
  return true;
 }
};
