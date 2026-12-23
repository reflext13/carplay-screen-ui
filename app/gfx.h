// Small software renderer: clipped, anti-aliased, 32-bit. Everything is multiplied by the page fade (ga) and shifted by (dx,dy).
#pragma once
#include <stdint.h>
typedef uint8_t u8; typedef uint32_t u32; typedef int32_t i32;
#define W 1024
#define H 600
#define WHITE 0xFFFFFF
#define INK 0xF0F3F6
#define MUTED 0x969EA8
#define RED 0xD60A36
#define HOT 0xFF3A58
extern u32 *fb,*bg; extern int dx,dy,cx0,cy0,cx1,cy1; extern float ga;
extern const u8 assets[];
void clip(int x,int y,int w,int h);
void background_make(void); void copy(u32*d,const u32*s); void blend(const u32*a,const u32*b,u32 k);
void background(void);                                                  // the wallpaper, not faded or moved
void rrect(float x,float y,float w,float h,float r,u32 c,float top,float bottom);   // filled, vertical alpha gradient
void frame(float x,float y,float w,float h,float r,float t,u32 c,float top,float bottom);
void image(int off,int iw,int ih,int x,int y,float r,float bright);     // rounded corners
void icon(int id,int cx,int cy,u32 c,float a);
int  text_w(int f,const char*s);
void text(int f,const char*s,int x,int base,u32 c,float a);
void text_c(int f,const char*s,int cx,int base,u32 c,float a);
void arc(float cx,float cy,float r,float t,float from,float len,u32 c,float a); // angles in turns, fading tail
