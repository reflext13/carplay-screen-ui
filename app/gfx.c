#include "gfx.h"
#include "assets.h"
u32 *fb,*bg; int dx,dy,cx0,cy0,cx1=W,cy1=H; float ga=1;
static inline float fsqrt(float v){ __asm__("fsqrt.s %0,%1":"=f"(v):"f"(v)); return v; }
static inline int imin(int a,int b){return a<b?a:b;} static inline int imax(int a,int b){return a>b?a:b;}
static inline float fmax_(float a,float b){return a>b?a:b;} static inline float fclamp(float v){return v<0?0:v>1?1:v;}
static inline void mix(u32*p,u32 c,u32 a){ // a 0..256
  u32 d=*p,rb=d&0xFF00FF,g=d&0xFF00; rb+=(((c&0xFF00FF)-rb)*a)>>8; g+=(((c&0xFF00)-g)*a)>>8; *p=0xFF000000|(rb&0xFF00FF)|(g&0xFF00); }
void clip(int x,int y,int w,int h){ cx0=imax(x,0); cy0=imax(y,0); cx1=imin(x+w,W); cy1=imin(y+h,H); }
void background_make(void){                                                   // stored at half size, smoothed up, with a light dither against banding
  const u8*s=assets+IMG_BG; static const u8 D[16]={0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5};
  for(int y=cy0;y<cy1;y++){ int sy=y>>1,y2=imin(sy+1,IMG_BG_H-1),fy=(y&1)*2+1; const u8*a=s+sy*IMG_BG_W*3,*b=s+y2*IMG_BG_W*3; u32*o=fb+y*W;
    for(int x=cx0;x<cx1;x++){ int sx=(x>>1)*3,x2=imin((x>>1)+1,IMG_BG_W-1)*3,fx=(x&1)*2+1,d=D[(y&3)*4+(x&3)]; u32 v=0xFF;
      for(int k=0;k<3;k++) v=v<<8|(((a[sx+k]*(4-fx)+a[x2+k]*fx)*(4-fy)+(b[sx+k]*(4-fx)+b[x2+k]*fx)*fy+d)>>4); o[x]=v; } } }
void copy(u32*d,const u32*s){ for(int y=cy0;y<cy1;y++){ const uint64_t*a=(const uint64_t*)(s+y*W); uint64_t*b=(uint64_t*)(d+y*W); int x=cx0; if(x<cx1&&(x&1)){ d[y*W+x]=s[y*W+x]; x++; } for(;x+1<cx1;x+=2) b[x>>1]=a[x>>1]; if(x<cx1) d[y*W+x]=s[y*W+x]; } }
void background(void){ copy(fb,bg); }
void blend(const u32*a,const u32*b,u32 k){                                // k 0..256, two pixels at a time
  const uint64_t M=0x00FF00FF00FF00FFull,*p=(const uint64_t*)a,*q=(const uint64_t*)b; uint64_t*o=(uint64_t*)fb; u32 i=256-k; for(int n=W*H/2;n--;){ uint64_t x=*p++,y=*q++; if(x==y){ *o++=x; continue; } *o++=((((x&M)*i+(y&M)*k)>>8)&M)|((((x>>8)&M)*i+((y>>8)&M)*k)&~M); } }
static inline float edge(float px,float py,float hw,float hh,float r){    // distance outside a rounded box, centre at 0
  float qx=(px<0?-px:px)-hw+r,qy=(py<0?-py:py)-hh+r; if(qx<=0) return qy-r; if(qy<=0) return qx-r; return fsqrt(qx*qx+qy*qy)-r; }
static void shape(float x,float y,float w,float h,float r,float t,u32 c,float a0,float a1){
  x+=dx; y+=dy; a0*=ga; a1*=ga; float hw=w/2,hh=h/2,mx=x+hw,my=y+hh; int ya=imax((int)y-1,cy0),yb=imin((int)(y+h)+2,cy1),xa=imax((int)x-1,cx0),xb=imin((int)(x+w)+2,cx1);
  for(int j=ya;j<yb;j++){ float py=j+.5f-my,k=fclamp((j+.5f-y)/h),al=(a0+(a1-a0)*k)*256; if(al<.5f) continue; u32*o=fb+j*W;
    int mid=(py<0?-py:py)<hh-fmax_(r,t)-1, l=(int)(x+fmax_(r,t)+2), e=(int)(x+w-fmax_(r,t)-2); // plain middle part needs no edge maths
    for(int i=xa;i<xb;i++){
      if(i>=l&&i<e){ if(t>0&&mid){ i=e-1; continue; } if(!(t>0)&&(py<0?-py:py)<hh-1){ u32 q=(u32)al; int z=imin(e,xb); for(;i<z;i++) mix(o+i,c,q); i--; continue; } }
      float d=edge(i+.5f-mx,py,hw,hh,r),v=fclamp(.5f-d); if(t>0) v-=fclamp(.5f-d-t); if(v>0) mix(o+i,c,(u32)(al*v)); } } }
