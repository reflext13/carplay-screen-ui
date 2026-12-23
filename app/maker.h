// The maker's own link library, called at its fixed addresses inside init.axf (OS F133-20220107). See analysis/CARPLAY-INTERFACE.md
#pragma once
enum{LINK_CARPLAY=1};
#define FN(addr,ret,...) ((ret(*)(__VA_ARGS__))addr)
#define link_open        FN(0xe9219c7cUL,void,void(*)(int*))   // give it our status callback
#define link_video       FN(0xe9219c94UL,void,int,int,int)     // width, height, rotation
#define link_screen      FN(0xe9219cdaUL,void,int,int)
#define link_fps         FN(0xe9219cfcUL,void,int)
#define link_name        FN(0xe921a22aUL,void,const char*)
#define link_chip_bus    FN(0xe921a2d8UL,void,const char*)
#define link_icon_label  FN(0xe921a2f4UL,void,const char*)
#define link_car_name    FN(0xe921a310UL,void,const char*)
#define link_start       FN(0xe9219d06UL,void,int)             // load the module and begin watching the USB port
#define link_show        FN(0xe9219d4eUL,void,int)             // module command 2: start CarPlay on screen
#define link_sound_only  FN(0xe9219dbeUL,void,int)             // module command 19: leave the screen, keep the music
#define link_stop        FN(0xe9219deaUL,void,int)             // module command 3
#define carplay_night    FN(0xe9221beeUL,void,int)             // module command 21
enum{ST_ATTACHED=2,ST_REMOVED=8,ST_VIDEO=6,ST_HOME_A=10,ST_HOME_B=24,ST_HOME_C=22}; // status codes after the library translates them
