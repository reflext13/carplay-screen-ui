// Our own head unit app. Screens: Home, Connect (waiting for the iPhone), CarPlay.
#include "gfx.h"
#include "assets.h"
#include "maker.h"
enum{HOME,WAIT,LIVE};
typedef struct{int x,y,w,h,id; float glow;} Btn;
enum{B_CARPLAY=1,B_AUTO,B_MUSIC,B_USB,B_SD,B_SETTINGS,B_MUTE,B_AUDIO,B_SOUND,B_DAY,B_CANCEL,B_HOME};
#define TX 430
static Btn home[]={{24,72,392,436,B_CARPLAY},{TX,218,277,138,B_AUTO},{TX+293,218,277,138,B_MUSIC},{TX,370,180,138,B_USB},{TX+195,370,180,138,B_SD},{TX+390,370,180,138,B_SETTINGS},
  {24,522,244,66,B_MUTE},{268,522,244,66,B_AUDIO},{512,522,244,66,B_SOUND},{756,522,244,66,B_DAY}};
static Btn wait_[]={{402,452,220,64,B_CANCEL}}, live[]={{462,520,100,60,B_HOME}};
static struct{Btn*b;int n;} P[]={{home,10},{wait_,1},{live,1}};
static int page,night=1,attached,down_id,shown,hh=10,mm=24; static float tr=1,toast_t,spin; static const char*toast=""; static char date[40]="";
static volatile int ev[16]; static volatile unsigned ev_w; static unsigned ev_r; static u32*homeb,*from,*to; static int ix0=W,iy0=H,ix1,iy1;
void*memset(void*d,int c,unsigned long n){u8*p=d;while(n--)*p++=c;return d;} void*memcpy(void*d,const void*s,unsigned long n){u8*p=d;const u8*q=s;while(n--)*p++=*q++;return d;}
static void inv(int x,int y,int w,int h){ if(x<ix0)ix0=x; if(y<iy0)iy0=y; if(x+w>ix1)ix1=x+w; if(y+h>iy1)iy1=y+h; }  // this area needs redrawing
static void draw_home(void); static void draw_wait(void); static void draw_live(void); static void (*const D[])(void)={draw_home,draw_wait,draw_live};
static void home_update(int x,int y,int w,int h){                       // keep the stored home screen current, even while it is hidden
  float g[10]; for(int i=0;i<10;i++){ g[i]=home[i].glow; home[i].glow=0; } u32*f=fb; fb=homeb; clip(x,y,w,h); background(); draw_home(); fb=f; for(int i=0;i<10;i++) home[i].glow=g[i]; if(page==HOME) inv(x,y,w,h); }
static void go(int p){ if(p==page) return; clip(0,0,W,H); copy(from,fb); for(int i=0;i<P[p].n;i++) P[p].b[i].glow=0; page=p; tr=0; down_id=0; toast_t=0;
  if(p==HOME) copy(to,homeb); else { u32*f=fb; fb=to; background(); D[p](); fb=f; } }
static void phone_state(int on){ attached=on; home_update(700,20,324,44); home_update(40,446,360,40); if(page==WAIT) inv(0,0,W,H); }
static void say(const char*t){ toast=t; toast_t=2.4f; }
static void on_link(int*m){ if(m[0]==1&&m[1]==LINK_CARPLAY){ ev[ev_w&15]=m[2]; ev_w++; } }     // may run on another thread: only queue it
static void open_carplay(void){ shown=1; if(page==WAIT) inv(262,92,500,452); link_show(LINK_CARPLAY); }
static void event(int c){
  if(c==ST_ATTACHED){ phone_state(1); if(page==WAIT&&!shown) open_carplay(); }
  else if(c==ST_VIDEO){ if(shown) go(LIVE); }
  else if(c==ST_REMOVED){ shown=0; phone_state(0); if(page!=HOME){ go(HOME); say("iPhone disconnected"); } }
  else if((c==ST_HOME_A||c==ST_HOME_B||c==ST_HOME_C)&&page==LIVE){ link_sound_only(LINK_CARPLAY); shown=0; go(HOME); } }
