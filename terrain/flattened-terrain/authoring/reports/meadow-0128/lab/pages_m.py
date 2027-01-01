"""Export matched model views for the field reviewer."""
from base_m import *
def page(name,headline,lines):
    # Compose a diagnostic contact sheet directly from the unmodified output
    # of the CPU raster witness. The supplied game screenshot is never edited.
    bg='#0f1a1e';paper='#eff5ef';mid='#aec1c3';mint='#73e4c1';amber='#edbd83'
    w=812;h=487;pad=34;sep=13;title=160;row=h+56;W=2*w+2*pad+sep
    board=Image.new('RGB',(W,title+len(lines)*row+68),bg)
    p=ImageDraw.Draw(board)
    def text(x,y,word,size,color=paper,bold=False):
        font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts')+'/'+('segoeuib'if bold else 'segoeui')+'.ttf',size)
        check(p.textlength(word,font=font)<W-x-15,(word,'overflow'))
        p.text((x,y),word,color,font=font)
    text(pad,17,'ANCESTRAL STEPPE     /     AREA 08                                         TERRAIN EDITOR     •     0.12.8',20,mint,True)
    text(pad,44,headline,41,paper,True)
    for c,(label0,color) in enumerate(zip(['Previous   /   Terrace 0.12.7','Revised   /   Meadow 0.12.8'],[amber,mint])):
        x=pad+c*(w+sep)
        text(x,110,label0,24,color,True)
        p.rectangle((x,147,x+w-1,150),fill=color)
    for j,(shot,label0,caption) in enumerate(lines):
        y=title+j*row
        for i,tag in enumerate(('Terrace','Meadow')):
            x=pad+i*(w+sep)
            with Image.open(WORK/('study-'+tag)/('8-'+shot+'.png'))as frame:
                board.paste(frame.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y))
        text(pad,y+h+7,label0,21,mint,True)
        text(pad+247,y+h+7,caption,21,paper)
    y=title+row*len(lines)
    p.line((pad,y,W-pad,y),fill='#365359',width=2)
    text(pad,y+16,'LOCAL MODEL PREVIEW    /    Matched camera directions and ground-relative heights. Game weather, effects and final lighting may differ.',19,mid)
    board.save(CHECK/(name+'.jpg'),quality=94,subsampling=0)


def pages():
    page('comparison','Light across the short jump',[
        ('test-player','01    Near approach','The pale stone patch and the diagonal strip both came from the former step. The small jump stays in place.'),
        ('test-left','02    From the left','Low-frequency sun and shade now run across the old material boundary. The passage stays darker than the court.'),
        ('test-reverse','03    Reverse view','The meadow runs back toward the unaltered river overlook. Off-path rocks and the fallen wood keep their original surfaces.')])
    page('perimeter','The edge of the fighting ground',[
        ('test-high','01    Upper view','The outer stone ring, the climb and the waterfall frame the brighter center.'),
        ('upper','02    Higher landing','The lighting correction stops below the high landing. Existing trails and targets stay in place.'),
        ('westtoe','03    Rear wall','The continuous moss wall still reaches the floor. The former shadow mask stays below ground.'),
        ('near','04    Waterfall','The small original prop and its two ground paint samples keep the colors approved for Terrace.')])
if __name__=='__main__':pages()
