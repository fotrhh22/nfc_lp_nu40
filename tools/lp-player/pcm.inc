// Independent Mac USB -> I2S test mode; no media is read from DFPlayer's SD.
@PCM_BUFFER@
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
