import os,sys,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from film import frame
p=Path(__file__).resolve().parent
args=['ffmpeg','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vcodec','libx264','-preset','fast','-crf','14','-bf','3','-g','120','-threads','6','-movflags','+faststart',str(p/'picture.mp4')]
enc=subprocess.Popen(args,stdin=subprocess.PIPE)
start=time.monotonic()
with ThreadPoolExecutor(5) as pool:
    for i,img in enumerate(pool.map(lambda i:frame(i/60),range(1800),buffersize=10)):
        enc.stdin.write(img)
        if i%150==0:print(i,round(time.monotonic()-start,1),flush=True)
enc.stdin.close()
sys.exit(enc.wait())
