from pathlib import Path
import numpy as np, scipy.signal as sig, scipy.io.wavfile as wav
from numpy import pi,exp,sin,cos
rng=np.random.default_rng(71)
F=48000; beat=.625; L=F*30; tau=pi*2
def clock(d):return np.arange(round(F*d))/F
def noise(t):return rng.standard_normal(len(t))
def filt(x,f,typ='lowpass',order=2):
    return sig.sosfilt(sig.butter(order,f,typ,fs=F,output='sos'),x,axis=0)
def hp(x,f,o=2):return filt(x,f,'highpass',o)
def freq(note):return 440*2**((note-69)/12)
def norm(v):return v/(np.sqrt(np.mean(v*v))+1e-10)
def gate(t,d,a,r):return (1-exp(-t/a))*exp(-np.maximum(0,t-d)/r)
def pan(p):return np.sqrt([1-p,1+p])
def bus():return np.zeros((L,2))
kit,bottom,keys,bed,mel,verb,fx=[bus() for _ in range(7)]
def add(b,sec,x,v,p=0,send=0):
    j=round(sec*F)%L
    y=x[:,None]*v*pan(p)
    y[-200:]*=np.linspace(1,0,200)[:,None]
    def put(dst,a):
        m=min(len(y),L-j)
        dst[j:j+m]+=y[:m]*a
        if m<len(y):dst[:len(y)-m]+=y[m:]*a
    put(b,1)
    if send:put(verb,send)
def rhodes(pos,m,d,v,p):
    t=clock(d+.96); f=freq(m)*(1+rng.uniform(-.0009,.0009))
    ph=tau*f*t+.042*sin(tau*3.47*t)
    body=sin(ph+(.2+.92*exp(-5*t))*sin(2.001*ph))+.20*exp(-3*t)*sin(2*ph+.14)
    bell=.15*sin(4.99*ph+.5)*exp(-7*t)+.08*sin(ph*7.04)*exp(-16*t)
    y=(body+bell)*gate(t,d,.004,.149)*(.56*exp(-t*2.9)+.44*exp(-t*.51))
    add(keys,pos*beat,y,v,p,.31)
def pad(pos,m,d,v,p):
    t=clock(d+2.6); f=freq(m)
    for det,pan0 in [(-.0032,-.64),(.003,.64)]:
        phase=tau*f*t*(1+det)+rng.uniform(0,tau)+.43*sin(2*pi*t*.51+p)
        y=sum(sin(phase*k+.15*k)/k**1.55 for k in range(1,8))
        env=gate(t,d,.38,.46)*(.74+.2*sin(tau*.4*t+p))
        add(bed,pos*beat,y*env,v,p+pan0,.67)
def bass(pos,m,d,v,slide=0):
    t=clock(d*beat+.27)
    ph=tau*freq(m)*(t+.00095*(1-exp(-t/.009))+.018*(2**(slide/12)-1)*(1-exp(-t/.018)))
    y=sin(ph)+.39*sin(ph*2-.51)*exp(-t*1.55)+.19*sin(3*ph-.2)*exp(-t*2.9)+.10*exp(-t*6)*sin(ph*4)
    y=np.tanh(1.46*y)*gate(t,d*beat,.009,.04)*(.65+.35*exp(-4*t))
    add(bottom,pos*beat,y,v)
def guitar(pos,m,d,v,p,bend=0):
    t=clock(d*beat+1.26)
    ph=tau*freq(m)*(t+.00013*(1-exp(-t/.009))+.029*(2**(bend/12)-1)*(1-exp(-t/.029))+.00007*sin(tau*4.6*t)*np.minimum(1,t*3))
    y=0
    for k in range(1,15):
        y+=sin(k*ph*sqrt(1+.000019*k*k)+.13*k)*sin(pi*.29*k)*cos(.055*pi*k)*exp(-(1+.48*k+.087*k*k)*t)/(k**.79)
    y+=.084*filt(noise(t),4000)*exp(-112*t)
    y=np.tanh(1.13*y)*gate(t,d*beat,.00145,.16)
    add(mel,pos*beat,y,v,p,.41)
