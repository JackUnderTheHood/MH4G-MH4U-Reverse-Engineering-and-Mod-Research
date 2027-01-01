using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static class BuildWestBank {
    [STAThread] static int Main(string[] args){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            new Application();
            var source=Source.Default(Profile.All[0]);
            string dest=Path.GetFullPath(args[0]),baseline=Path.GetFullPath(args[1]);
            Output.Guard(source,dest);
            Bin.Check(source.Verified && source.Game.Region=="JPN","Verified Japanese source required");
            Bin.Check(!Directory.Exists(dest) && !File.Exists(dest),"Choose a fresh directory");
            var p=FieldProject.Read(Path.Combine(baseline,"Steppe.mhfield"));
            Bin.Check(p.Revision=="0.8.1" && p.Format=="MH4T/field/2" &&
                p.Areas.Single(a=>a.Area=="m01a04").Light.Enabled,"Select the Lit04 predecessor");
            p.UpgradeTerraces();
            Directory.CreateDirectory(dest);
            var app=typeof(FieldLayout).Assembly;
            var packs=new List<object>();
            var images=new List<object>();
            if(args.Length==3){
                string folder=Path.GetDirectoryName(args[2]);
                Bin.Check(Directory.GetFiles(folder,"JPN-*.zip").Single()==args[2] &&
                    FieldProject.Read(Path.Combine(folder,"Steppe.mhfield")).Digest()==p.Digest(),
                    "VerifyPack requires the JPN Lit04 upgrade");
                images.AddRange(FieldSheets.BankComparison(source,baseline,folder,dest,p));
            }else{
                var lib=new SourceLibrary();lib.Remember(source);
                var cache=new Dictionary<string,FieldLayout>();
                foreach(var choice in new[]{p,FieldProject.Adaptive(4,6,7,8,9)})
                    foreach(bool luma in new[]{false,true}){
                        string dir=Output.Fields(source,lib,choice,dest,true,luma,null,cache);
                        Console.WriteLine("Read back   "+Path.GetFileName(dir));
                        packs.Add(new{pack=Path.GetFileName(dir),sha256=Bin.Hash(File.ReadAllBytes(Path.Combine(dir,"fields.json")))});
                    }
            }
            File.WriteAllText(Path.Combine(dest,"bank.json"),Bin.Json(new{version=app.GetName().Version.ToString(),
                editorSha256=Bin.Hash(File.ReadAllBytes(app.Location)),packs=packs,views=images}));
            Console.WriteLine("PASS   "+dest);return 0;
        }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
static partial class FieldSheets {
    internal static IEnumerable<object> BankComparison(Source s,string previous,string staged,string folder,FieldProject plan){
        var before=CrossingView(s,previous,true);
        var after=CrossingView(s,staged,true);
        var unlit=plan.Copy();
        var a=unlit.Areas.Single(r=>r.Area=="m01a04");
        unlit.SetLight(a,LightOptions.Off);
        var control=FieldLayout.Open(s,a);
        Bin.Check(after.Lighting.Changed>0,"Empty light pass");
        foreach(var pair in after.Level.Physical)
            foreach(var side in new[]{before,control})Bin.Check(pair.Value.Bytes.SequenceEqual(side.Level.Physical[pair.Key].Bytes),
                "Bank altered collision");
        foreach(var pair in after.Level.OutputModels)
            Bin.Check(pair.Value.SequenceEqual(control.Level.OutputModels.Single(t=>t.Key.Id==pair.Key.Id).Value),
                "Lighting control geometry drift");
        yield return BankSheet(before,after,folder,false);
        yield return BankSheet(control,after,folder,true);
    }
    static object BankSheet(FieldLayout left,FieldLayout right,string dest,bool light){
        var fields=new[]{new FieldPreview(left){TerrainOnly=false},new FieldPreview(right){TerrainOnly=false}};
        string[] caption={"Road to Area 02","Roots and rock shelf","View from the threshold"};
        var road=FieldDetail.For(4,true).Single(v=>v.Name=="02 bank");
        var stations=new[]{road.Eye,new V(-2100,67,320),new V(-4110,75,1200)};
        var yaw=new[]{road.Yaw,-3f,-3.43f};
        var pitch=new[]{road.Pitch,-.06f,-.12f};
        var stats=new List<object>();var sheet=new DrawingVisual();
        using(var d=sheet.RenderOpen()){
            Box(d,0,0,1320,1256,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA 04",32,18,18,Edited,true);
            Text(d,"JPN    1.2     /     DESKTOP PREVIEW",1288,18,16,Sub,true,true);
            Text(d,light?"Lighting on the restored slope":"The bank under the fallen tree",30,43,33,Ink,true);
            Text(d,light?"0.8.2     /     LIGHTING PASS OFF":"0.8.1     /     PREVIOUS",32,103,16,Stock,true);
            Text(d,"0.8.2     /     STAGED",670,103,16,Edited,true);
            for(int j=0;j<stations.Length;j++){
                int y=137+j*355;
                Box(d,32,y,1256,35,Panel);
                Text(d,caption[j],44,y+3,19,Ink,true);
                Renderer first=null;
                for(int i=0;i<2;i++){
                    var cam=new Camera{Yaw=yaw[j],Pitch=pitch[j],Distance=1000};
                    cam.Set(1236,600);cam.Pivot=stations[j]+cam.Forward*1000;
                    var r=new Renderer{Field=fields[i],Cam=cam,ShowGround=false,HideSelection=true};
                    r.Render(fields[i].Layout.World,1236,600);
                    d.DrawImage(r.Bitmap,new Rect(32+638*i,y+35,618,300));
                    if(i==0){first=r;continue;}
                    int diff=first.Pixels.Zip(r.Pixels,(a,b)=>a!=b).Count(b=>b);
                    Bin.Check(diff>0,"No change in "+caption[j]);
                    stats.Add(new{station=caption[j],eye=new[]{stations[j].X,stations[j].Y,stations[j].Z},yaw=yaw[j],pitch=pitch[j],changed=diff});
                }
            }
            Text(d,"Identical cameras and collision. The desktop renderer estimates the scene. Game lighting and occlusion require a field check.",32,1208,16,Sub);
        }
        string file=light?"bank-lighting.png":"bank-comparison.png";
        var bmp=new RenderTargetBitmap(1320,1256,96,96,PixelFormats.Pbgra32);
        bmp.Render(sheet);
        var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(bmp));
        string path=Path.Combine(dest,file);
        using(var fs=new FileStream(path,FileMode.CreateNew))enc.Save(fs);
        return new{file=file,sha256=Bin.Hash(File.ReadAllBytes(path)),shots=stats};
    }
}
}
