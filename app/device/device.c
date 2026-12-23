// Runs our app on the real display, beside the maker's program (init.axf, OS F133-20220107), which stays in charge of
// start-up, sound, Bluetooth and the camera. We take over its screen output and touch input, and give both back
// whenever a camera view is open. Nothing here writes to storage.
#include "../maker.h"
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long u64;
enum{W=1024,H=600};
#define SCREEN ((u32*)0x43400000UL)          // our 32-bit picture, followed by the app's four stored pictures (12 MB, reserved from the OS)
extern int cx0,cy0,cx1,cy1; void app_init(u32*,u32*); void app_clock(int,int,const char*); void app_touch(int,int,int); int app_frame(float); int app_page(void); void app_redraw(void);
#define V64(a) (*(volatile u64*)(a##UL))
#define V32(a) (*(volatile u32*)(a##UL))
#define tick_ms        FN(0xe91a0d16UL,u32,void)
#define sleep_ticks    FN(0xe9181010UL,void,int)
#define thread_new     FN(0xe9180fa0UL,int,void(*)(void*),void*,u32,int)
#define double_buffer  FN(0xe91b1386UL,int,void)
#define wait_refresh   FN(0xe91a0a84UL,void,void)
#define swap_buffers   FN(0xe91a09fcUL,void,void)
#define touch_swap     FN(0xe91b4398UL,int,void)
#define touch_flip_x   FN(0xe91b43acUL,int,void)
#define touch_flip_y   FN(0xe91b43c0UL,int,void)
#define local_time     FN(0xe91a145cUL,void,u16*)
#define video_layer    FN(0xe918f97eUL,void,int,int)
#define menu_layer     FN(0xe91a0ab8UL,void,int)
#define link_touch     FN(0xe9219ef6UL,void,int,int,int,int)
#define CAMERA   V64(0xe931d8b8)              // set only while a camera view is open
#define FRAMEBUF V64(0xe931e3c8)
#define STRIDE   V32(0xe931e174)
#define BITS     V32(0xe931e3d0)
extern void maker_present(u64,u64,u64,u64,u64,u64,u64); extern char present_entry[],touch_entry[];
volatile int ours,started; static u64 last[7]; static volatile int have_last;
static struct{short x,y,down;}q[32]; static volatile u32 qr,qw;
// called in place of the maker's "show this picture"; returns 1 when we have dealt with it
int on_present(u64*a){
  if(!started){ started=1; extern void app_thread(void*); if(thread_new(app_thread,0,0x8000,5)<=0) started=-1; return 0; }
  if(!ours||CAMERA) return 0;
  for(int i=0;i<7;i++) last[i]=a[i];
  have_last=1; return 1; }
int on_touch(int type,int*xs,int*ys){
  if(!ours||CAMERA) return 0;
  static int lx,ly; if(type!=0){ int x=xs[0],y=ys[0]; if(!touch_swap()){ int t=x; x=y; y=t; } 
    if(x>=0&&x<W&&y>=0&&y<H){ if(touch_flip_x()) x=W-x; if(touch_flip_y()) y=H-y; lx=x; ly=y; } }
  if(qw-qr<32){ q[qw&31].x=lx; q[qw&31].y=ly; q[qw&31].down=type!=0; __sync_synchronize(); qw++; } return 1; }
static void clean(u64 a,u64 n){ for(u64 e=a+n,p=a&~63UL;p<e;p+=64){ register u64 r asm("a0")=p; asm volatile(".word 0x0255000b"::"r"(r):"memory"); } asm volatile(".word 0x0180000b":::"memory"); } // th.dcache.cva a0 per line, then th.sync
static void show(int x0,int y0,int x1,int y1){
  u64 fb=FRAMEBUF; u32 st=STRIDE,b=BITS; if(!fb||(b!=24&&b!=32)||st<W*b/8) return; int dbl=double_buffer(); if(!dbl) wait_refresh();
  for(int y=y0;y<y1;y++){ u32*s=SCREEN+y*W+x0; u8*d=(u8*)fb+(u64)y*st+x0*(b/8),*d0=d; int n=x1-x0;
    if(b==32) for(;n;n--){ *(u32*)d=*s++|0xff000000; d+=4; }
    else { for(;n&&((u64)d&3);n--){ u32 c=*s++; d[0]=c; d[1]=c>>8; d[2]=c>>16; d+=3; }
      for(;n>=4;n-=4){ u32 p=s[0]&0xffffff,r=s[1]&0xffffff,g=s[2]&0xffffff,h=s[3]; u32*o=(u32*)d; o[0]=p|r<<24; o[1]=r>>8|g<<16; o[2]=g>>16|h<<8; d+=12; s+=4; }
      for(;n;n--){ u32 c=*s++; d[0]=c; d[1]=c>>8; d[2]=c>>16; d+=3; } }
    clean((u64)d0,d-d0); }
  if(dbl) swap_buffers(); }
