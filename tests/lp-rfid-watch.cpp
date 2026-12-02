#include <cassert>
#include <cstdio>
#include "motor.h"
#include "rfid_watch.h"
int main(){
 LpMotorRamp motor(1800,7300,2000,4096);LpRfidWatch watch;
 motor.start(0);watch.tick(true,true,0,4096,0);
 bool checkedOldDeadline=false;
 while(motor.steps<3*4096){
  const auto us=motor.nextUs;assert(motor.tick(us));
  if(motor.steps%4096==0)watch.seen(motor.steps);
  assert(!watch.tick(true,true,motor.steps,4096,us/1000));
  if(!checkedOldDeadline&&us>=8220000){assert(motor.steps<4096);checkedOldDeadline=true;}
 }
 assert(checkedOldDeadline);
 // Removal, scan grace and a scan just before expiry.
 const auto at=motor.steps;watch.seen(at);
 assert(!watch.tick(true,true,at+4095,4096,30000));
 assert(!watch.tick(true,true,at+4096,4096,30001));
 assert(!watch.tick(true,true,at+4200,4096,30300));
 watch.seen(at+4200);assert(!watch.tick(true,true,at+4200,4096,30301));
 assert(!watch.tick(true,true,at+8296,4096,40000));
 assert(watch.tick(true,true,at+8400,4096,40300));
 // Paused/stopped clocks never expire; restart starts a fresh turn.
 assert(!watch.tick(false,false,at+8400,4096,90000)&&!watch.armed);
 assert(!watch.tick(true,false,at+8400,4096,100000));
 assert(!watch.tick(true,true,at+8400,4096,200000));
 // Both cumulative step and millis counters may wrap.
 watch.reset();watch.tick(true,true,0xfffffff0u,4096,0xfffffff0u);
 assert(!watch.tick(true,true,uint32_t(0xfffffff0u+4095),4096,0xfffffff1u));
 assert(!watch.tick(true,true,uint32_t(0xfffffff0u+4096),4096,0xfffffff2u));
 assert(watch.tick(true,true,uint32_t(0xfffffff0u+4200),4096,uint32_t(0xfffffff2u+300)));
 puts("PASS RFID commanded-turn watchdog: acceleration, repeated reads, grace, pause/restart and counter wrap");
}
