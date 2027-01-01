"""Read the 66 matched views. Measure the seam on the focus views and audit the entire ring."""
from survey_m import *
from scipy.ndimage import gaussian_filter
from hashlib import sha256
import io

def sample(name,n):
    rgb,ids=frame('study-'+name,n)
    group=ids//100000-1000
    y,x=np.indices(group.shape)
    lit=(rgb[:,:,0]+2*rgb[:,:,1]+rgb[:,:,2])*.25
    mask=(y>=.43*len(y)) & np.isin(group,SOIL+[1,2,14,26,31,56])
    targets=mask&(y>=.45*len(y))&(x>40)&(x<group.shape[1]-40)
    near=(y>=len(y)*.45)
    # Only actual changes of material set across adjacent ground samples.
    a=(group[:,1:]!=group[:,:-1])&targets[:,1:]&targets[:,:-1]
    b=(group[1:]!=group[:-1])&targets[1:]&targets[:-1]
    diffuse=gaussian_filter(lit,9.)
    light=diffuse[targets]
    low=lit[mask]<5
    dark=mask&(lit<5)
    cc,N=label(dark)
    prop=group==31
    return dict(samples=mask.sum(),blackSamples=low.sum(),largestDark=np.bincount(cc[dark]).max(initial=0),
            whiteSamples=(lit[mask]>248).sum(),faintEdges=(group==19).sum(),riverPixels=(group==51).sum(),
            propPixels=prop.sum(),propRGB=sha(rgb[prop].astype('u1').tobytes()),
            materialContacts=a.sum()+b.sum(),illuminationPercentiles=np.percentile(light,[5,25,50,75,95]).round(2)if len(light)else [],
            groundGroups={int(k):int(t) for k,t in Counter(group[targets]).items()},
            picture=sha((WORK/('study-'+name)/('8-'+n+'.png')).read_bytes()))
def audit():
    s,views=sightlines()
    data={'width':960,'camera':views,'kind':'Offline software raster. Relative material boundaries only. No console or emulator rendering.'}
    check(len(views)==66,'Number of cameras')
    for name in ('Terrace','Meadow'):
        arts=data[name]={n:sample(name,n) for n in views}
        print(name,'clipped',sum(x['whiteSamples']for x in arts.values()),'mask',sum(x['faintEdges']for x in arts.values()),
            'dark',max(x['largestDark']for x in arts.values()),
            'river',[arts[k]['riverPixels']for k in ['overlook','bend','west','eastern']],flush=True)
        print([(n,arts['test-'+n]['materialContacts'],arts['test-'+n]['illuminationPercentiles'].tolist())for n in ('player','west','left','right','reverse')])
    a=data['Terrace'];b=data['Meadow']
    for name in views:
        for key in ('riverPixels','propPixels','propRGB','faintEdges'):
            check(a[name][key]==b[name][key],('Visibility',name,key))
    for key in ('test-player','test-west','test-left','test-right'):
        check(a[key]['materialContacts']>300 and b[key]['materialContacts']==0,'Observed contrast break '+key)
        for t in (a,b):check(45.<t[key]['illuminationPercentiles'][2]<190.,'Bright open floor')
        check(0.84<b[key]['illuminationPercentiles'][2]/a[key]['illuminationPercentiles'][2]<1.16,'Daylight')
    check(sum(x['whiteSamples']for x in b.values())<=sum(x['whiteSamples']for x in a.values()),'No added saturation')
    check(max(x['largestDark']for x in b.values())<=max(x['largestDark']for x in a.values()),'No larger black patch')
    check(all(a[k]['riverPixels']==b[k]['riverPixels']>5000 for k in ['overlook','bend','west','eastern']),'Horizon')
    check(not sum(x['faintEdges']for x in b.values()),'No buried ledge at any camera')
    CHECK.mkdir(parents=True,exist_ok=True)
    result=(json.dumps(data,indent=2,allow_nan=False,sort_keys=True,default=encode)+'\n').encode()
    dest=CHECK/'lighting.json'
    if not dest.is_file():dest.write_bytes(result)
    check(dest.read_bytes()==result,'Stable render')
    print('PASS',sha(result))
if __name__=='__main__':audit()