static const char*const DAY[]={"Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"},*const MON[]={"January","February","March","April","May","June","July","August","September","October","November","December"};
static void clock_now(int force){ static int was=-1; u16 t[8]={0}; local_time(t); int m=t[4]*60+t[5]; if(m==was&&!force) return; was=m; char s[40]; int n=0;
  if(t[0]>2000&&t[1]>=1&&t[1]<=12&&t[3]<32){ static const char k[]={0,3,2,5,0,3,5,1,4,6,2,4}; int y=t[0]-(t[1]<3); for(const char*p=DAY[(y+y/4-y/100+y/400+k[t[1]-1]+t[3])%7];*p;) s[n++]=*p++; s[n++]=' '; if(t[3]>9) s[n++]='0'+t[3]/10%10; s[n++]='0'+t[3]%10; s[n++]=' '; for(const char*p=MON[t[1]-1];*p;) s[n++]=*p++; }
  s[n]=0; app_clock(t[4]%24,t[5]%60,s); }
void app_thread(void*_){ (void)_; u32 t0=tick_ms(); while(tick_ms()-t0<1500) sleep_ticks(5);        // let the maker's own start-up finish
  app_init(SCREEN,SCREEN+W*H); clock_now(1); app_frame(.01f); u32 then=tick_ms(),sec=then; int live=0;
  for(;;){ 
    if(CAMERA){ if(ours){ ours=0; if(live){ menu_layer(0); } if(have_last) maker_present(last[0],last[1],last[2],last[3],last[4],last[5],last[6]); } sleep_ticks(5); then=tick_ms(); continue; }
    if(!ours){ ours=1; qr=qw; app_redraw(); if(live) menu_layer(1); }
    while(qr!=qw){ int x=q[qr&31].x,y=q[qr&31].y,d=q[qr&31].down; qr++; if(live) link_touch(LINK_CARPLAY,d,x,y); else app_touch(x,y,d); }
    u32 now=tick_ms(); float dt=(now-then)/1000.f; then=now; if(dt>.1f) dt=.1f; if(now-sec>=1000){ sec=now; clock_now(0); }
    int n=app_frame(dt); int v=app_page()==2; 
    if(n&&!CAMERA){ if(n==W*H) show(0,0,W,H); else show(cx0,cy0,cx1,cy1); }
    if(v!=live){ live=v; video_layer(LINK_CARPLAY,v); menu_layer(v); }
    sleep_ticks(n?1:2); } }
// Called by the OS just before it opens a program; when that program is the maker's menu, hook its two functions.
static int put(u64 at,const u16*want,char*to){ volatile u16*p=(volatile u16*)at; for(int i=0;i<4;i++) if(p[i]!=want[i]) return 0;
  u32 a=(u32)(u64)to,hi=(a+0x800)&0xfffff000,i0=hi|0x337,i1=(a-hi)<<20|0x30067; p[0]=i0; p[1]=i0>>16; p[2]=i1; p[3]=i1>>16; return 1; }
int hooks;
void on_open(u64 entry){ extern const u16 present_was[],touch_was[]; if(entry!=0xe9180b58UL||hooks) return;
  volatile u16*t=(volatile u16*)0xe918b08aUL; for(int i=0;i<4;i++) if(t[i]!=touch_was[i]) return;       // unknown version: leave the maker's menu alone
  if(!put(0xe91a0d4cUL,present_was,present_entry)) return; 
  hooks=put(0xe918b08aUL,touch_was,touch_entry); clean(0xe91a0d4cUL,8); clean(0xe918b08aUL,8); asm volatile(".word 0x0180000b; .word 0x0000100f"); }
