"""Draw the PrismRush camera and precision iris. No network assets."""
from pathlib import Path
from math import cos,sin,pi,asin
from PIL import Image,ImageDraw

base=Path(__file__).resolve().parents[1]/'extension'
accent='#ff914d';ink='#141414'
def camera(n):
    im=Image.new('RGBA',(1024,1024));d=ImageDraw.Draw(im)
    # Raised prism, thin shutter release and rounded camera chassis.
    d.rounded_rectangle((120,182,278,289),32,fill=accent)
    d.polygon([(278,271),(365,123),(397,106),(627,106),(659,123),(746,271)],fill=accent)
    d.rounded_rectangle((24,234,1000,918),136,fill=accent)
    d.ellipse((202,258,822,878),fill=ink)
    if n>=32:
        d.ellipse((268,324,756,812),outline=accent,width=36)
        d.ellipse((817,318,904,405),fill=ink)
    # At toolbar size simplify the inside of the lens rather than shrinking detail.
    d.polygon([(428,422),(428,714),(668,568)] if n>=32 else [(405,390),(405,746),(700,568)],fill=accent)
    # Resample the shape and ink coverage separately so ringing at the edge
    # of the dark lens cannot introduce a third hue at small toolbar sizes.
    size=(n,n)
    coverage=im.getchannel('R').point(lambda r: 255 if r==255 else 0)
    result=Image.composite(Image.new('RGB',size,accent),Image.new('RGB',size,ink),
                           coverage.resize(size,Image.Resampling.LANCZOS))
    result.putalpha(im.getchannel('A').resize(size,Image.Resampling.LANCZOS))
    return result

def iris():
    im=Image.new('RGBA',(960,960));d=ImageDraw.Draw(im)
    def pt(r,a):return (480+r*cos(a),480+r*sin(a))
    def disc(r,**kwargs):d.ellipse((480-r,480-r,480+r,480+r),**kwargs)
    disc(393,outline='#4c4e51',width=9)
    for i in range(60):
        a=i*pi/30-pi/2
        d.line([pt(408,a),pt(462 if i%5==0 else 437,a)],fill=accent if i==0 else ('#888b90' if i%5==0 else '#55585d'),width=15 if i%5==0 else 9)
    # Each straight seam continues one side of the central aperture.
    disc(331,fill=accent)
    theta=pi/3-asin(144*sin(pi/3)/331)
    for i in range(6):
        a=pi*i/3
        points=[pt(144,a+pi/3),pt(144,a)]+[pt(331,a+theta+j*pi/144) for j in range(49)]
        d.polygon(points,fill=('#ff9d5d','#ff914d','#ef7e37','#ff8a43','#ff9b57','#ffad72')[i])
    disc(342,outline='#101113',width=18)
    for i in range(6):
        a=pi*i/3;x,y=pt(144,a);u,v=pt(144,a-pi/3)
        d.line([(u,v),(x+1.67*(x-u),y+1.67*(y-v))],fill='#101113',width=20)
    d.polygon([pt(152,i*pi/3) for i in range(6)],fill='#101113')
    return im.resize((288,288),Image.Resampling.LANCZOS)

if __name__=='__main__':
    for n in (16,24,32,48,64,128):camera(n).save(base/f'icon{n}.png')
    iris().save(base/'aperture.png')
