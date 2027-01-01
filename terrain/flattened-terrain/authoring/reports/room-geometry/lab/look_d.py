"""Software-only camera viewer for the normal terrain compiler."""
from pathlib import Path
import os, subprocess
from PIL import Image, ImageDraw, ImageFont
BASE=Path(__file__).resolve().parents[3]
WORK=BASE/'local/normal-terrain-views'
HERE=Path(__file__).resolve().parent
BIN=WORK/'tools'


def tools(survey=False):
    BIN.mkdir(parents=True,exist_ok=True)
    framework=Path(os.environ['WINDIR'])/'Microsoft.NET'/'Framework64'/'v4.0.30319'
    libs=['System.Core','System.Web.Extensions','System.Drawing','System.Windows.Forms',
          'System.IO.Compression','System.IO.Compression.FileSystem','System.Xaml']
    deps=[k+'.dll' for k in libs]+[str(framework/'WPF'/(k+'.dll')) for k in ['WindowsBase','PresentationCore','PresentationFramework']]
    sources=[str(p) for p in sorted((BASE/'src').glob('*.cs'))]
    main='SurveyScene' if survey else 'TrailWitness'
    if survey:
        sources.append(str(HERE/'SurveyScene.cs'))
    out=BIN/(main+'.exe')
    subprocess.run([str(framework/'csc.exe'),'/nologo','/optimize+','/platform:x64','/codepage:65001',
                    '/warn:4','/target:exe','/main:Terrain.'+main,'/out:'+str(out),
                    *['/r:'+k for k in deps],str(HERE/'TrailWitness.cs'),*sources],check=True)
    return out

def panel(where,host,keys,file,cols=4,w=330,suffix='.png'):
    h=int(w*.6)
    n=(len(keys)+cols-1)//cols
    out=Image.new('RGB',(w*cols,h*n),'#080e12')
    pen=ImageDraw.Draw(out)
    font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/'consola.ttf'),13)
    for i,id in enumerate(keys):
        with Image.open(where/(str(host)+'-'+id+suffix)) as im:
            x,y=i%cols*w,i//cols*h
            out.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
            pen.text((x+8,y+5),id,fill='white',font=font,stroke_width=2,stroke_fill='#081318')
    out.save(file)
