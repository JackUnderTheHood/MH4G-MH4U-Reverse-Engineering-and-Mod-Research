"""Daylight and surface review on identical camera paths in three versions."""
from pairs_t import *
from artcheck_t import proof
from scipy.ndimage import label
LABELS=['Retail','Vista','Terrace']
CHECK=REPORT/'checks'
def luminance(label0,camera):
    a,entries=loadFrame('matched-'+label0,camera)
    groups=entries//100000-1000
    field=np.isin(groups,SOIL+[1,2,14,26,31,56])
    lower=field&(np.arange(len(a))[:,None]>=len(a)*.45)
    y=(a[:,:,0]+a[:,:,1]*2+a[:,:,2])*.25
    dark=(y<5)&lower
    blobs,count=label(dark)
    sizes=np.bincount(blobs[dark])
    rgb=y[lower]
    return dict(groundSamples=int(lower.sum()),percentiles=np.percentile(rgb,[1,10,50,90,99]).round(2)if len(rgb)else [],
                nearBlack=int(dark.sum()),largestDark=int(sizes.max())if len(sizes)else 0,
                nearWhite=int((rgb>247).sum()),oldMask=int((groups==19).sum()),
                riverPixels=int((groups==51).sum()),propPixels=int((groups==31).sum()))
def survey(width):
    s=Assets()
    out={}
    arcs=[s.clean,s.prior,files(TARGET,s)]
    book=json.loads((TARGET/'mapping.json').read_bytes())['JPN']
    check(sha(arcs[-1]['m01a08'])==book['files']['m01a08']['result'],'Final room')
    for tag,data in zip(LABELS,arcs):
        raw=read(data,1,8)
        views=directions(s,data)
        path=WORK/('matched-'+tag)
        prepare(path,data,views)
        shoot(path,width)
        captures={}
        for k in views:
            captures[k]=luminance(tag,k)
        out[tag]=dict(width=width,cameras=views,image=captures)
        check(len(views)==54,'Camera set')
        print(tag,'dark',sorted(((r['largestDark'],k)for k,r in captures.items()),reverse=True)[:6],
            'oldMask',sum(r['oldMask']for r in captures.values()),'water',[captures[k]['riverPixels']for k in ('overlook','bend','west','eastern')],flush=True)
    check(json.loads(json.dumps(proof(s,raw),default=encode))==book['evidence']['art'],'Render source')
    for name in ('overlook','bend','west','eastern'):
        x=out['Terrace']['image'][name]
        check(x['riverPixels']>400,'Valley')
    a,b,c=[out[k]['image'] for k in LABELS]
    check(c['westtoe']['largestDark']<b['westtoe']['largestDark'],'Contact mask')
    check(abs(c['near']['percentiles'][2]-a['near']['percentiles'][2])<7,'Natural prop')
    check(c['paint']['propPixels']>0,'Source prop')
    check(c['front']['percentiles'][2]>=.80*a['front']['percentiles'][2],'Daylight')
    check(c['front']['percentiles'][2]<=1.16*a['front']['percentiles'][2],'Daylight clipping')
    once(CHECK/'daylight.json',out)
    return out
def page(name,headline,lines):
    # Compose a diagnostic contact sheet directly from the unmodified output
    # of the CPU raster witness. The supplied game screenshot is never edited.
    bg='#0f1a1e';paper='#eff5ef';mid='#aec1c3';mint='#73e4c1';amber='#edbd83'
    w=610;h=366;pad=34;sep=13;title=160;row=h+56;W=3*w+2*pad+2*sep
    board=Image.new('RGB',(W,title+len(lines)*row+68),bg)
    p=ImageDraw.Draw(board)
    def text(x,y,word,size,color=paper,bold=False):
        font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts')+'/'+('segoeuib'if bold else 'segoeui')+'.ttf',size)
        check(p.textlength(word,font=font)<W-x-15,(word,'overflow'))
        p.text((x,y),word,color,font=font)
    text(pad,17,'ANCESTRAL STEPPE     /     AREA 08                                         TERRAIN EDITOR     •     0.12.7',20,mint,True)
    text(pad,44,headline,41,paper,True)
    for c,(label0,color) in enumerate(zip(['Original game','Previous edit   /   Vista','Updated   /   Terrace'],[mid,amber,mint])):
        x=pad+c*(w+sep)
        text(x,110,label0,24,color,True)
        p.rectangle((x,147,x+w-1,150),fill=color)
    for j,(shot,label0,caption) in enumerate(lines):
        y=title+j*row
        for i,tag in enumerate(LABELS):
            x=pad+i*(w+sep)
            with Image.open(WORK/('matched-'+tag)/('8-'+shot+'.png'))as frame:
                board.paste(frame.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y))
        text(pad,y+h+7,label0,21,mint,True)
        text(pad+247,y+h+7,caption,21,paper)
    y=title+row*len(lines)
    p.line((pad,y,W-pad,y),fill='#365359',width=2)
    text(pad,y+16,'LOCAL MODEL PREVIEW    /    Matched camera directions and ground-relative heights. Game weather, effects and final lighting may differ.',19,mid)
    board.save(CHECK/(name+'.jpg'),quality=94,subsampling=0)

def boards():
    page('area08','An open approach to the upper wall',[
          ('front','01    Lower court','The middle shelf now meets the 1,280-unit fighting floor. The single short jump lip stays in the foreground.'),
          ('wall','02    Rock face','The rear climb is intact. The moss and stone continue down to the new foot, with shade along the contact line.'),
          ('overlook','03    River overlook','The outer bank, trees and painted hills keep their original shape. The river is visible from the edge.')])
    page('light','Restoring the original ground colors',[
          ('near','01    Waterfall','The small carcass is part of the original mesh. The bright red patch came from the previous lighting adjustment.'),
          ('paint','02    Ground paint','Two colored ground corners return to their original RGB values of 55, 18 and 3. The prop keeps its original shape.'),
          ('westtoe','03    West return','The former ledge shadow is now below the surface. The floor meets the rear rocks without the exposed black wedge.')])
    page('gates','Travel and the edge of the meadow',[
          ('from6','01    Area 06','The low side opens directly onto the fighting ground. The waterway remains in its original setting.'),
          ('from7','02    Area 07','The high arrival and the landscape seen beyond the crest remain in place.'),
          ('to4','03    Area 04','The tunnel approach stays in shade. The sunny floor is allowed to fade into the doorway.'),
          ('to3','04    Area 03','The path toward the valley keeps its original color family and the low horizon.')])
if __name__=='__main__':
    if '--layout'not in sys.argv:survey(960)
    boards()
