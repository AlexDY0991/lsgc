import sys
from PIL import Image
out,cols,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
ims=[]
for f in sys.argv[4:]:
    im=Image.open(f).convert('RGBA'); bg=Image.new('RGBA',im.size,(150,150,150,255)); bg.alpha_composite(im); im=bg.convert('RGB')
    ims.append(im.resize((w,int(im.height*w/im.width))))
rows=[ims[i:i+cols] for i in range(0,len(ims),cols)]
H=sum(max(i.height for i in r) for r in rows)
S=Image.new('RGB',(cols*w,H)); y=0
for r in rows:
    for k,i in enumerate(r): S.paste(i,(k*w,y))
    y+=max(i.height for i in r)
S.save(out)
