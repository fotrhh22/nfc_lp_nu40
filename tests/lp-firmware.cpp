#include <cassert>
#include <algorithm>
#include <cstdio>
#include "Arduino.h"
#include "SPI.h"
uint64_t mockUs=0;bool mockPins[64];MockSerial Serial;MockSPI SPI;MockAudioSerial Serial1;
#define LP_HOST_TEST 1
#include "lp_player.ino"
static unsigned transfers=0;
void hostPresent(uint16_t* frame,uint16_t w,uint16_t h){assert(frame&&w==320&&h==240);++transfers;mockUs+=45000;}
static void tick(unsigned us){mockUs+=us;loop();}
static void flush(){for(int i=0;i<6;i++)tick(50000);}
static bool sent(uint8_t command,size_t start=0){for(size_t i=start;i<Serial1.packets.size();i++)if(Serial1.packets[i][3]==command)return true;return false;}
static unsigned coils(){unsigned bits=0;for(unsigned i=0;i<4;i++)if(mockPins[MOTOR_PINS[i]])bits|=1u<<i;return bits;}
static void reply(uint8_t command,uint16_t value,bool corrupt=false){
 uint8_t p[10]={0x7e,0xff,6,command,0,uint8_t(value>>8),uint8_t(value),0,0,0xef};uint16_t sum=0;
 for(int i=1;i<=6;i++)sum+=p[i];sum=uint16_t(0-sum);p[7]=sum>>8;p[8]=sum;
 if(corrupt)p[8]^=1;
 for(uint8_t b:p)Serial1.incoming.push_back(b);pollAudio();
}
int main(){
 std::fill(mockPins,mockPins+64,HIGH);mockPins[38]=mockPins[39]=LOW;
 rfid.hostVersion=255;setup();assert(!player.playing&&transfers>0&&!sent(0x12));
 assert(!rfidReady&&rfid.hostInits==1&&SPI.begins==2&&SPI.ends==1);
 tick(1100000);assert(!rfidReady&&rfid.hostInits==2);
 rfid.hostVersion=0x92;tick(1100000);assert(rfidReady&&rfid.hostInits==3);
 // No touch GPIO or calibration mode, even with both volume buttons held at boot.
 assert(mockPinModes[35]==0&&motorReady&&!motorRunning&&coils()==0);
 for(uint8_t pin:MOTOR_PINS)assert(mockPinModes[pin]==OUTPUT);
 mockPins[38]=mockPins[39]=HIGH;
 assert(LP_TRACK_COUNT>0);rfid.uid.size=lpTracks[0].uidLength;memcpy(rfid.uid.uidByte,lpTracks[0].uid,rfid.uid.size);rfid.hostCard=true;tick(110000);flush();assert(player.active==0&&player.present&&!player.playing&&!sent(0x12));
 togglePlayback();assert(!motorRunning);flush();assert(player.playing&&sent(0x12)&&motorRunning);
 const unsigned phases[8]={1,3,2,6,4,12,8,9};
 for(unsigned i=0;i<16;i++){assert(coils()==phases[i%8]);motorTick();}
 mockPins[37]=LOW;loop();tick(40000);assert(player.manualPause&&!player.playing&&!motorRunning&&coils()==0);motorTick();assert(coils()==0);
 mockPins[37]=HIGH;loop();tick(40000);flush();assert(sent(0x0e));
 const auto saved=player.positionMs;rfid.hostCard=false;tick(400000);assert(player.present&&player.manualPause&&player.positionMs==saved);
 const auto before=Serial1.packets.size();tick(61000000);assert(!player.playing&&player.manualPause);togglePlayback();flush();assert(player.playing&&sent(0x0d,before));rfid.hostCard=true;
 // Only debounced physical volume buttons control volume; motor keeps running.
 const uint8_t volume=player.volume;mockPins[38]=LOW;loop();tick(40000);assert(player.volume==volume+1&&motorRunning);
 tick(500000);assert(player.volume==volume+1);mockPins[38]=HIGH;loop();tick(40000);
 mockPins[39]=LOW;loop();tick(40000);assert(player.volume==volume);mockPins[39]=HIGH;loop();tick(40000);
 // Replace a queued play with pause if a card is removed before UART dispatch.
 audioCount=0;audioLoadedTrack=0;queueTransport(LpEvent::Start);assert(audioCount==1&&audioQueue[0].command==0x12);
 queueTransport(LpEvent::Pause);assert(audioCount==1&&audioQueue[0].command==0x0e);
 queueTransport(LpEvent::Resume);assert(audioCount==1&&audioQueue[0].command==0x12);
 queueAudio(0x06,17);queueAudio(0x06,18);assert(audioCount==2&&audioQueue[1].value==18);
 for(const auto& p:Serial1.packets){assert(p.size()==10&&p[0]==0x7e&&p[9]==0xef);uint16_t sum=0;for(int i=1;i<=6;i++)sum+=p[i];assert(uint16_t(0-sum)==uint16_t((p[7]<<8)|p[8]));}
 // Frequency bars point upward and freeze at the current MP3 time while paused.
 LpState graph;graph.active=0;graph.present=true;graph.positionMs=48500;
 lpRender(rgbFrame,graph,1000);std::vector<uint16_t> first(rgbFrame,rgbFrame+320*240);
 lpRender(rgbFrame,graph,9000);assert(std::equal(first.begin(),first.end(),rgbFrame));
 const auto& track=lpTracks[0];assert(track.spectrumFrames>1);
 bool nonzero=false;for(int y=108;y<142;y++)for(int x=142;x<306;x++)if(rgbFrame[y*320+x]!=0x0863)nonzero=true;assert(nonzero);
 // Columns are frequency bands; moving to a new sample changes heights, not a
 // left-to-right progress fill. The separate progress bar remains untouched.
 bool changed=false;
 for(uint32_t frame=0;frame<track.spectrumFrames;frame+=10){
  graph.positionMs=frame*LP_SPECTRUM_FRAME_MS;lpRender(rgbFrame,graph,9000);
  for(int y=108;y<142;y++)for(int x=142;x<306;x++)if(rgbFrame[y*320+x]!=first[y*320+x])changed=true;
  if(changed)break;
 }
 assert(changed);graph.positionMs=48500;
 graph.volume=30;lpRender(rgbFrame,graph,9000);
 for(int y=108;y<=142;y++)for(int x=142;x<306;x++)assert(rgbFrame[y*320+x]==first[y*320+x]);
 // End-of-song renders exactly the text-only initial screen, preserving volume.
 LpState initial;initial.volume=player.volume;
 lpRender(rgbFrame,initial,0);std::vector<uint16_t> waiting(rgbFrame,rgbFrame+320*240);
 player.active=0;player.present=true;player.playing=true;player.manualPause=false;
 player.positionMs=lpTracks[0].durationMs;player.anchorMs=millis();player.lastSeenMs=millis();
 audioCount=0;applyEvent(player.tick(millis()));
 assert(player.active==-1&&!player.present&&!player.playing&&player.positionMs==0);
 assert(!motorRunning&&coils()==0);
 assert(audioCount==1&&audioQueue[0].command==0x16);
 lpRender(rgbFrame,player,millis());assert(std::equal(waiting.begin(),waiting.end(),rgbFrame));
 togglePlayback();assert(!player.playing&&audioCount==1);
 applyEvent(player.scan(lpTracks[0].uid,lpTracks[0].uidLength,millis()));
 assert(player.active==0&&!player.playing&&audioCount==1);
 // An unstarted LP expires to the same default frame after one minute.
 rfid.hostCard=false;const auto expires=player.lastSeenMs+60000;
 assert(player.tick(expires-1)==LpEvent::None&&player.active==0);
 audioCount=0;applyEvent(player.tick(expires));
 assert(player.active==-1&&!player.present&&uiDirty);
 lpRender(rgbFrame,player,expires);assert(std::equal(waiting.begin(),waiting.end(),rgbFrame));
 togglePlayback();assert(!player.playing);
 // Unknown tag cancels even an undispatched play and removal renders default.
 audioCount=0;
 applyEvent(player.scan(lpTracks[0].uid,lpTracks[0].uidLength,millis()));togglePlayback();
 assert(audioCount==1&&audioQueue[0].command==0x12);
 uint8_t unknown[10];memset(unknown,0xff,sizeof unknown);assert(player.find(unknown,10)<0);
 applyEvent(player.scan(unknown,10,millis()));
 assert(player.active==-1&&player.unknown&&!player.playing);
 assert(audioCount==1&&audioQueue[0].command==0x16);
 applyEvent(player.tick(millis()+300));
 assert(!player.unknown&&player.active==-1&&!player.present);
 lpRender(rgbFrame,player,millis()+300);assert(std::equal(waiting.begin(),waiting.end(),rgbFrame));
 togglePlayback();assert(!player.playing&&audioCount==1);
 // Real DFPlayer completion, malformed/stale replies, SD removal and errors.
 applyEvent(player.scan(lpTracks[0].uid,lpTracks[0].uidLength,millis()));togglePlayback();
 reply(0x3d,lpTracks[0].trackNumber);assert(player.playing); // Play is still queued.
 flush();assert(motorRunning);
 reply(0x3d,lpTracks[0].trackNumber,true);assert(player.playing&&motorRunning);
 reply(0x3d,uint16_t(lpTracks[0].trackNumber+3001));assert(player.playing&&motorRunning);
 reply(0x3c,lpTracks[0].trackNumber);assert(player.playing); // USB disk completion isn't SD completion.
 reply(0x3d,lpTracks[0].trackNumber);assert(player.active==-1&&!motorRunning&&coils()==0);
 assert(audioCount==1&&audioQueue[0].command==0x16);
 for(auto failure:{uint8_t(0x40),uint8_t(0x3b)}){
  applyEvent(player.scan(lpTracks[0].uid,lpTracks[0].uidLength,millis()));togglePlayback();flush();assert(motorRunning);
  reply(failure,failure==0x40?6:2);assert(player.active==-1&&!motorRunning&&coils()==0);
 }
 if(LP_TRACK_COUNT>1){
  applyEvent(player.scan(lpTracks[0].uid,lpTracks[0].uidLength,millis()));togglePlayback();flush();
  applyEvent(player.scan(lpTracks[1].uid,lpTracks[1].uidLength,millis()));assert(!motorRunning);
  togglePlayback();reply(0x3d,lpTracks[0].trackNumber);assert(player.active==1&&player.playing);
  flush();reply(0x3d,lpTracks[0].trackNumber);assert(player.active==1&&motorRunning);
  reply(0x3d,lpTracks[1].trackNumber);assert(player.active==-1&&coils()==0);
 }
 setMotorRunning(true);assert(coils()!=0);
 motorService(motorMotion.nextUs+motorMotion.intervalUs());
 assert(motorMotion.fault&&!motorRunning&&coils()==0);
 setMotorRunning(true);assert(!motorMotion.fault&&motorRunning&&motorMotion.rpm==MOTOR_START_MILLI_RPM);
 setMotorRunning(false);assert(coils()==0);printMotorDiagnostics();
 // RFID absence must release audio/motor only after a full commanded turn.
 player.clearSelection();rfidWatch.reset();audioCount=0;rfid.hostCard=false;
 applyEvent(player.scan(lpTracks[0].uid,lpTracks[0].uidLength,millis()));
 togglePlayback();flush();assert(player.playing&&motorRunning);
 const uint32_t checkpoint=motorStepSnapshot();
 for(unsigned i=0;i<4095;i++)motorTick();
 loop();assert(player.playing&&motorStepSnapshot()-checkpoint==4095);
 motorTick();loop();assert(player.playing);
 tick(350000);assert(player.active==-1&&!motorRunning&&coils()==0);
 assert(audioCount==1&&audioQueue[0].command==0x16);
 puts("PASS: no-touch startup, physical buttons, half-step sequence/coils-off, DF completion/errors, UID gate and audio queue");
}
