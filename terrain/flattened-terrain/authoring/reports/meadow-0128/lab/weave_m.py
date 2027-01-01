"""Refit the former ledge top in the existing meadow draw. All positions stay fixed."""
from base_m import *
from compact_d import strip
from collections import Counter

def camera_set():
    return shots([
        ('player',935.,1350.,292.,-61.,.302),('west',1085.,1320.,307.,-69.,.289),
        ('right',900.,1040.,292.,-41.,.21),('left',525.,1575.,330.,-65.,.29),
        ('reverse',-1595.,674.,310.,94.,.191),('rim',1550.,-565.,275.,-122.,.24),
        ('side',-350.,-670.,360.,-155.,.246),('path',-2165.,920.,280.,74.,.192),
        ('high',400.,4200.,2905.,-7.,.745),
        ('floor',-650.,2205.,295.,1.,.181),('top',2250.,315.,295.,-81.,.23),
        ('slant',1260.,2180.,318.,-42.,.293)])
def views(s,data,label,w=740):
    photo(data,camera_set(),label,w,3,323)
    (WORK/(label+'.arc')).write_bytes(data['m01a08'])
def basis(v):
    x,y,z=v.T
    return np.column_stack((19.858+.001403*x+.000252*z,-33.93+.000276*x-.001398*z))
def tone(v):
    x,y,z=v.T
    # Large lobes of sunlight and a weak bounce off the upper rocks.
    pattern=4.0*np.sin(.00191*x+.00147*z+.38)+2.8*np.cos(.00275*x-.00097*z-.9)+1.6*np.sin(.00281*z-.00248*x)
    lit=116.+pattern
    side=ramp((x+2930.)/1370.)*ramp((2250.-x)/1250.)
    high=ramp((z+1560.)/1190.)*ramp((x+z+2830.)/1730.)
    return lit*(.67+.33*high)*(.74+.26*side)
def grade_stream(s,ver):
    v,f,g=s.v,s.f,s.g
    x,y,z=v.T
    tri=v[f];n=up_tri(tri)
    centers=tri.mean(1)
    i,j,k=centers.T
    normals=unit(n)
    near=(abs(y-LOW)<15.)|((y>=LOW-2.)&(y<=LOW+103.)&(x>=-610.)&(x<410.)&(z>=192.)&(z<860.))
    upper=near[f].all(1)
    # These five ground passes use the same 28-byte vertex format.
    # The transition ring retains the original texture and color near exits.
    kit=np.isin(s.fg,[10,13,23,27,30])
    zone=(i>-2450.)&(i<1520.)&(k>-1330.)&(k<1880.)
    if ver>=3:
        zone=(i>-2680.)&(i<1800.)&(k>-1410.)&(k<2210.)
        zone&=(np.hypot(i-1777.,k+862.)>640.)
    live=kit&upper&zone&(normals[:,1]>.61)
    prev=s.fg.copy()
    remap=np.zeros(len(f),bool)
    if ver>0:
        remap=live&(s.fg!=23)
        prev[remap]=23
    if ver>=2:
        # These thin triangles were the sides of old vertical risers. Some
        # still face the camera even though both ends now touch the soil.
        # Preserve their shape and winding and use the same UV and daylight.
        seams=np.isin(s.fg,[12,28,57])&(abs(tri[:,:,1]-LOW).max(1)<7.)&zone
        live|=seams
        prev[seams]=23
        remap|=seams
    stream=s.stream.copy()
    # All attached render passes share the daylight field. Sample from
    # position, never from a vertex ID, direction of a strip or prior tier.
    weight=ramp((x+2980.)/990.)*ramp((2030.-x)/785.)*ramp((z+1660.)/855.)*ramp((2240.-z)/665.)
    weight*=ramp((1415.-y)/42.)*ramp((y-1200.)/52.)
    weight*=np.isin(g,[10,12,13,18,22,23,27,28,30,57])
    weight[np.ptp(s.colors[:,:3],axis=1)>11]=0.
    weight*=ramp((np.hypot(x-1777.,z+862.)-540.)/325.)
    light=tone(v)
    # Retain the near-vertical front edge of the one short central jump.
    sky=stream[:,13].copy().view('i1').astype(float)
    weight*=np.where((sky<56)&np.isin(g,[12,28,57]),.35,1.)
    target=light[:,None]*np.ones((1,3))
    if ver>=2:
        # Broad daylight and local contact shade retain a visible jump
        # edge without reintroducing the old diagonal contrast boundary.
        dx=x*.7071-z*.7071;dz=x*.7071+z*.7071
        sun=np.exp(-((dx+50.)/1065.)**2-((dz-935.)/615.)**2)
        canopy=np.exp(-((x+1675.)/1145.)**2-((z-195.)/545.)**2)
        cliff=np.exp(-((x-745.)/695.)**2-((z+1120.)/675.)**2)
        rise=np.clip((y-LOW)/100.,0.,1.)
        contact=np.exp(-((x+138.)/475.)**2-((z-364.)/275.)**2)*(1.-rise)
        warm=sun*.6+.25-.62*canopy-.3*cliff
        add=6.*sun-10.*canopy-8.*cliff+10.*rise-10.*contact
        target+=add[:,None]+warm[:,None]*np.array([3.5,.9,-3.1])
        if ver>=4:
            # A pool of light in the foreground, shade from the north wall,
            # a warm approach and cool edges at the foot of the central jump.
            corner=np.exp(-((x-260.)/775.)**2-((z-1320.)/590.)**2)
            wash=np.exp(-((x+1260.)/810.)**2-((z-1060.)/490.)**2)
            shadow=np.exp(-((x+125.)/520.)**2-((z-350.)/470.)**2)
            dapple=1.9*np.cos(x*.0057+z*.0035)*np.cos(z*.0076-x*.0023)
            effect=5.*corner-2.+6.*wash-8.*canopy-6.*cliff-4.*contact-3.*shadow+5.*rise+dapple
            target+=effect[:,None]+(wash+corner-.6*shadow-.55*canopy)[:,None]*np.array([2.,1.,-3.])
        target=np.clip(target,48.,131.)
    colors=mix(stream[:,24:27].astype(float),target,weight[:,None])
    stream[:,24:27]=np.rint(np.clip(colors,0,255)).astype('u1')
    # A subtle coherent normal at each point of the open floor avoids
    # specular bands baked for the old wall. Leave the jump profile intact.
    on=np.zeros(len(v),bool)
    on[np.unique(f[live])]=True
    on&=(abs(y-LOW)<6.)&(weight>.25)
    norm0=s.stream[:,12:15].copy().view('i1').astype(float)
    changed=unit(np.c_[.016*np.sin(.0024*x+.0013*z),np.ones(len(v)),.016*np.cos(.0027*z-.0021*x)])
    nn=unit(mix(norm0/127.,changed,weight[:,None]))
    stream[on,12:15]=np.rint(nn[on]*127.).astype('i1').view('u1')
    meadow=stream.copy()
    uv=basis(v)
    # One continuous UV field. Warp less than one texel per 15 units.
    uv[:,0]+=.037*np.sin(z*.0027+x*.0019)+.047*np.cos(x*.0024-.6)
    uv[:,1]+=.063*np.sin(x*.0021-z*.0026+.19)
    if ver>=2:
        # Set the contact attributes on the new draw only. Nearby stones
        # retaining the same original point keep their authored normals.
        inside=(x>=-2180.)&(x<1110.)&(z>=-805.)&(z<1570.)&(abs(y-LOW)<10.)
        inside&=(np.hypot(x-1777.,z+862.)>665.)
        if ver>=3:
            inside=(x>=-2430.)&(x<1480.)&(z>=-1040.)&(z<1860.)&(abs(y-LOW)<10.)&(np.hypot(x-1777.,z+862.)>665.)
        meadow[inside,12:15]=np.rint(changed[inside]*127.).astype('i1').view('u1')
        meadow[inside,24:27]=np.rint(target[inside]).astype('u1')
    meadow[:,16:24]=uv.astype('<f4').view('u1').reshape(-1,8)
    return prev,stream,meadow,live,remap

