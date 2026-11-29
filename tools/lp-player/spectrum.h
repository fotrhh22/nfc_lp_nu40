#pragma once
#include <stdint.h>
// Twenty six-bit pixel heights per frame (15 bytes). No amplitude rescaling.
static inline uint8_t lpSpectrumHeight(const uint8_t* frame,uint8_t band){
 const uint16_t bit=uint16_t(band)*6;const uint8_t byte=bit/8,shift=bit%8;
 uint16_t value=frame[byte]>>shift;
 if(shift>2)value|=uint16_t(frame[byte+1])<<(8-shift);
 return uint8_t(value&63);
}
