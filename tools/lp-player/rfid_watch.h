#pragma once
#include <stdint.h>
// Motor commands, not measured shaft angle. Allow scan scheduling after a turn.
struct LpRfidWatch {
 bool armed=false,waiting=false;
 uint32_t seenSteps=0,graceAtMs=0;
 static constexpr uint32_t scanGraceMs=300;
 void reset(){armed=waiting=false;}
 void seen(uint32_t steps){seenSteps=steps;waiting=false;}
 bool tick(bool playing,bool running,uint32_t steps,uint32_t stepsPerTurn,uint32_t now){
  if(!playing||!running){reset();return false;}
  if(!armed){armed=true;seen(steps);return false;}
  if(uint32_t(steps-seenSteps)<stepsPerTurn)return false;
  if(!waiting){waiting=true;graceAtMs=now;return false;}
  return uint32_t(now-graceAtMs)>=scanGraceMs;
 }
};