static void tap(int id){ switch(id){
  case B_CARPLAY: go(WAIT); if(attached&&!shown) open_carplay(); break;
  case B_CANCEL: if(shown){ link_stop(LINK_CARPLAY); shown=0; } go(HOME); break;
  case B_HOME: link_sound_only(LINK_CARPLAY); shown=0; go(HOME); break;
  case B_DAY: night=!night; carplay_night(night); home_update(756,522,244,66); say(night?"Night mode on":"Day mode on"); break;
  default: say("Not built yet in this prototype"); } }
void app_init(u32*screen,u32*mem){ fb=screen; bg=mem; homeb=mem+W*H; from=homeb+W*H; to=from+W*H; u32*f=fb; fb=bg; clip(0,0,W,H); background_make(); fb=f; home_update(0,0,W,H); link_open(on_link); link_video(W,H,0); link_screen(W,H); link_fps(33);
  link_name("Nissan Note"); link_chip_bus("/dev/twi2"); link_icon_label("Home"); link_car_name("Nissan"); link_start(LINK_CARPLAY); carplay_night(night); }
void app_clock(int h,int m,const char*d){ hh=h; mm=m; int i=0; while(d[i]&&i<39){date[i]=d[i];i++;} date[i]=0; home_update(430,72,570,132); }
static int hit(int x,int y){ for(int i=0;i<P[page].n;i++){ Btn*b=P[page].b+i; if(x>=b->x&&x<b->x+b->w&&y>=b->y&&y<b->y+b->h) return b->id; } return 0; }
void app_touch(int x,int y,int down){ int id=hit(x,y); if(tr<1){ if(!down) down_id=0; return; }
  if(down){ if(!down_id) down_id=id?id:-1; else if(id!=down_id) down_id=-1; } else { int d=down_id; down_id=0; if(d>0&&id==d) tap(d); } }
static float glow(int p,int id){ for(int i=0;i<P[p].n;i++) if(P[p].b[i].id==id) return P[p].b[i].glow; return 0; }
static void glass(int x,int y,int w,int h,int r,float g){ rrect(x,y,w,h,r,0x0A0B0E,.64f,.64f); rrect(x,y,w,h,r,WHITE,.11f,.03f); if(g>0) rrect(x,y,w,h,r,RED,.10f*g,.60f*g); frame(x,y,w,h,r,1.3f,WHITE,.20f+.3f*g,.06f); }
static void tile(int k,int ic,const char*t){ Btn*b=home+k; float g=b->glow; glass(b->x,b->y,b->w,b->h,20,g); rrect(b->x+18,b->y+18,56,56,28,WHITE,.17f,.05f); frame(b->x+18,b->y+18,56,56,28,1.2f,WHITE,.34f,.06f); icon(ic,b->x+46,b->y+46,INK,1); text(F_M,t,b->x+20,b->y+116,INK,1); }
static void cell(int k,int ic,const char*t,u32 c){ Btn*b=home+k; float g=b->glow; if(g>0) rrect(b->x+8,b->y+5,b->w-16,b->h-10,14,RED,.25f*g,.85f*g); icon(ic,b->x+b->w/2,b->y+22,c,1); text_c(F_S,t,b->x+b->w/2,b->y+56,g>.5f?INK:0xB0B7C0,1); }
static void clock_text(char*s){ s[0]='0'+hh/10; s[1]='0'+hh%10; s[2]=':'; s[3]='0'+mm/10; s[4]='0'+mm%10; s[5]=0; }
static void bar(void){ text(F_M,"NISSAN NOTE",30,44,INK,1); const char*s=attached?"iPhone connected":"No phone connected"; int w=text_w(F_S,s); text(F_S,s,994-w,42,MUTED,1); rrect(994-w-20,31,8,8,4,attached?0x2EC470:0x5C636C,1,1); }
static void draw_home(void){
  bar(); float g=glow(HOME,B_CARPLAY); image(IMG_HERO,IMG_HERO_W,IMG_HERO_H,24,72,24,1+.25f*g);
  frame(108,114,224,224,112,1.2f,WHITE,.10f,.10f); frame(128,134,184,184,92,1.2f,WHITE,.16f,.16f); rrect(148,154,144,144,72,WHITE,.22f+.15f*g,.05f); frame(148,154,144,144,72,1.4f,WHITE,.55f,.08f);
  icon(IC_CARPLAY,220,226,INK,1); text(F_L,"Apple CarPlay",54,434,INK,1); text(F_M,attached?"Tap to open":"Connect your iPhone",54,472,0xC3B4BA,1); frame(24,72,392,436,24,1.3f,WHITE,.30f+.25f*g,.07f);
  char c[6]; clock_text(c); glass(TX,72,570,132,22,0); text(F_XL,c,TX+26,168,INK,1); int w=text_w(F_M,date); text(F_M,date,TX+544-w,148,MUTED,1);
  tile(1,IC_AUTO,"Android Auto"); tile(2,IC_MUSIC,"Music"); tile(3,IC_USB,"USB"); tile(4,IC_SD,"SD card"); tile(5,IC_GEAR,"Settings");
  glass(24,522,976,66,18,0); cell(6,IC_MUTE,"Mute",INK); cell(7,IC_SPEAKER,"Audio out",INK); cell(8,IC_SOUND,"Sound",INK); cell(9,night?IC_NIGHT:IC_DAY,night?"Night":"Day",night?INK:0xFFC46B); }
