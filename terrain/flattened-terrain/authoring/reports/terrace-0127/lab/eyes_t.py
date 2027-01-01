"""Re-read a complete bundle and inspect the full room at hunting height."""
from moss_t import *
from PIL import ImageDraw,ImageFont
def loadFrame(tag,v):
 name=WORK/tag/('8-'+v)
 a=np.asarray(Image.open(name.with_suffix('.png')))[:,:,:3].astype(int)
 ids=np.fromfile(name.with_suffix('.bin'),'<i4').reshape(a.shape[:2])
 return a,ids

def directions(s,data):
    b=read(data,1,8);m=Mesh(b['g00']);views=cameras(s,b)
    strip=[('front',990.,1480.,-.27,-1.,285.,-.098),('foot',-600.,-550.,-.35,-1.,290.,-.015),
           ('side',1500.,-585.,-.9,-.75,310.,-.09),('westtoe',-2450.,-77.,-.28,-1.,252.,-.32),
           ('wall',390.,-1170.,-.48,-1.,310.,.12),('upper',-1550.,-2300.,.62,1.,340.,-.49),
           ('moss',-1670.,80.,.8,-1.,240.,.10),('east',2620.,-993.,-1.,.02,390.,-.095),
           ('fall',-700.,370.,1.,-.45,305.,-.09),('ledge',-580.,1695.,.6,-1.,218.,-.186)]
    for n,x,z,dx,dz,h,t in strip:
        y=ray(m,np.array([x,1700.,z]))[0];check(np.isfinite(y),'Camera support')
        views[n]=[x,float(y)+h,z,dx,t,dz]
    p=model(b['model'])
    mid=p[0][p[2]==31].mean(0)
    views['carcass']=[1820.,float(ray(m,mid)[0])+260.,-208.,0,-.36,-1.]
    views['paint']=[1830.,float(mid[1])+650.,-792.,0.,-1.,-.02]
    views['near']=[2320.,float(mid[1])+260.,-600.,-1.,-.5,-.47]
    for j,p in s.entry.items():
        y=ray(m,p)[0]
        a=unit((s.exit[j]-p)[::2])
        for sign,part in ((1.,'to'),(-1.,'from')):
            x,z=p[::2]-a*max(0.,sign)*725.
            views[part+str(j)]=[x,float(y)+288.,z,sign*a[0],-.114,sign*a[1]]
    for key,x,z in [('meadow',1250.,865.),('ridge',-1610.,-2470.),('courtroom',-1590.,680.)]:
        for angle in range(0,360,45):
            u=math.radians(angle);y=ray(m,np.array([x,1600.,z]))[0]
            views[key+str(angle)]=[x,float(y)+297.,z,math.sin(u),-.177,math.cos(u)]
    check(np.isfinite(list(views.values())).all(),'Camera placement')
    return views

def sheet8(s,data,tag,width=760):
    v=directions(s,data)
    photos(data,v,tag,width,6,222)
    return v
def files(path,s):
    f=read_zip(path/'Azahar/JPN-Complete45-Azahar.zip')
    return {k:f[s.paths[k]]for k in ('m01','m01a08')}
if __name__=='__main__':
    s=Assets()
    data=files(Path(sys.argv[1]),s)
    sheet8(s,data,sys.argv[2],int(sys.argv[3])if len(sys.argv)>3 else 780)
