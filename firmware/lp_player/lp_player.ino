// UID-selected LP player. No lyric-demo runtime dependency.
#include <Arduino.h>
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ILI9341.h>
#include <MFRC522.h>
#include "lp_assets.h"
static_assert(LP_PACKAGE_ID==0xb4c8736cu,"Regenerate LP player and assets together");
constexpr uint8_t TFT_ROTATION=3;
constexpr uint8_t TFT_CS=44,TFT_DC=3,TFT_RESET=4,RFID_CS=26,RFID_RESET=27;
constexpr uint8_t PLAY_BUTTON=37,VOLUME_UP_BUTTON=38,VOLUME_DOWN_BUTTON=39;
constexpr uint8_t MOTOR_PINS[4]={40,41,42,43};
constexpr uint32_t MOTOR_START_MILLI_RPM=1800,MOTOR_TARGET_MILLI_RPM=7300,MOTOR_ACCEL_MILLI_RPM_S=2000,MOTOR_HALF_STEPS_REV=4096;
Adafruit_ILI9341 tft(&SPI,TFT_DC,TFT_CS,TFT_RESET);
MFRC522 rfid(RFID_CS,RFID_RESET);
static uint16_t rgbFrame[320*240];
static LpState player;
static LpRfidWatch rfidWatch;
static uint32_t lastRfidInitMs=0;
static constexpr uint32_t TFT_SPI_HZ=16000000;
static bool uiDirty=true,rfidReady=false;
static uint32_t lastDrawMs=0,lastRfidMs=0;
static uint8_t lastUid[10],lastUidLength=0;
static uint32_t rfidAttempts=0,rfidReads=0,lastRfidReportMs=0;
static uint8_t lastWakeStatus=255;static bool lastSelectOk=false,rfidDiagnostics=false;
struct Button {
 uint8_t pin;bool raw=HIGH,stable=HIGH;uint32_t at=0;
 explicit Button(uint8_t p):pin(p){}
 bool pressed(uint32_t now){bool value=digitalRead(pin);if(value!=raw){raw=value;at=now;}if(stable!=value&&uint32_t(now-at)>=35){stable=value;return !stable;}return false;}
};
static Button playButton{PLAY_BUTTON},volumeUpButton{VOLUME_UP_BUTTON},volumeDownButton{VOLUME_DOWN_BUTTON};
static void applyEvent(LpEvent event);
static void pushFinishedFrame();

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