void rrect(float x,float y,float w,float h,float r,u32 c,float a0,float a1){ shape(x,y,w,h,r,0,c,a0,a1); }
void frame(float x,float y,float w,float h,float r,float t,u32 c,float a0,float a1){ shape(x,y,w,h,r,t,c,a0,a1); }
void image(int off,int iw,int ih,int x,int y,float r,float br){
  x+=dx; y+=dy; const u8*s=assets+off; u32 b=(u32)(br*256);
  for(int j=imax(y,cy0);j<imin(y+ih,cy1);j++) for(int i=imax(x,cx0);i<imin(x+iw,cx1);i++){
    const u8*p=s+((j-y)*iw+i-x)*3; float v=1; int near=(i-x<r||x+iw-i<=r)&&(j-y<r||y+ih-j<=r); if(near) v=fclamp(.5f-edge(i+.5f-x-iw/2.f,j+.5f-y-ih/2.f,iw/2.f,ih/2.f,r)); if(v<=0) continue;
    u32 R=imin(p[0]*b>>8,255),G=imin(p[1]*b>>8,255),B=imin(p[2]*b>>8,255); mix(fb+j*W+i,R<<16|G<<8|B,(u32)(256*v*ga)); } }
static void mask(const u8*m,int w,int h,int x,int y,u32 c,float a){
  x+=dx; y+=dy; u32 q=(u32)(a*ga*257); if(!q) return;
  for(int j=imax(y,cy0);j<imin(y+h,cy1);j++) for(int i=imax(x,cx0);i<imin(x+w,cx1);i++){ u32 v=m[(j-y)*w+i-x]; if(v) mix(fb+j*W+i,c,v*q/255>256?256:v*q/255); } }
void icon(int id,int cx,int cy,u32 c,float a){ const u32*t=(const u32*)(assets+ICONS)+id*2; mask(assets+t[1],t[0],t[0],cx-(int)t[0]/2,cy-(int)t[0]/2,c,a); }
typedef struct{u32 cp; uint16_t w,h; int16_t ox,oy; u32 off; i32 adv;} Glyph;
static const Glyph*glyph(int f,u32 cp){ const u32*t=(const u32*)(assets+FONTS)+f*2; const Glyph*g=(const Glyph*)(assets+t[0]); for(u32 i=0;i<t[1];i++) if(g[i].cp==cp) return g+i; return g; }
static u32 next(const char**s){ const u8*p=(const u8*)*s; u32 c=*p++; if(c>=0xE0){c=(c&15)<<12|(p[0]&63)<<6|(p[1]&63);p+=2;} else if(c>=0xC0){c=(c&31)<<6|(*p++&63);} *s=(const char*)p; return c; }
int text_w(int f,const char*s){ int x=0; while(*s) x+=glyph(f,next(&s))->adv; return x>>6; }
void text(int f,const char*s,int x,int y,u32 c,float a){ int p=x*64; while(*s){ const Glyph*g=glyph(f,next(&s)); if(g->w) mask(assets+g->off,g->w,g->h,((p+32)>>6)+g->ox,y+g->oy,c,a); p+=g->adv; } }
void text_c(int f,const char*s,int cx,int y,u32 c,float a){ text(f,s,cx-text_w(f,s)/2,y,c,a); }
static float turns(float y,float x){ float ax=x<0?-x:x,ay=y<0?-y:y,m=fmax_(ax,ay); if(m==0) return 0; float z=(ax<ay?ax:ay)/m,s=z*z,t=((-.0464964749f*s+.15931422f)*s-.327622764f)*s*z+z; if(ay>ax) t=1.57079637f-t; if(x<0) t=3.14159274f-t; if(y<0) t=6.28318548f-t; return t/6.28318548f; }
void arc(float cx,float cy,float r,float t,float from,float len,u32 c,float a){
  cx+=dx; cy+=dy; a*=ga; for(int j=imax((int)(cy-r-t)-1,cy0);j<imin((int)(cy+r+t)+2,cy1);j++) for(int i=imax((int)(cx-r-t)-1,cx0);i<imin((int)(cx+r+t)+2,cx1);i++){
    float px=i+.5f-cx,py=j+.5f-cy,q=px*px+py*py; if(q<(r-t-1)*(r-t-1)||q>(r+t+1)*(r+t+1)) continue; float d=fsqrt(q)-r,v=fclamp(t/2+.5f-(d<0?-d:d)); if(v<=0) continue;
    float k=turns(py,px)-from; k-=(int)k; if(k<0) k+=1; if(k>len) continue; mix(fb+j*W+i,c,(u32)(256*a*v*(k/len))); } }