def rebuild_mesh(s,dst,stream,meadow,live,remap):
    table,vp,ip=get('<III',s.d,52)
    n=get('<H',s.d,8)[0]
    check(n==58 and (s.st==28).all()and len(s.d)==ip+2*(get('<I',s.d,16)[0]-1),'Layout')
    header=bytearray(s.d[:vp]);vb=bytearray();ib=bytearray()
    active=set(s.fg[remap].tolist())|{23}
    for group in range(n):
        row=table+48*group;start=len(vb)//28
        oldbase,offset=get('<II',s.d,row+12);at,l=get('<II',s.d,row+24)
        check(offset==0,'Vertex base')
        check((dst==group).any(),'Lost group '+str(group))
        if group not in active:
            vertices=stream[s.g==group]
            ind=np.frombuffer(s.d,'<u2',count=l,offset=ip+2*at).astype(int)-oldbase
        else:
            ids=np.flatnonzero(dst==group)
            chosen=s.f[ids]
            pack0=stream[chosen]
            if group==23:pack0[live[ids]]=meadow[chosen[live[ids]]]
            whole=pack0.reshape(-1,28)
            # Preserve degenerate geometric triangles with distinct source
            # corners. A strip restart never discards an intentional face.
            serial=np.c_[chosen.ravel().astype('<i4').view('u1').reshape(-1,4),whole]
            _,rep,inverse=np.unique(serial,axis=0,return_index=True,return_inverse=True)
            vertices=whole[rep]
            ind=strip(inverse.reshape(-1,3))
            box(header,table+n*48+4+144*group+16,vertices[:,:12].copy().view('<f4'),True)
        if len(ib)%4:ib+=bytes(2)
        check(ind.min()>=0 and ind.max()<len(vertices)and len(vertices)+start<65535,'Index range')
        pack_into('<H',header,row+2,len(vertices))
        pack_into('<II',header,row+12,start,0)
        pack_into('<II',header,row+24,len(ib)//2,len(ind))
        vb.extend(vertices.tobytes())
        ib.extend((ind+start).astype('<u2').tobytes())
    pack_into('<II',header,12,len(vb)//28,1+len(ib)//2)
    pack_into('<I',header,24,len(vb))
    pack_into('<I',header,60,vp+len(vb))
    result=bytes(header+vb+ib)
    v,f,g,o,st,fg=model(result)
    check(len(s.f)==len(f) and np.array_equal(np.bincount(fg),np.bincount(dst)),'Mesh round trip')
    return result
def compile_body(s,ver=1):
    dst,stream,meadow,live,remap=grade_stream(s,ver)
    if ver==0:
        d=bytearray(s.d);corners(d,s.o)[:]=stream
        return bytes(d)
    return rebuild_mesh(s,dst,stream,meadow,live,remap)
if __name__=='__main__':
    s=Input()
    print('layout',len(s.d),get('<6I',s.d,12),get('<3I',s.d,52),flush=True)
    for version in sys.argv[1:] or ['orig','0','1']:
        m=s.d if version=='orig'else compile_body(s,int(version))
        print('version',version,len(m),flush=True)
        views(s,s.apply(m),'trial'+version)