struct AudioPacket {uint8_t command;uint16_t value;};
static AudioPacket audioQueue[8];static uint8_t audioCount=0,audioRx[10],audioRxSize=0;
static uint16_t audioLoadedTrack=0;static uint32_t lastAudioSend=0;
static bool isTransport(uint8_t c){return c==0x12||c==0x0d||c==0x0e||c==0x16;}
static void queueAudio(uint8_t command,uint16_t value){
 if(command==0x06)for(uint8_t i=0;i<audioCount;i++)if(audioQueue[i].command==command){audioQueue[i].value=value;return;}
 if(audioCount>=8){Serial.println("DFPlayer command queue full");return;}
 audioQueue[audioCount++]={command,value};
}
static void queueTransport(LpEvent event){
 // Replace pending transport intent so a removed card cannot leave a queued play.
 uint8_t keep=0;for(uint8_t i=0;i<audioCount;i++)if(!isTransport(audioQueue[i].command))audioQueue[keep++]=audioQueue[i];audioCount=keep;
 uint16_t track=player.active<0?0:lpTracks[player.active].trackNumber;
 if(event==LpEvent::Start)queueAudio(0x12,track);
 else if(event==LpEvent::Resume)queueAudio(audioLoadedTrack==track?0x0d:0x12,audioLoadedTrack==track?0:track);
 else if(event==LpEvent::Pause)queueAudio(0x0e,0);
 else if(event==LpEvent::Stop)queueAudio(0x16,0);
}
static void sendAudio(uint8_t command,uint16_t value){
 uint8_t p[10]={0x7e,0xff,6,command,1,uint8_t(value>>8),uint8_t(value),0,0,0xef};uint16_t sum=0;
 for(int i=1;i<=6;i++)sum+=p[i];sum=uint16_t(0-sum);p[7]=sum>>8;p[8]=sum;Serial1.write(p,10);
 if(command==0x12)audioLoadedTrack=value;if(command==0x16)audioLoadedTrack=0;
 if(command==0x12||command==0x0d)setMotorRunning(player.playing);
 else if(command==0x0e||command==0x16)setMotorRunning(false);
}
static void pumpAudio(uint32_t now){
 if(!audioCount||uint32_t(now-lastAudioSend)<40)return;lastAudioSend=now;
 AudioPacket p=audioQueue[0];for(uint8_t i=1;i<audioCount;i++)audioQueue[i-1]=audioQueue[i];--audioCount;sendAudio(p.command,p.value);
}
static void handleAudioReply(uint8_t command,uint16_t value){
 if(command==0x3d){
  // Ignore an old track's completion and any completion preceding a queued command.
  if(!player.playing||player.active<0||value!=audioLoadedTrack||value!=lpTracks[player.active].trackNumber)return;
  for(uint8_t i=0;i<audioCount;i++)if(isTransport(audioQueue[i].command))return;
 }else if(command!=0x40&&!(command==0x3b&&(value&2)))return;
 player.clearSelection();applyEvent(LpEvent::Stop);
}
static void pollAudio(bool report=true){
 while(Serial1.available()){
  uint8_t b=Serial1.read();if(!audioRxSize&&b!=0x7e)continue;audioRx[audioRxSize++]=b;
  if((audioRxSize==2&&b!=255)||(audioRxSize==3&&b!=6)){audioRxSize=0;continue;}
  if(audioRxSize!=10)continue;audioRxSize=0;uint16_t sum=0;for(int i=1;i<=6;i++)sum+=audioRx[i];
  if(audioRx[9]!=0xef||uint16_t(0-sum)!=uint16_t((audioRx[7]<<8)|audioRx[8]))continue;
  if(report){Serial.print("DFPlayer cmd=");Serial.print(audioRx[3]);Serial.print(" value=");Serial.println((audioRx[5]<<8)|audioRx[6]);
   if(audioRx[3]==0x40)Serial.println("DFPlayer returned an error; numeric code above");
   handleAudioReply(audioRx[3],uint16_t(audioRx[5])<<8|audioRx[6]);}
 }
}
static void initAudio(){
 Serial1.begin(9600);delay(1500);sendAudio(0x09,2);delay(200);sendAudio(0x06,player.volume);delay(40);sendAudio(0x16,0);delay(40);queueAudio(0x48,0);
}

static void pushFinishedFrame(){tft.drawRGBBitmap(0,0,rgbFrame,320,240);}
// Independent Mac USB -> I2S test mode; no media is read from DFPlayer's SD.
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