static void draw_wait(void){ bar(); glass(262,92,500,452,30,0); arc(512,232,86,5,spin,.72f,HOT,1); frame(434,154,156,156,78,1.2f,WHITE,.22f,.05f); icon(shown?IC_CARPLAY:IC_PLUG,512,232,INK,1);
  text_c(F_L,shown?"Starting CarPlay":"Connect your iPhone",512,372,INK,1); text_c(F_S,shown?"This takes a few seconds":"Plug it in with a USB cable",512,408,MUTED,1);
  float g=glow(WAIT,B_CANCEL); rrect(402,452,220,64,32,WHITE,.16f,.06f); if(g>0) rrect(402,452,220,64,32,RED,.4f*g,.9f*g); frame(402,452,220,64,32,1.3f,WHITE,.36f,.08f); text_c(F_M,"Cancel",512,492,INK,1); }
static void draw_live(void){ rrect(-90,-90,W+180,H+180,0,0,1,1); text_c(F_L,"CarPlay is running",512,280,INK,.9f); text_c(F_S,"The iPhone picture replaces this on the real display",512,320,MUTED,1); float g=glow(LIVE,B_HOME); rrect(462,520,100,60,30,WHITE,.16f+.3f*g,.06f+.3f*g); icon(IC_HOME,512,550,INK,1); }
static int step(float*v,float to,float k){ float d=to-*v; if(d==0) return 0; if((d<0?-d:d)<.01f) *v=to; else *v+=d*(k>1?1:k); return 1; }
// Advance by dt seconds and redraw only what changed. Returns the number of pixels redrawn.
int app_frame(float dt){
  while(ev_r!=ev_w){ event(ev[ev_r&15]); ev_r++; }
  if(tr<1){ tr+=dt/.24f; if(tr>=1){ tr=1; inv(0,0,W,H); } else { float e=1-(1-tr)*(1-tr); blend(from,to,(u32)(256*e)); return W*H; } }
  int busy=0; for(int i=0;i<P[page].n;i++){ Btn*b=P[page].b+i; float t=down_id==b->id; if(step(&b->glow,t,dt*(t?26:9))) inv(b->x,b->y,b->w,b->h); if(b->glow>0) busy=1; }
  if(toast_t>0){ float o=toast_t; toast_t-=dt; if(o>2.1f||toast_t<.35f) inv(306,8,412,54); }
  if(page==WAIT){ spin+=dt*.9f; if(spin>=1) spin-=1; inv(418,138,188,188); }
  if(ix1<=ix0) return 0;
  clip(ix0-3,iy0-3,ix1-ix0+6,iy1-iy0+6); ix0=W; iy0=H; ix1=iy1=0; if(page==HOME&&!busy) copy(fb,homeb); else { background(); D[page](); }
  if(toast_t>0){ float a=toast_t>2.1f?(2.4f-toast_t)/.3f:toast_t<.3f?toast_t/.3f:1; ga=a; rrect(312,13,400,44,22,0x14161B,.96f,.96f); frame(312,13,400,44,22,1.2f,WHITE,.35f,.10f); text_c(F_S,toast,512,41,INK,1); ga=1; }
  return (cx1-cx0)*(cy1-cy0); }
int app_page(void){ return page; }
void app_redraw(void){ if(page==HOME) home_update(0,0,W,H); inv(0,0,W,H); }
