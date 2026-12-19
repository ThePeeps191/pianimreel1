import os,sys,math,functools
import numpy as np,cv2 as c
from PIL import Image,ImageDraw,ImageFont
from math import pi,sin,cos,exp,log,sqrt
from pathlib import Path
c.setNumThreads(1)
base=Path(__file__).resolve().parent
W,H=1080,1920
cx=523
A,B=664,1296
R=285
RA=430
b=.428
a=1-b
TAU=2*pi
speed=[pi,22/7]
first_zoom=60
last_zoom=15000
gold=(255,220,145)
cream=(255,247,229)
white=(255,254,248)
red=(255,74,65)
font=os.environ.get('REEL_FONT','/System/Library/Fonts/Supplemental/Baskerville.ttc')
import matplotlib
stix=matplotlib.get_data_path()+'/fonts/ttf/STIXGeneral'
def smooth(v):
    v=max(0,min(1,v))
    return v*v*(3-2*v)
def s(x,y,t):return smooth((t-x)/(y-x))
def step(x,y,t):
    v=max(0,min(1,(t-x)/(y-x)))
    return v*v*v*(10+v*(6*v-15))
def lerp(x,y,k):return x+(y-x)*k
def band(t,x,y,u,v):return s(x,y,t)*(1-s(u,v,t))
def pt(x,y):return (int(round(x*16)),int(round(y*16)))
@functools.lru_cache(None)
def lettering(text,sz,style):
    z=3
    parts=[]
    for ch in text:
        mat=ch=='π' or ch in ('A','B') and style=='math'
        face=ImageFont.truetype(stix+'Italic.ttf' if mat else font,int(sz*z*(1.12 if ch=='π' else 1)),index=0)
        if parts and parts[-1][2]==mat:
            parts[-1][0]+=ch
        else:parts.append([ch,face,mat])
    w=round(sum(f.getlength(q) for q,f,_ in parts)+sz*z*1.2)
    h=int(sz*z*2)
    m=Image.new('L',(w,h))
    d=ImageDraw.Draw(m)
    x=.6*sz*z
    for q,f,_ in parts:
        d.text((x,h*.64),q,255,anchor='ls',font=f,stroke_width=1 if sz<70 else 0)
        x+=f.getlength(q)+(.062*sz*z if mat else 0)
    m=m.crop(m.getbbox())
    u=np.asarray(m.resize((round(m.width/z),round(m.height/z)),Image.Resampling.LANCZOS))
    return c.copyMakeBorder(u,35,35,40,40,c.BORDER_CONSTANT)
def paste(im,m,x,y,col,opacity=1):
    if opacity<=.003:return
    h,w=m.shape
    x=int(round(x-w/2));y=int(round(y-h/2))
    x1=max(0,x);y1=max(0,y);x2=min(x+w,W);y2=min(y+h,H)
    if x2<=x1 or y2<=y1:return
    reg=im[y1:y2,x1:x2]
    alpha=m[y1-y:y2-y,x1-x:x2-x].astype('float32')[:,:,None]*(opacity/255)
    reg[:]=reg*(1-alpha)+np.array(col,'float32')*alpha+.5
def txt(im,st,x,y,sz,col=cream,opacity=1,style='regular',halo=False):
    if opacity<=.003:return
    m=lettering(st,sz,style)
    if halo:
        bg=c.GaussianBlur(c.dilate(m,np.ones((19,19),np.uint8)),(29,29),7)
        paste(im,bg,x,y,(4,3,3),opacity*.97)
    paste(im,m,x,y,col,opacity)
def seg(im,p,q,color,wd=2):
    c.line(im,pt(*p),pt(*q),color,wd,c.LINE_AA,4)
def circle(im,p,r,col,wd=-1):
    c.circle(im,pt(*p),round(r*16),col,wd,c.LINE_AA,4)
@functools.lru_cache(256)
def gblob(rad):
    w=rad*3
    y,x=np.mgrid[-w:w+1,-w:w+1].astype(np.float32)
    return np.round(255*np.exp(-(x*x+y*y)/(2*rad*rad))).astype('uint8')
def light(im,p,rad,col,intensity):
    x,y=map(round,p)
    rad=round(rad)
    m=gblob(rad)
    l=max(0,x-rad*3);r=min(W,x+rad*3+1);u=max(0,y-rad*3);d=min(H,y+rad*3+1)
    if r<=l or d<=u:return
    patch=m[u-y+rad*3:d-y+rad*3,l-x+rad*3:r-x+rad*3]
    reg=im[u:d,l:r]
    c.add(reg,np.uint8(patch[:,:,None].astype('float32')*(np.array(col,'float32')*(intensity/255))),dst=reg)
