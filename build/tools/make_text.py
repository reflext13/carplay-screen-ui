"""usage: make_text.py OUTDIR - tidies the English wording. Only the English column changes; keys and other languages stay as they are."""
import sys,os,glob
L=os.path.dirname(os.path.abspath(__file__))+'/../../analysis/rootfs/apps/Language/'
FIX={'BT':'Bluetooth','Call Miss':'Missed','Call In':'Received','Dail Out':'Dialled','Record':'Recents','PhoneBook':'Contacts','BT Setup':'Bluetooth','No Support song':'Unknown title','No Support Artist':'Unknown artist','No Support album':'Unknown album','No Support Song':'Unknown title','No Support Album':'Unknown album','Strange number':'Unknown number','Unconnect':'Disconnect','sync contacts':'Sync contacts','Not abailable when Carplay is connected':'Not available while CarPlay is connected','Not abailable when Android AUTO is connected':'Not available while Android Auto is connected','Pin Code:':'PIN code:',
'Pre':'Previous','Random play':'Shuffle','Sequential play':'In order','Repeat OFF':'Repeat off','Repeat All':'Repeat all','Repeat 1':'Repeat one','Video Viewing Is Not Available While Driving':'Video is not available while driving','Video viewing is not available While Driving':'Video is not available while driving','enlarge':'Zoom in','narrow':'Zoom out','rotate':'Rotate','return':'Back',
'determine':'OK','cancel':'Cancel','RearCamera':'Rear camera','Audio Output':'Audio output','AUDIO':'Audio','FM Transmiter':'FM transmitter','FM Transmiter:':'FM transmitter:','WallPaper':'Wallpaper','Background':'Wallpaper','iphone':'iPhone','android':'Android','Adnroid Mirror':'Android mirror','apple mirror':'Apple mirror','CarRecorder':'Dash cam','driving recorder':'Dash cam','PhoneLink':'Phone link','PHONELINK':'Phone link','Local speaker':'Built-in speaker','Do you want to switch local speakers?':'Switch to the built-in speaker?','Do you want to switch to AUX?':'Switch to AUX?','Do you want to switch to the original car Bluetooth?':"Switch to the car's own Bluetooth?",'Do you want to switch to FM transmission?':'Switch to FM transmission?',
'Basic Setup':'General','Factory Set':'Factory','Sound Setup':'Sound','Display settings':'Display','System Info':'System info','Restore Factory':'Factory reset','Reverse Mute':'Mute in reverse','Touch Calibration':'Touch calibration','Driveing Ban Video':'Block video while driving','ScreenSave':'Screensaver','Time Setup':'Time','Equipment':'Device','YES':'Yes','NO':'No','Firmware Version':'Firmware version','App Version':'App version',
'2.Turn on Wife & Bluetooth in your phone':'2.Turn on Wi-Fi & Bluetooth on your phone','1.Turn on Wifi & Bluetooth in your phone':'1.Turn on Wi-Fi & Bluetooth on your phone','4.Wait for 5s & it will switch to Android auto interface automatically.':'4.Android Auto opens automatically after about 5 seconds.','3.Wait for 5s & it will switch to CarPlay interface automatically.':'3.CarPlay opens automatically after about 5 seconds.',
'Is upgrading, can not quit':'Updating, please wait','Open navigation failure':'Could not open navigation','Unsupported File':'Unsupported file'}
if __name__=='__main__':
    out=sys.argv[1]+'/Language/'; os.makedirs(out,exist_ok=True); n=0
    for f in sorted(glob.glob(L+'*.txt')):
        b=open(f,'rb').read(); rows=b[2:].decode('utf-16le').split('\r\n'); assert b[:2]==b'\xff\xfe'; hit=0
        for i,r in enumerate(rows):
            c=r.split('\t')
            if r.startswith('{') and len(c)>3 and c[2] in FIX: c[2]=FIX[c[2]]; rows[i]='\t'.join(c); hit+=1
        if hit: open(out+os.path.basename(f),'wb').write(b[:2]+'\r\n'.join(rows).encode('utf-16le')); n+=hit
    print('wording fixed',n)
