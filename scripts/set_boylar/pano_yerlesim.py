from PIL import Image, ImageDraw, ImageFont
import glob
import sys
D = sys.argv[1] if len(sys.argv) > 1 else 'cikti/yerlesim'; H=560; G=20; GG=70
f=ImageFont.truetype('arial.ttf',28)
rows=[]
for o,ad in [('4x5','4:5 (16x20)'),('3x4','3:4 (18x24)'),('2x3','2:3 (16x24, 24x36)'),('A_','A (A2)')]:
    ims=[]
    for p in ['SET2_PISCES','SET2_SCORPIO',None,'SET3_PISCES','SET3_CIFT','SET3_SCORPIO']:
        if p is None: ims.append(None); continue
        fn=glob.glob(f'{D}/{p}_{o}*.jpg')[0]; im=Image.open(fn); im.draft('RGB',(im.width//8,im.height//8))
        im=im.convert('RGB'); ims.append(im.resize((round(im.width*H/im.height),H),Image.LANCZOS))
    w=sum(G if i is None else i.width+G for i in ims)+GG
    r=Image.new('RGB',(w,H+50),'white'); d=ImageDraw.Draw(r); d.text((10,8),f'{ad}   ikili set  |  üçlü set',fill='black',font=f)
    x=10
    for i in ims:
        if i is None: x+=GG; continue
        r.paste(i,(x,50)); x+=i.width+G
    rows.append(r)
W=max(r.width for r in rows); P=Image.new('RGB',(W,sum(r.height+20 for r in rows)),'white'); y=0
for r in rows: P.paste(r,(0,y)); y+=r.height+20
P.save(f'{D}/PANO_YERLESIM_ORANLAR.jpg',quality=88); print(P.size)
