static LpMotorRamp motorMotion(MOTOR_START_MILLI_RPM,MOTOR_TARGET_MILLI_RPM,MOTOR_ACCEL_MILLI_RPM_S,MOTOR_HALF_STEPS_REV);
static volatile bool motorRunning=false;
static bool motorReady=false;
static void writeMotorPhase(bool enabled){
 static const uint8_t phases[8]={1,3,2,6,4,12,8,9};
 for(uint8_t i=0;i<4;i++)digitalWrite(MOTOR_PINS[i],enabled&&bool(phases[motorMotion.phase]&(1u<<i)));
}
static void motorService(uint32_t now){motorMotion.tick(now);motorRunning=motorMotion.running;writeMotorPhase(motorRunning);}
// TIMER4 is dedicated to this motor. TIMER0/RTC/RTOS timers are not repurposed.
// Priority6: no RTOS, SPI, UART, allocation or logging in the interrupt.
#ifndef LP_HOST_TEST
#if defined(NRFX_TIMER4_ENABLED) && NRFX_TIMER4_ENABLED
#error "Motor owns TIMER4; disable other TIMER4 users before building"
#endif
static uint32_t motorNowUs(){NRF_TIMER4->TASKS_CAPTURE[1]=1;return NRF_TIMER4->CC[1];}
static void motorTick(){
 motorService(motorNowUs());
 if(motorRunning)NRF_TIMER4->CC[0]=motorMotion.nextUs;
 else NRF_TIMER4->TASKS_STOP=1;
}
extern "C" void TIMER4_IRQHandler(void){
 if(NRF_TIMER4->EVENTS_COMPARE[0]){NRF_TIMER4->EVENTS_COMPARE[0]=0;motorTick();}
 __DSB();
}
#else
static void motorTick(){motorService(motorMotion.nextUs);}
#endif
static void setMotorRunning(bool enabled){
#ifndef LP_HOST_TEST
 NVIC_DisableIRQ(TIMER4_IRQn);
#endif
 if(enabled&&motorReady){
  if(!motorMotion.running){
#ifndef LP_HOST_TEST
   NRF_TIMER4->TASKS_STOP=1;NRF_TIMER4->TASKS_CLEAR=1;
#endif
   motorMotion.start(0);
#ifndef LP_HOST_TEST
   NRF_TIMER4->EVENTS_COMPARE[0]=0;NRF_TIMER4->CC[0]=motorMotion.nextUs;
   NVIC_ClearPendingIRQ(TIMER4_IRQn);NRF_TIMER4->TASKS_START=1;
#endif
  }
 }else{
#ifndef LP_HOST_TEST
  NRF_TIMER4->TASKS_STOP=1;NRF_TIMER4->EVENTS_COMPARE[0]=0;NVIC_ClearPendingIRQ(TIMER4_IRQn);
#endif
  motorMotion.stop();
 }
 motorRunning=motorMotion.running;writeMotorPhase(motorRunning);
#ifndef LP_HOST_TEST
 if(motorReady)NVIC_EnableIRQ(TIMER4_IRQn);
#endif
}
static void initMotor(){
 for(uint8_t pin:MOTOR_PINS){digitalWrite(pin,LOW);pinMode(pin,OUTPUT);}
#ifndef LP_HOST_TEST
 NVIC_DisableIRQ(TIMER4_IRQn);
 NRF_TIMER4->TASKS_STOP=1;NRF_TIMER4->INTENCLR=0xffffffff;
 NRF_TIMER4->MODE=TIMER_MODE_MODE_Timer;NRF_TIMER4->BITMODE=TIMER_BITMODE_BITMODE_32Bit;
 NRF_TIMER4->PRESCALER=4; // 16MHz / 16 = 1MHz, free-running absolute deadlines.
 NRF_TIMER4->SHORTS=0;NRF_TIMER4->TASKS_CLEAR=1;NRF_TIMER4->EVENTS_COMPARE[0]=0;
 NRF_TIMER4->INTENSET=TIMER_INTENSET_COMPARE0_Msk;
 NVIC_SetPriority(TIMER4_IRQn,6);NVIC_ClearPendingIRQ(TIMER4_IRQn);
#endif
 motorReady=true;setMotorRunning(false);
}
static void printMotorDiagnostics(){
#ifndef LP_HOST_TEST
 const bool enabled=NVIC_GetEnableIRQ(TIMER4_IRQn);NVIC_DisableIRQ(TIMER4_IRQn);
#endif
 const LpMotorRamp snapshot=motorMotion;
#ifndef LP_HOST_TEST
 if(enabled)NVIC_EnableIRQ(TIMER4_IRQn);
#endif
 Serial.print("Motor commanded milliRPM=");Serial.print(snapshot.rpm);
 Serial.print(" target=");Serial.print(MOTOR_TARGET_MILLI_RPM);
 Serial.print(" running=");Serial.print(snapshot.running);
 Serial.print(" ramping=");Serial.print(snapshot.running&&snapshot.rpm<snapshot.targetRpm);
 Serial.print(" steps=");Serial.print(snapshot.steps);
 Serial.print(" lateEvents(>100us)=");Serial.print(snapshot.lateEvents);
 Serial.print(" maxLateUs=");Serial.print(snapshot.maxLateUs);
 Serial.print(" timingFault=");Serial.println(snapshot.fault);
 Serial.println("Commanded speed only; physical RPM/stall is not measured.");
}

static uint32_t motorStepSnapshot(){
#ifndef LP_HOST_TEST
 const bool enabled=NVIC_GetEnableIRQ(TIMER4_IRQn);NVIC_DisableIRQ(TIMER4_IRQn);
#endif
 const uint32_t steps=motorMotion.steps;
#ifndef LP_HOST_TEST
 if(enabled)NVIC_EnableIRQ(TIMER4_IRQn);
#endif
 return steps;
}