#ifndef LP_HOST_TEST
#include <nrf_i2s.h>
constexpr uint8_t PCM_BCK=5,PCM_LCK=7,PCM_DIN=28;
static_assert(PCM_BCK!=RFID_CS&&PCM_BCK!=RFID_RESET&&PCM_LCK!=RFID_CS&&PCM_LCK!=RFID_RESET,"PCM/RFID pin collision");
static LpPcmBuffer pcm;
static bool pcmFirstEvent=true,pcmInitialized=false;
static uint8_t pcmActiveBuffer=0;
static bool pcmDiscarding=false;static uint32_t pcmDiscardMs=0;
extern "C" void I2S_IRQHandler(void){
 if(NRF_I2S->EVENTS_TXPTRUPD){
  NRF_I2S->EVENTS_TXPTRUPD=0;(void)NRF_I2S->EVENTS_TXPTRUPD;
  if(pcmFirstEvent){pcmFirstEvent=false;nrf_i2s_tx_buffer_set(NRF_I2S,pcm.dma[1]);}
  else{
   const uint8_t released=pcmActiveBuffer;pcmActiveBuffer^=1;
   if(pcm.last[released]){pcm.running=false;pcm.finished=true;}
   pcm.fill(released);__DMB();nrf_i2s_tx_buffer_set(NRF_I2S,pcm.dma[released]);
  }
 }
 __DSB();
}
static void stopPcm(){
 NVIC_DisableIRQ(I2S_IRQn);NRF_I2S->INTENCLR=0xffffffff;
 if(pcmInitialized){NRF_I2S->EVENTS_STOPPED=0;NRF_I2S->TASKS_STOP=1;const uint32_t began=millis();while(!NRF_I2S->EVENTS_STOPPED&&uint32_t(millis()-began)<20)yield();}
 nrf_i2s_disable(NRF_I2S);pcmInitialized=false;pcm.running=false;
}
static bool startPcm(){
 stopPcm();pcmFirstEvent=true;pcmActiveBuffer=0;
 NRF_CLOCK->EVENTS_HFCLKSTARTED=0;NRF_CLOCK->TASKS_HFCLKSTART=1;
 const uint32_t began=millis(),expected=CLOCK_HFCLKSTAT_STATE_Msk|CLOCK_HFCLKSTAT_SRC_Msk;
 while((NRF_CLOCK->HFCLKSTAT&expected)!=expected){if(uint32_t(millis()-began)>=100)return false;yield();}
 pinMode(PCM_BCK,OUTPUT);digitalWrite(PCM_BCK,LOW);pinMode(PCM_LCK,OUTPUT);digitalWrite(PCM_LCK,LOW);pinMode(PCM_DIN,OUTPUT);digitalWrite(PCM_DIN,LOW);
 nrf_i2s_pins_set(NRF_I2S,g_ADigitalPinMap[PCM_BCK],g_ADigitalPinMap[PCM_LCK],NRF_I2S_PIN_NOT_CONNECTED,g_ADigitalPinMap[PCM_DIN],NRF_I2S_PIN_NOT_CONNECTED);
 // 32 MHz / 32 = 1 MHz MCK, / 32 = exactly 31,250 stereo frames/s.
 if(!nrf_i2s_configure(NRF_I2S,NRF_I2S_MODE_MASTER,NRF_I2S_FORMAT_I2S,NRF_I2S_ALIGN_LEFT,NRF_I2S_SWIDTH_16BIT,NRF_I2S_CHANNELS_STEREO,NRF_I2S_MCK_32MDIV32,NRF_I2S_RATIO_32X))return false;
 pcm.fill(0);pcm.fill(1);NRF_I2S->EVENTS_TXPTRUPD=0;NRF_I2S->INTENCLR=0xffffffff;
 nrf_i2s_transfer_set(NRF_I2S,LpPcmBuffer::Block,nullptr,pcm.dma[0]);nrf_i2s_int_enable(NRF_I2S,NRF_I2S_INT_TXPTRUPD_MASK);
 NVIC_ClearPendingIRQ(I2S_IRQn);NVIC_SetPriority(I2S_IRQn,6);NVIC_EnableIRQ(I2S_IRQn);
 nrf_i2s_enable(NRF_I2S);nrf_i2s_task_trigger(NRF_I2S,NRF_I2S_TASK_START);pcmInitialized=true;return true;
}
static void servicePcm(){pollAudio(false);pumpAudio(millis());yield();}
static bool pcmExact(void* destination,size_t count){
 uint8_t* out=static_cast<uint8_t*>(destination);uint32_t progress=millis();
 while(count){
  size_t n=Serial.read(out,count);
  if(n){out+=n;count-=n;progress=millis();}
  else{if(!Serial||uint32_t(millis()-progress)>2000)return false;servicePcm();}
 }
 return true;
}
static void finishUsbPcm(bool error){
 stopPcm();queueTransport(LpEvent::Stop);uiDirty=true;
 if(error){pcmDiscarding=true;pcmDiscardMs=millis();}
}
static bool discardPcmInput(){
 if(!pcmDiscarding)return false;
 while(Serial.available()){Serial.read();pcmDiscardMs=millis();}
 if(uint32_t(millis()-pcmDiscardMs)>=100)pcmDiscarding=false;
 return true;
}
static void runUsbPcm(){
 // Caller consumed L. Header: LPPCM1 + u32 frame count + u16 optional DF track.
 char tail[5];uint32_t frames;uint16_t speakerTrack;
 if(!pcmExact(tail,5)||memcmp(tail,"PPCM1",5)||!pcmExact(&frames,4)||!pcmExact(&speakerTrack,2)||!frames){finishUsbPcm(true);Serial.println("ERROR header");return;}
 bool known=speakerTrack==0;
 for(uint16_t i=0;i<LP_TRACK_COUNT;i++)if(lpTracks[i].trackNumber==speakerTrack)known=true;
 if(!known){finishUsbPcm(true);Serial.println("ERROR speaker track");return;}
 player.clearSelection();setMotorRunning(false);queueTransport(LpEvent::Stop);rfidDiagnostics=false;
 LpCanvas c{rgbFrame};c.rect(0,0,320,240,0x0863);c.text(14,8,"LP / USB AUDIO",0x7c51);
 c.text(76,80,"31250 HZ / STEREO",0xef7e);c.text(70,104,"MAC -> PCM5102A",0xef7e);c.text(76,132,"CTRL+C TO STOP",0x7c51);pushFinishedFrame();
 pcm.reset(frames);
 if(!startPcm()){finishUsbPcm(true);Serial.println("ERROR I2S");return;}
 Serial.println("READY 31250 stereo16");
 uint32_t received=0;bool speakerStarted=false;alignas(4) static uint32_t packet[1024];
 while(received<frames&&Serial){
  uint16_t count;
  if(!pcmExact(&count,2)||!count||count>1024||count>frames-received||!pcmExact(packet,size_t(count)*4)){finishUsbPcm(true);Serial.println("ERROR packet");return;}
  const uint32_t began=millis();
  while(pcm.freeFrames()<count){if(!Serial||uint32_t(millis()-began)>2000){finishUsbPcm(true);Serial.println("ERROR buffer timeout");return;}servicePcm();}
  pcm.copyPacket(packet,count);__DMB();pcm.publish(count);received+=count;
  if(!pcm.running&&!pcm.finished&&(received>=LpPcmBuffer::Prefill||received==frames)){
   pcm.running=true;
   if(speakerTrack&&!speakerStarted){queueAudio(0x12,speakerTrack);speakerStarted=true;}
  }
  Serial.write('K');servicePcm();
 }
 const uint32_t began=millis();while(!pcm.finished&&Serial&&uint32_t(millis()-began)<3000)servicePcm();
 const bool complete=pcm.finished;finishUsbPcm(!complete);
 Serial.print(complete?"DONE frames=":"ERROR incomplete frames=");Serial.print(pcm.scheduled);Serial.print(" underrun_frames=");Serial.println(pcm.underruns);
}
#else
static bool discardPcmInput(){return false;}
static void runUsbPcm(){}
#endif

