#pragma once
#include <cassert>
#include <stdint.h>
struct MockSPI{unsigned begins=0,ends=0;bool initialized=false;void begin(){++begins;initialized=true;}void end(){assert(initialized);++ends;initialized=false;}void setPins(uint8_t miso,uint8_t sck,uint8_t mosi){assert(miso==46&&sck==47&&mosi==45);}};
extern MockSPI SPI;