def glass(sec,m,v):
    t=clock(4)
    y=sum(sin(t*tau*freq(m)*k)*z*exp(-t*e) for k,z,e in [(1,1,1.8),(2.007,.19,2.8),(2.994,.1,3.7),(4.22,.07,5.2),(5.96,.04,10)])
    add(fx,sec,(1-exp(-t/.002))*y,v,-.08,.65)
def kick(pos,v):
    t=clock(.51)
    ph=tau*(48*t+1.7*(1-exp(-43*t))+.115*(1-exp(-t*640)))
    y=sin(ph+.49)*exp(-t*10.8)+.22*exp(-t*29)*sin(2*ph)+.084*noise(t)*exp(-t*330)
    add(kit,pos*beat,filt(np.tanh(y*1.85),4300)*(1-exp(-t/.0006)),v)
def rim(pos,v):
    t=clock(.42)
    y=(.76*sin(tau*(184*t+.55*(1-exp(-55*t))))+.25*sin(2*pi*317*t))*exp(-t*22)
    y+=.33*norm(hp(filt(noise(t),5700),1200))*exp(-t*16)
    y+=.18*sin(tau*1020*t)*exp(-t*130)
    for dt in [0,.009,.015,.021]:
        y+=.16*norm(hp(filt(noise(t),2400),800))*np.where(t<dt,0,exp(-(t-dt)*118))
    add(kit,pos*beat,np.tanh(y)*(1-exp(-t/.00056)),v,-.03,.14)
def hat(pos,v,open0):
    t=clock(.34)
    n=noise(t)
    y=hp(filt(n,12000),6700)
    y+=.052*sum(np.sign(sin(tau*k*t)) for k in [3412,6932,4569,8525,4609,5501])
    env=exp(-t*(14 if open0 else 48))*(1-exp(-t/.0015))
    add(kit,pos*beat,norm(hp(y,5100))*env,v,rng.uniform(.04,.4),.12)
def rise(sec,d,v):
    t=clock(d+.65)
    for p in [-.65,.65]:
        y=norm(filt(hp(noise(t),510),2800))
        env=np.where(t<d,(t/d)**3,exp(-(t-d)*8))
        add(fx,sec-d,y*env,v,p,.44)
from math import sqrt
# Major sevenths and ninths. Each line is played just behind the drums.
changes=[([50,57,61,64,66],38),([49,56,59,64,68],37),([54,57,61,64,68],30),([52,56,59,61,66],40)]
for bar in range(12):
    pos=4*bar
    chord,root=changes[bar%4]
    if bar==7:chord=[52,57,59,61,64]
    if bar==11:chord=[52,56,59,62,66]
    soft=bar in [2,8,9]
    for j,m in enumerate(chord):
        pan0=(-.35,.26,-.16,.32,-.12)[j]
        pad(pos-.27,m,2.30,.027 if soft else .021,pan0*.65)
        rhodes(pos+.012*j+rng.uniform(-.004,.005),m,1.9 if soft else 1.18,.085 if j else .057,pan0)
        if not soft and j>0:
            rhodes(pos+2.51+.009*j,m,.46,.044,pan0)
    if bar!=8:
        bass(pos,root,1.32 if not soft else 2.54,.225)
        if not soft:
            bass(pos+1.56,root+12,.3,.106)
            bass(pos+2.05,root,.63,.174)
            bass(pos+2.83,root+7,.4,.139)
            if bar%4 in [1,3]:bass(pos+3.49,root+5,.365,.131,2)
    else:bass(pos,root,1.62,.153)
    if bar not in [8,9]:
        kick(pos,.42)
        if bar!=2:
            kick(pos+2.035,.343)
            if bar%4==0 or bar==5:kick(pos+2.78,.238)
            if bar in [1,6,10]:kick(pos+1.54,.2)
        for j in [1,3]:
            if bar==2 and j==3:continue
            rim(pos+j+.027,.247 if j==1 else .222)
        if bar in [3,6,11]:rim(pos+3.775,.071)
        for j in range(8):
            hat(pos+j*.5+.024*(j%2)+rng.uniform(-.005,.007),(.018 if j%2==0 else .033)*rng.uniform(.82,1.16),j==5 and bar%2==1)
        if bar in [1,3,6,10,11]:hat(pos+3.77,.017,False)
    elif bar==9:
        hat(pos+2.55,.023,True);hat(pos+3.5,.018,False)
