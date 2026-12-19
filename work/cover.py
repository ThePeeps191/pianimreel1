from film import *
im=np.zeros((H,W,3),'uint8')
t=3.32
for i,y in enumerate([797,1340]):
    im=c.add(im,draw(i,opening(t),y,252,1,True,t))
    txt(im,'AB'[i],152,y,92,cream,1,'math',True)
txt(im,'Which one is π?',531,377,130,gold)
txt(im,'The other is 22/7.',531,479,56,cream)
c.imwrite(str(base.parent/'Which-One-Is-Pi-Cover.jpg'),im[:,:,::-1],[c.IMWRITE_JPEG_QUALITY,99])
c.imwrite(str(base/'previews/cover.png'),im[:,:,::-1])