def xy(n,i,x0,y0,r):
    th=-TAU*n
    h=x0+r*a*sin(th),y0-r*a*cos(th)
    tip=h[0]+r*b*sin(th*speed[i]),h[1]-r*b*cos(th*speed[i])
    return h,tip
def colors():
    stops=np.array([[0,0,0,0],[15,25,11,3],[65,96,46,9],[127,174,96,23],[194,236,161,52],[228,255,199,93],[255,255,226,155]])
    return np.stack([np.interp(np.arange(256),stops[:,0],v) for v in stops.T[1:]],axis=1).round().astype('uint8').reshape(256,1,3)
lut=colors()
def trace(mask,i,n,x0,y0,r,w,subset=False):
    # Subdivide to hold curve error below a fraction of a pixel, culling far segments on push-ins.
    steps=max(600,round(465*sqrt(r/430)))
    if r<1900:
        v=np.arange(0,n,1/steps)
    else:
        # y falls away from the pole quadratically in the angular separation
        margin=min(.5,math.acos(max(-1,1-(H+50)/(r*a)))/TAU+.004)
        v=np.arange(-margin,margin,1/steps)[None,:]+np.arange(0,math.ceil(n)+1)[:,None]
        v=v.ravel()
        v=v[(v>=0)&(v<n)]
        v=np.concatenate(([0],v))
    t=np.append(v,n)*(-TAU)
    f=t*speed[i]
    px=x0+r*(a*np.sin(t)+b*np.sin(f))
    py=y0-r*(a*np.cos(t)+b*np.cos(f))
    pts=np.column_stack((px,py))
    # Only send continuous visible runs to OpenCV
    inside=(px>-40)&(px<W+40)&(py>-40)&(py<H+40)
    ok=inside[1:]|inside[:-1]
    if r>=1900:ok&=np.abs(np.diff(t))<.025
    if subset:
        k=-t[:-1]/TAU
        ok &= ((k<7)|((k>=28)&(k<35))|((k>=56)&(k<63))|((k>=84)&(k<91))|(k>=106))
    ind=np.where(np.diff(np.r_[False,ok,False]))[0]
    chunks=[np.int32(np.rint(pts[l:h+1]*32)) for l,h in zip(ind[::2],ind[1::2])]
    if not chunks:return
    raw=np.zeros_like(mask)
    low=max(1,int(w))
    c.polylines(raw,chunks,False,255,low,c.LINE_AA,4)
    if w>1 and w-low>0.001:
        alt=np.zeros_like(mask)
        c.polylines(alt,chunks,False,255,low+1,c.LINE_AA,4)
        c.addWeighted(raw,1-(w-low),alt,w-low,0,dst=raw)
    if w<1:raw=c.convertScaleAbs(raw,alpha=w)
    c.resize(raw,(W,H//2 if mask.shape[0]==H else mask.shape[0]//2),dst=mask[:mask.shape[0]//2,:W],interpolation=c.INTER_AREA)
def cropfade(im,top,bottom,margin):
    y=np.arange(im.shape[0])
    coeff=np.clip(np.minimum((y-top)/margin,(bottom-y)/margin),0,1)
    coeff=coeff*coeff*(3-2*coeff)
    im[:max(0,int(top)+1)]=0
    if bottom<im.shape[0]:im[max(0,math.ceil(bottom)):]=0
    ix=(coeff>0)&(coeff<1)
    im[ix]=(im[ix]*coeff[ix,None,None]).round().astype('uint8')
def draw(i,n,y,r,zoom,stack,t,opacity=1):
    # Keep the pole centered through the change of scale.
    fs=s(1,23,zoom)
    # Center the actual endpoint separation at each scale. Both diagrams
    # share the same x origin to keep the two returns directly comparable.
    turns=7 if stack else 113
    miss=TAU*(round(turns*pi)-turns*pi)
    poleX=cx-.5*r*b*sin(miss)*(zoom-1)
    poleY=y-r*(1-s(0,1.65,log(zoom)))
    rr=r*zoom
    center=(poleX,poleY+rr)
    home=(poleX,poleY)
    joint,tip=xy(n,i,*center,rr)
    top,btm=(y-316,y+316) if stack else (min(315,y-r-120),1510-108*s(1,2,zoom))
    if stack and y>2220:return np.zeros((H,W,3),'uint8')
    mask=np.zeros((H*2,W*2),np.uint8)
    dens=s(10,48,n)
    wd=lerp(3.5,1.02,dens)+fs*(2.8+dens)
    if not stack:wd+=s(5,43,zoom)*1.3
    trace(mask,i,n,*center,rr,wd)
    ink=mask[:H,:W].copy()
    emph=s(11,40,n)*(1-s(1,6,zoom))
    if emph>0:
        trace(mask,i,n,*center,rr,2.1,True)
        ink=c.addWeighted(ink,1-emph*.89,mask[:H,:W],.89*emph,0)
    small=c.resize(ink,(W//4,H//4),interpolation=c.INTER_AREA)
    gl=c.GaussianBlur(small,(0,0),1.65)
    gl2=c.GaussianBlur(small,(0,0),6)
    m=c.addWeighted(gl,.52,gl2,.23,0)
    glow=c.resize(m,(W,H))
    img=c.applyColorMap(c.add(ink,glow),lut)
    # Integrate light along the recent path instead of flashing a single point at speed.
    fast=band(n,8,20,103,112.55)
    if fast>0:
        duration=.96*fast+.023
        tpath=np.linspace(n-duration,n,721)*(-TAU)
        pts=np.stack([poleX+rr*(a*np.sin(tpath)+b*np.sin(tpath*speed[i])),
            center[1]-rr*(a*np.cos(tpath)+b*np.cos(tpath*speed[i]))],axis=-1)
        pts=np.rint(pts*16).astype('int32')
        lead=np.zeros((H,W),'uint8')
        for j in range(24):
            c.polylines(lead,[pts[30*j:30*j+31]],False,int(243*fast*((j+1)/24)**1.5),2,c.LINE_AA,4)
        dim=c.resize(lead,(W//4,H//4),interpolation=c.INTER_AREA)
        halo=c.resize(c.GaussianBlur(dim,(0,0),1.7),(W,H))
        glint=c.addWeighted(lead,.84,halo,2.24,0)
        c.add(img,c.applyColorMap(glint,lut),dst=img)
    # The ivory mechanism
    armOpacity=1-.92*s(1.5,11,velocity(n))*(1-fs)
    if not stack:armOpacity*=1-.73*s(35,200,zoom)
    armcol=(248,236,217)
    old=img.copy() if armOpacity<.999 else None
    seg(img,center,joint,armcol,2)
    seg(img,joint,tip,armcol,2+round(fs*1.5))
    for q in (center,joint):
        if -20<q[0]<W+20 and -20<q[1]<H+20:
            circle(img,q,6,armcol)
            circle(img,q,3,(32,24,16))
    if old is not None:c.addWeighted(img,armOpacity,old,1-armOpacity,0,dst=img)
    # Home marker, luminous pen and impact ring.
    impact=t-7.5 if i==1 else -1
    pulse=sin(TAU*1.6*t)*.08
    radius=10+12*fs
    if -50<poleY<H+50:
        light(img,home,26+19*fs,(255,30,9),.34+pulse)
        circle(img,home,radius+3,(44,6,3))
        circle(img,home,radius,red)
        circle(img,home,radius*.46,(255,145,114))
    pen=1-.89*band(n,9,18,105,111)
    if -95<tip[0]<W+95 and -95<tip[1]<H+95:
        if pen<1:dry=img.copy()
        light(img,tip,22+fs*22,(255,151,23),.41)
        light(img,tip,10+fs*6,(255,203,69),.72)
        circle(img,tip,8.6+fs*10,gold)
        circle(img,tip,5.5+fs*7,white)
        if pen<1:c.addWeighted(img,pen,dry,1-pen,0,dst=img)
    if 0<=impact<.92:
        over=img.copy()
        circle(over,home,24+105*(1-(1-impact/.92)**2),gold,2)
        c.addWeighted(over,(1-impact/.92)**1.4,img,1-(1-impact/.92)**1.4,0,dst=img)
        light(img,tip,68,(255,187,64),.68*(1-impact/.92)**3)
    cropfade(img,top,btm,27+89*fs if stack else 110)
    if opacity<1:img=c.convertScaleAbs(img,alpha=opacity)
    return img
def velocity(n):return 20*band(n,8,25,99,112)
def opening(t):
    # Integrate constant rotation into a power-law ease, then approach in macro.
    if t<3.8:return 2.27+t*1.10
    if t<5.15:
        return 6.9989-.5489*(1-(t-3.8)/1.35)**2.705
    return 6.9989+.0011*s(5.15,7.5,t)
def finalturn(t):
    # Smooth acceleration, symmetric deceleration.
    if t<19:
        return 7+105.985*step(11.75,19,t)
    z=exp(log(24)*s(18.84,20.55,t))
    return 113-.015*(1-s(19,20.42,t))/z
def label(im,txt1,txt2,t,x0,x1,x2,x3):
    k=band(t,x0,x1,x2,x3)
    txt(im,txt1,cx,215+8*(1-k),110 if len(txt1)<16 else 99,gold,k)
    if txt2:txt(im,txt2,cx,298+6*(1-k),56,cream,k)
def frame(t):
    if t>=29:t=t-30
    im=np.zeros((H,W,3),'uint8')
    if t>=27.65:
        k=step(27.65,29,t)
        y=lerp(943,A,k)
        r=lerp(RA,R,k)
        blend=s(28.1,28.98,t)
        im=draw(0,113,y,r,1,False,t,1-blend)
        im=c.add(im,draw(0,opening(t-30),y,r,1,False,t,blend))
        im=c.add(im,draw(1,opening(t-30),lerp(2180,B,k),R,1,True,t,blend))
        for i,y in enumerate([A,B]):
            txt(im,'AB'[i],122,y,84,cream,blend,'math',True)
        label(im,'Which one is π?','The other is 22/7.',t,28.26,28.96,33.1,33.59)
    elif t<12.55:
        n=opening(t)
        push=s(3.96,5.24,t)*(1-s(9.56,10.94,t))
        zoom=exp(log(first_zoom)*push)
        k=step(10.92,12.48,t)
        if t>11.75:n=finalturn(t)
        for i in [1,0]:
            if i==1 and k>=.99:continue
            y=B+k*683 if i else lerp(A,943,k)
            r=R if i else lerp(R,RA,k)
            im=c.add(im,draw(i,n,y,r,zoom,i==1 or k==0,t,1-k if i else 1))
        label(im,'Which one is π?','The other is 22/7.',t,-1.74,-1.04,3.1,3.59)
        label(im,'After 7 turns','Watch the red dots.',t,3.56,4,7.61,7.99)
        label(im,'Only 22/7 closes.','',t,7.95,8.31,10.86,11.37)
        for i,y in enumerate([A,B]):
            alpha=1-s(10.84,11.32,t)
            reveal=s(7.87,8.33,t)
            txt(im,'AB'[i],122,y+104*push,84,cream,(1-reveal)*alpha,'math',True)
            txt(im,['π','22/7'][i],127,y+104*push,102 if i==0 else 71,gold,reveal*alpha,'math',True)
    else:
        n=finalturn(t)
        z=exp(log(24)*s(18.84,20.55,t)+log(last_zoom/24)*step(20.92,22.68,t)-log(last_zoom)*step(24.86,26.86,t))
        z=max(1,z)
        im=draw(0,n,943,RA,z,False,t)
    if t>=11.22:
        alpha=band(t,11.82,12.28,18.5,19.06)
        txt(im,'Will π ever close?',cx,317,103,gold,alpha)
        txt(im,'The outer arm spins π times as fast.',cx,435,52,cream,alpha)
        if alpha>0:
            txt(im,str(int(n))+' turns',cx,1478,70,cream,alpha)
        txt(im,'113 turns',cx,390,112,gold,band(t,19,19.5,24.86,25.26))
        txt(im,'Did it close?',cx,1470,77,cream,band(t,20.03,20.37,21.37,21.77))
        txt(im,f'{last_zoom:,}× zoom',cx,496,64,cream,band(t,22.26,22.65,24.86,25.18))
        txt(im,'Still short.',cx,1450,88,cream,band(t,22.51,22.87,24.93,25.26))
        txt(im,'π never closes.',cx,343,114,gold,band(t,25.28,25.96,27.79,28.15))
        txt(im,'It gets as close as you like.',cx,1480,62,cream,band(t,25.7,26.25,27.7,28.13))
    return im
if __name__=='__main__':
    (base/'previews').mkdir(exist_ok=True)
    import time
    for ts in sys.argv[1:]:
        t=float(ts);start=time.monotonic()
        im=frame(t)
        c.imwrite(str(base/'previews'/f'{ts}.png'),im[:,:,::-1])
        print(ts,round(time.monotonic()-start,3))
