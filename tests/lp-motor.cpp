#include <cassert>
#include <cstdio>
#include "motor.h"
int main(){
 LpMotorRamp m(1800,5000,2000,4096);
 assert(!m.running&&!m.tick(0));m.start(100);
 assert(m.intervalUs()==8138&&m.rpm==1800);
 const auto first=m.nextUs;m.start(200);assert(m.nextUs==first);
 assert(!m.tick(first-1)&&m.phase==0);
 uint32_t prior=m.rpm;
 while(m.rpm<5000){assert(m.tick(m.nextUs));assert(m.rpm>=prior&&m.rpm<=5000);prior=m.rpm;}
 assert(m.lastUs>=1600000&&m.lastUs<1620000);
 assert(m.intervalUs()==2929&&m.running&&!m.fault);
 auto start=m.nextUs;
 for(int i=0;i<1000;i++)assert(m.tick(m.nextUs));
 assert(m.nextUs-start==2929000); // Absolute schedule: no accumulating ISR latency.
 auto phase=m.phase;m.stop();assert(!m.running&&m.rpm==0&&!m.tick(m.nextUs)&&m.phase==phase);
 m.start(0xfffffff0u);assert(m.tick(m.nextUs)); // Counter wrap.
 assert(m.tick(m.nextUs+150));assert(m.lateEvents==1&&m.maxLateUs==150);
 assert(!m.tick(m.nextUs+m.intervalUs()));assert(m.fault&&!m.running&&m.rpm==0);
 m.start(0);assert(!m.fault&&m.rpm==1800);
 LpMotorRamp fast(1800,7300,2000,4096);fast.start(0);
 while(fast.rpm<7300)assert(fast.tick(fast.nextUs));
 assert(fast.intervalUs()==2006&&fast.lastUs>=2750000&&fast.lastUs<2770000);
 // Repeated timing jitter within budget does not change commanded ramp bounds.
 LpMotorRamp jitter(1800,5000,2000,4096);jitter.start(0);
 for(int i=0;i<2000;i++){assert(jitter.tick(jitter.nextUs+(i%3)*60));assert(jitter.rpm<=5000);}
 puts("PASS motor ramp, deadlines, rollover, jitter, stop/restart and fault release state");
}