# Plucked melody, with a small pickup across the loop.
phrase=[(.04,69,1.28,.17,-1),(1.55,73,.37,.126,0),(2.01,76,.7,.152,0),(2.84,73,.46,.126,0),(3.57,71,.76,.119,0),
(4.55,68,1.09,.149,-1),(6.04,64,.53,.125,0),(6.81,68,.45,.112,0),(7.54,69,1.75,.145,0),
(10.05,73,.69,.098,0),(11.01,76,.43,.116,0),(12.015,76,1.62,.114,0),(14.56,71,.61,.096,0),(15.29,68,.6,.115,0)]
for pos,note,d,v,bend in phrase:
    guitar(pos,note,d,v,-.1,bend)
    if pos<10:guitar(pos+16,note,d,v*.93,.08,bend)
for pos,note,d,v,bend in [(26.06,76,.68,.135,-2),(27.02,80,.35,.101,0),(27.53,81,.29,.09,0),(28.03,80,1.4,.125,0),(29.78,76,.48,.115,0),(30.56,73,.78,.104,0),(32,69,2,.12,0),(34.05,64,1,.08,0),(36.1,68,1.83,.106,0),(38.56,71,.65,.094,0),(39.52,73,.42,.085,0),(40,76,1.23,.142,0),(41.78,73,.56,.17,0),(42.55,69,1,.137,0),(44.05,68,.63,.151,-1),(45,66,.46,.116,0),(45.56,64,.91,.142,0),(47.04,64,.43,.105,0),(47.55,68,.43,.111,0)]:
    guitar(pos,note,d,v,.05,bend)
glass(7.5,88,.117);glass(7.511,76,.123)
glass(20,85,.054);glass(22.56,83,.065);glass(25,81,.086)
for sec,d,v in [(4.89,1.2,.015),(7.5,1.24,.014),(10.67,1.27,.013),(12.48,1.6,.019),(19.94,1.32,.024),(22.77,1.41,.014),(26.35,1.41,.021),(29.2,1.51,.014)]:rise(sec,d,v)
# Tape-style stereo echo and a diffuse, filtered room that wraps through frame zero.
delay=bus()
for i in range(1,5):
    delay+=np.roll(filt(mel,3900),round(F*beat*.75*i),axis=0)*(.335**i)*pan((-.68)**i)
verb+=delay*.59
rv=bus()
for ch in range(2):
    t=clock(3.8)
    ir=hp(filt(noise(t),4450),250)*exp(-2.13*t)*np.clip((t-.042)/.019,0,1)
    ir/=np.sqrt(np.sum(ir*ir))
    out=sig.fftconvolve((verb[:,ch]+verb[:,1-ch]*.3)*.78,ir)
    rv[:,ch]=out[:L];rv[:len(out)-L,ch]+=out[L:]
clk=clock(30)
g=.8+.2*(1-exp(-10*(clk%beat)))
harm=hp(keys,108)+hp(mel,165)+hp(bed,145)+hp(rv,140)*.73+delay+fx
mix=kit+bottom+harm*g[:,None]
mix=hp(np.tile(mix,(2,1)),31)[L:]
mix=np.tanh(mix*1.82)*.967
print('peak',np.abs(mix).max(),'RMS',np.mean(mix**2)**.5)
wav.write(Path(__file__).parent/'score.wav',F,np.int16(mix*32766))
