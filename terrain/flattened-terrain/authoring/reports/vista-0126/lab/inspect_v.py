"""Retail route/ledge identification for the two supplied Area 08 views."""
from vista import *
from PIL import Image,ImageFont,ImageDraw
def font(size):
    return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/'consolab.ttf'),size)
def atlas(src,stage=None,sites=False,width=990):
    g=src.g if stage is None else Layer(stage['g00'])
    w=src.w if stage is None else Layer(stage['w00'])
    im=Image.new('RGB',(width,width),'#111923')
    d=ImageDraw.Draw(im)
    def px(v):return tuple(np.round((np.array(v)[::2]-[0,-250])*(width/14500.)+width/2).astype(int))
    def caption(v,title,fill='white',size=18):
        pt=px(v)
        d.text(pt,title,font=font(size),fill=fill,anchor='mm',stroke_width=2,stroke_fill='#0b1720')
    def segments(v):return [px(p)for p in v]
    ts=g.v[g.f]
    for n in ts[:,:,1].mean(1).argsort():
        if g.zones[n] not in (1,2,3,4):continue
        t=ts[n]
        rgb=np.array([(65,83,85),(27,120,125),(151,122,66),(179,84,56),(92,78,150)][g.zones[n]])
        if stage is not None:
            rgb=np.interp(np.mean(t[:,1]),[900,1200,1750,2600],[.10,.27,.55,.90])*np.array([150.,72.,-52.])+np.array([35.,120.,142.])
        d.polygon(segments(t),fill=tuple((rgb*np.clip(1.+(np.mean(t[:,1])-1400.)/6000.,.74,1.2)).astype(int)),outline=None)
    for k in range(-6,7):
        for j in range(-6,7):
            v=[k*1000,0,j*1000];x,z=px(v);d.ellipse((x-1,z-1,x+1,z+1),fill='#feddac')
            if j==0:caption(v,str(k),size=12)
            elif k==0:caption(v,str(j),size=12)
    for f,p,s in zip(w.f,w.types,w.slot):
        t=w.v[f]
        hue={4:'#ffcf41',1:'#ff9770',5:'#f5a553',81:'#fff4bd',126:'#7d8a8e',85:'#9fbab7',127:'#d69cb7'}.get(int(p),'#8c7b63')
        if p in (4,1,5) and np.ptp(t[:,1])<15:continue
        d.line(segments(t[[0,1,2,0]]),fill=hue,width=3 if p in (1,4,5)else 1)
    if sites:
        for label,v in src.sites.items():
            x,z=px(v);d.ellipse((x-3,z-3,x+3,z+3),fill='#80fddd')
            d.text((x+6,z),label,font=font(13),anchor='lm',fill='#80fddd',stroke_width=2,stroke_fill='#0c2220')
    for i,p in src.entry.items():
        exit=src.exit[i]
        d.line(segments([p,exit]),fill='white',width=2)
        x,z=px(p);d.ellipse((x-6,z-6,x+6,z+6),fill='#ebfcfe')
        caption(exit,f'TO {i:02}',size=23)
    return im
if __name__=='__main__':
    src=Source()
    atlas(src,sites=True).save(WORK/'retail.png')
