"""Draws the HUD, as recorded from Hud.cs, on top of a preview: python tools/test/hud.py picture.jpg out/hud_chase.txt result.jpg"""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
OUT=Path(__file__).resolve().parent/'out'
def icon(n):
    t=open(OUT/f"{n}.pgm").read().split()[4:]; return Image.fromarray(np.array([max(0,min(255,int(x))) for x in t],np.uint8).reshape(64,64),"L")
im=Image.open(sys.argv[1]).convert("RGBA")
for l in open(sys.argv[2]):
    p=l.rstrip("\n").split("|"); x,y,w,h=map(float,p[2].split()); c=tuple(int(max(0,min(1,float(v)))*255) for v in p[3].split()); lay=Image.new("RGBA",im.size,(0,0,0,0)); d=ImageDraw.Draw(lay)
    if p[0]=="tex":
        if p[1] in("star","arrow","dot"):
            i=icon(p[1]).resize((max(1,round(w)),max(1,round(h))),Image.LANCZOS).rotate(-float(p[4]),Image.BICUBIC); s=Image.new("RGBA",i.size,c[:3]+(0,)); s.putalpha(i.point(lambda v:int(v*c[3]/255))); lay.paste(s,(round(x),round(y)))
        else: d.rectangle([x,y,x+w,y+h],fill=c)
    else:
        f=ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",int(p[4])); a={"MiddleCenter":((x+w/2,y+h/2),"mm"),"UpperRight":((x+w,y),"ra"),"UpperLeft":((x,y),"la")}[p[5]]; d.text(a[0],p[1],c,f,anchor=a[1])
    im=Image.alpha_composite(im,lay)
im.convert("RGB").save(sys.argv[3],quality=90)