static void renderAt(uint32_t){const uint32_t began=millis();lpRender(rgbFrame,player,began);pushFinishedFrame();lastDrawMs=began;uiDirty=false;}
static void applyEvent(LpEvent event){
 if(event==LpEvent::None)return;
 if(!player.playing)setMotorRunning(false);
 queueTransport(event);uiDirty=true;
 Serial.print("LP state: ");Serial.print(player.playing?"playing":"paused");Serial.print(" track=");Serial.println(player.active);
}
static void togglePlayback(){
 if(!player.present){Serial.println("PLAY blocked: registered NFC required");return;}
 applyEvent(player.toggle(millis()));
}
static void changeVolume(int amount){player.adjustVolume(amount);queueAudio(0x06,player.volume);uiDirty=true;Serial.print("Volume=");Serial.println(player.volume);}
static void printUid(const uint8_t* uid,uint8_t size){
 Serial.print("UID ");const char* hex="0123456789ABCDEF";
 for(uint8_t i=0;i<size;i++){Serial.print(hex[uid[i]>>4]);Serial.print(hex[uid[i]&15]);}Serial.println();
}
static void initRfid(){
 // Force hardware reset even when the still-powered reader left RST high.
 digitalWrite(TFT_CS,HIGH);digitalWrite(RFID_CS,HIGH);
 digitalWrite(RFID_RESET,LOW);pinMode(RFID_RESET,OUTPUT);delay(5);
 digitalWrite(RFID_RESET,HIGH);delay(50);
 rfid.PCD_Init();uint8_t version=rfid.PCD_ReadRegister(MFRC522::VersionReg);
 lastRfidInitMs=millis();
 rfidReady=version!=0&&version!=255;Serial.print("RC522 version=");Serial.println(version);
 if(!rfidReady){applyEvent(player.lost(millis()));uiDirty=true;}
}
static void pollRfid(uint32_t now){
 if(!rfidReady){if(uint32_t(now-lastRfidInitMs)>=1000)initRfid();return;}
 if(uint32_t(now-lastRfidMs)<100)return;lastRfidMs=now;
 digitalWrite(TFT_CS,HIGH);
 uint8_t atqa[2],size=2;auto status=rfid.PICC_WakeupA(atqa,&size);
 ++rfidAttempts;lastWakeStatus=uint8_t(status);lastSelectOk=false;
 if(status!=MFRC522::STATUS_OK&&status!=MFRC522::STATUS_COLLISION)return;
 lastSelectOk=rfid.PICC_ReadCardSerial();if(!lastSelectOk)return;++rfidReads;
 const bool changed=lastUidLength!=rfid.uid.size||memcmp(lastUid,rfid.uid.uidByte,rfid.uid.size);
 if(changed||(!player.present&&!player.unknown)){
  printUid(rfid.uid.uidByte,rfid.uid.size);lastUidLength=rfid.uid.size;memcpy(lastUid,rfid.uid.uidByte,lastUidLength);
  Serial.println(player.find(lastUid,lastUidLength)<0?"Unregistered UID: no playback":"Registered UID");uiDirty=true;
 }
 applyEvent(player.scan(rfid.uid.uidByte,rfid.uid.size,millis()));
 rfidWatch.seen(motorStepSnapshot());
 rfid.PICC_HaltA();rfid.PCD_StopCrypto1();
}
static void printRfidDiagnostics(){
 Serial.print("RFID ready=");Serial.print(rfidReady);
 Serial.print(" attempts=");Serial.print(rfidAttempts);Serial.print(" reads=");Serial.print(rfidReads);Serial.print(" wakeStatus=");Serial.print(lastWakeStatus);Serial.print(" selected=");Serial.println(lastSelectOk);
}
static void initSharedDisplay(){
 // Keep the reader off the shared bus while resetting/configuring the TFT.
 digitalWrite(TFT_CS,HIGH);pinMode(TFT_CS,OUTPUT);
 digitalWrite(RFID_CS,HIGH);pinMode(RFID_CS,OUTPUT);
 digitalWrite(RFID_RESET,LOW);pinMode(RFID_RESET,OUTPUT);delay(5);
 // SPI.end() requires an initialized Nordic driver; begin before uninit.
 SPI.setPins(46,47,45);SPI.begin();SPI.end();SPI.setPins(46,47,45);SPI.begin();
 Serial.println("LP boot: TFT init16MHz, reader held reset");
 tft.begin(TFT_SPI_HZ);tft.setRotation(TFT_ROTATION);renderAt(0);
}
static void printTftDiagnostics(){
 digitalWrite(RFID_CS,HIGH);tft.setSPISpeed(1000000);
 Serial.print("TFT id bytes=");
 for(uint8_t i=0;i<4;i++){Serial.print(tft.readcommand8(0xd3,i));Serial.print('/');}
 Serial.print(" power=");Serial.println(tft.readcommand8(0x0a));
 tft.setSPISpeed(TFT_SPI_HZ);
 Serial.println("TFT readback requires connected SDO/MISO;0/255 alone is inconclusive");
}
void setup(){
 initMotor();
 Serial.begin(115200);
 // Give a diagnostic USB connection time to attach after DFU/reboot.
 const uint32_t serialWait=millis();while(!Serial&&uint32_t(millis()-serialWait)<8000)delay(10);
 Serial.println("LP package=0xb4c8736c");
 Serial.println("LP boot: GPIO");
 pinMode(PLAY_BUTTON,INPUT_PULLUP);pinMode(VOLUME_UP_BUTTON,INPUT_PULLUP);pinMode(VOLUME_DOWN_BUTTON,INPUT_PULLUP);
 pinMode(TFT_CS,OUTPUT);digitalWrite(TFT_CS,HIGH);pinMode(RFID_CS,OUTPUT);digitalWrite(RFID_CS,HIGH);
 if(!motorReady)Serial.println("Motor timer unavailable: coils remain off");
 initSharedDisplay();
 Serial.println("LP boot: first frame");renderAt(0);
 Serial.println("LP boot: audio init");initAudio();
 Serial.println("LP boot: RFID init");initRfid();
 renderAt(0);
 Serial.println("LP boot: ready");Serial.println("LP player: registered UID selects song; p=play/pause, +/-=volume, i=diagnose, r=RFID logging, u=UID, b=buttons, m=motor diagnostics");
}
void loop(){
 uint32_t now=millis();pollAudio();pumpAudio(now);
 bool toggle=playButton.pressed(now),up=volumeUpButton.pressed(now),down=volumeDownButton.pressed(now);
 pollRfid(now);now=millis(); // RFID SPI work may advance the clock beyond scan time.
 bool wasPresent=player.present,wasUnknown=player.unknown;applyEvent(player.tick(now));
 if(wasPresent!=player.present||wasUnknown!=player.unknown)uiDirty=true;
 if(rfidWatch.tick(player.playing,motorRunning,motorStepSnapshot(),MOTOR_HALF_STEPS_REV,millis())){
  Serial.println("LP removed: no UID for one commanded revolution plus scan grace");
  player.clearSelection();rfidWatch.reset();applyEvent(LpEvent::Stop);
 }
 if(toggle)togglePlayback();if(up!=down)changeVolume(up?1:-1);
 if(!discardPcmInput()&&Serial.available()){
  char command=Serial.read();
  if(command=='L'){runUsbPcm();return;}
  else if(command=='p')togglePlayback();else if(command=='+')changeVolume(1);else if(command=='-')changeVolume(-1);
  else if(command=='d')printTftDiagnostics();
  else if(command=='i'){initRfid();printRfidDiagnostics();queueAudio(0x48,0);}
  else if(command=='r'){rfidDiagnostics=!rfidDiagnostics;printRfidDiagnostics();}
  else if(command=='m')printMotorDiagnostics();
  else if(command=='u')printUid(lastUid,lastUidLength);
  else if(command=='b'){Serial.print("Buttons play/up/down=");Serial.print(digitalRead(PLAY_BUTTON));Serial.print('/');Serial.print(digitalRead(VOLUME_UP_BUTTON));Serial.print('/');Serial.println(digitalRead(VOLUME_DOWN_BUTTON));}
 }
 if(rfidDiagnostics&&uint32_t(now-lastRfidReportMs)>=1000){lastRfidReportMs=now;printRfidDiagnostics();}
 if(uiDirty||(player.playing&&uint32_t(now-lastDrawMs)>=100))renderAt(0);
 yield();
}
