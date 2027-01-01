"""Matched view corridors, with an ID buffer to distinguish water from sky."""
from vista_views import *
from grade import *
from assess import lattice,coverage
from PIL import Image,ImageDraw,ImageFont
def cameras(source,raw):
    mesh=Mesh(raw['g00']);views={}
    for key,k,heading in [('overlook','F4',16),('bend','G3.3',-17),('eastern','G3.1',16),('west','F4',-17)]:
        q=np.array(source.sites[k])
        q[1]=float(ray(mesh,q)[0])
        d=np.deg2rad(heading)
        fwd=np.array([np.sin(d),-.204,np.cos(d)])
        right=np.array([-np.cos(d),0.,np.sin(d)])
        views[key]=np.r_[q-fwd*490.-right*338.+[0.,208.,0.],fwd]
    for key,x,z,dx,dz,h,fall in [('climb',1110.,1580.,-.52,-1.,300.,-.11),('foothold',1775.,-225.,-.9,-.47,280.,-.05),
                                   ('court',-2150.,1160.,1.,-.38,256.,-.125),('ground',2510.,-360.,-.90,.48,370.,-.12),
                                   ('lip',-30.,-118.,0.,1.,188.,-.215)]:
        q=np.array([x,1230.,z])
        q[1]=float(ray(mesh,q)[0])+h
        views[key]=np.r_[q,dx,fall,dz]
    return views
def run_report():
    s=Source()
    files=read_zip(TARGET/'Azahar/JPN-Complete45-Azahar.zip')
    seq=[('Retail',s.clean),('Previous',s.prev),('Vista',{k:files[s.paths[k]]for k in ('m01','m01a08')})]
    record={};probes=lattice(38)
    out=REPORT/'checks'
    out.mkdir(exist_ok=True,parents=True)
    frames=out/'views'
    frames.mkdir(exist_ok=True,parents=True)
    for label,data in seq:
        raw=read(data,1,8)
        views=cameras(s,raw)
        path=WORK/('match-'+label)
        prepare(path,data,views)
        shoot(path,960)
        q,delta,h,ids=coverage(raw,probes,False)
        rec=record[label]=dict(cameras=views,water={},samples=len(q),noUpwardSkin=int(np.isnan(delta).sum()),
                              skinErrorOver40=int(np.sum(abs(delta)>40.)),absP95=float(np.nanpercentile(abs(delta),95)))
        for name in views:
            target=frames/(label+'-'+name+'.jpg')
            with Image.open(path/('8-'+name+'.png'))as im:im.convert('RGB').save(target,quality=94,subsampling=0)
            info=np.fromfile(path/('8-'+name+'.bin'),'<i4')
            if name in ('bend','overlook','eastern','west'):rec['water'][name]=int(np.sum(info//100000==1051))
    put(out/'visibility.json',record)
    print({k:r['water']for k,r in record.items()})
    check(all(x>400 for x in record['Vista']['water'].values()),'River visibility')
    check(sum(record['Vista']['water'].values())>sum(record['Previous']['water'].values()),'Overlook regression')
    W=1664
    board=Image.new('RGB',(W,1094),'#101817')
    pen=ImageDraw.Draw(board)
    def caption(x,y,msg,size,color='white',bold=False):
        font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts')+'/'+('segoeuib' if bold else 'segoeui')+'.ttf',size)
        pen.text((x,y),msg,font=font,fill=color)
    caption(28,14,'ANCESTRAL STEPPE    /    AREA 08',21,'#97e6cb',True)
    caption(28,43,'The river overlook and the approach from Area 06',33,'#fff7df',True)
    for j,(label,data)in enumerate(seq):
        x=28+540*j
        caption(x,100,('Original','Earlier terrain','Revised terrain')[j],23,'#96f2d4'if j==2 else '#fff7df',True)
        for k,name in enumerate(('overlook','bend','climb')):
            with Image.open(frames/(label+'-'+name+'.jpg'))as f:board.paste(f.resize((528,300),Image.Resampling.LANCZOS),(x,142+306*k))
    caption(28,1061,'Offline model renders   /   Shared horizontal camera and heading, fixed offset above each floor. In-game light and weather may differ.',17,'#adc5bf')
    board.save(out/'overlook.jpg',quality=94,subsampling=0)
if __name__=='__main__':run_report()
