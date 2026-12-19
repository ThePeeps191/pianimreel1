from PIL import Image, ImageDraw
import sys,math
co,w=map(int,sys.argv[1:3])
h=int(w*16/9)
ls=sys.argv[3:]
im=Image.new('RGB',((w+2)*co,(h+2)*math.ceil(len(ls)/co)),'#363636')
d=ImageDraw.Draw(im)
for i,q in enumerate(ls):
    x,y=(i%co)*(w+2),(i//co)*(h+2)
    im.paste(Image.open('previews/'+q+'.png').resize((w,h),Image.Resampling.LANCZOS),(x,y))
    d.text((x+4,y+3),q,fill='#b0abab')
im.save('check.jpg',quality=96,subsampling=0)
