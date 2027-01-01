using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static class BuildFord {
    [STAThread] static int Main(string[] args){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            new Application();
            FieldSheets.Ford(args[0],Path.GetFullPath(args[1]));
            return 0;
        }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}

static partial class FieldSheets {
    static FieldLayout FordView(Source source,FieldProject p){
        return FieldLayout.Open(source,p.Areas.Single(a=>a.Area=="m01a04"));
    }
    static void ProbeFord(FieldLayout l){
        var d=l.Lighting.Colors;
        Console.WriteLine("model {0} v {1} i {2} t {3} ib {4}",d.Length,Bin.I(d,12),Bin.I(d,16),Bin.I(d,20),Bin.I(d,60));
        foreach(var pair in l.Level.Physical){
            d=pair.Value.Bytes;
            Console.WriteLine("{0} {1},{2},{3},{4},{5},{6}",pair.Key,d.Length,Bin.H(d,16),Bin.H(d,18),Bin.I(d,20),Bin.I(d,24),Bin.I(d,28));
        }
        foreach(var item in l.Gathering.Sites)Console.WriteLine("{0} {1} {2}",item.Label,item.Position,item.After);
    }
    static void VerifyFord(FieldLayout field,string path,string region){
        var l=field.Level;
        var saved=FieldProject.Read(Path.Combine(path,"Steppe.mhfield"));
        Bin.Check(saved.Areas.Single(a=>a.Area=="m01a04").OpenFord && !l.RaisedBridge && l.OpenFord,"Wrong crossing");
        using(var zip=ZipFile.OpenRead(Directory.GetFiles(path,region+"-*.zip").Single())){
            foreach(var c in l.Physical.Values)
                Bin.Check(c.Bytes.SequenceEqual(Read(zip,c.Member,"m01")),"SBC read-back "+c.Member.Id);
            foreach(var pair in l.Span.Scripts.Concat(l.Span.LocalScripts).Concat(l.OutputModels)){
                bool main=pair.Key.Leaf=="m01a04d";
                byte[] expected=main?field.Lighting.Colors:pair.Value;
                Bin.Check(expected.SequenceEqual(Read(zip,pair.Key,"m01a04")),"Room read-back "+pair.Key.Id);
                if(!main && !l.Span.LocalScripts.ContainsKey(pair.Key))
                    Bin.Check(expected.SequenceEqual(Read(zip,pair.Key,"m01")),"Stage read-back "+pair.Key.Id);
            }
        }
    }
    static void FordSheet(FieldLayout before,FieldLayout after,string path){
        var views=FieldDetail.For(4,false,true);
        var old=new FieldPreview(before){TerrainOnly=false};
        var open=new FieldPreview(after){TerrainOnly=false};
        string[] names={"Ford","Stream","East bank","West bank"};
        var sheet=new DrawingVisual();
        int width=1520,height=1580;
        using(var d=sheet.RenderOpen()){
            Box(d,0,0,width,height,Paper);
            Text(d,"ANCESTRAL STEPPE     /     AREA 04",36,23,17,Edited,true);
            Text(d,"FIELD STUDY     /     0.12.4     /     EDITOR PREVIEW",1484,24,15,Sub,true,true);
            Text(d,"A level crossing through the stream",34,48,35,Ink,true);
            Text(d,"PREVIOUS     /     RAISED BRIDGE",36,116,16,Stock,true);
            Text(d,"REVISED     /     PERMANENT FORD",772,116,16,Edited,true);
            for(int i=0;i<names.Length;i++){
                var shot=views.Single(f=>f.Name==names[i]);
                int y=151+i*350;
                Box(d,36,y,1448,34,Panel);
                Text(d,shot.Caption,48,y+4,17,Ink,true);
                int[] pixels=null;
                for(int k=0;k<2;k++){
                    var f=k==0?old:open;
                    var r=new Renderer{Field=f,Cam=shot.View(),HideSelection=true,ShowGround=false};
                    r.Render(f.Layout.World,1424,590);
                    if(k==0)pixels=r.Pixels.ToArray();
                    else{
                        Bin.Check(pixels.Zip(r.Pixels,(a,b)=>a!=b).Count(b=>b)>480,"No visible crossing change at "+shot.Name);
                        open.EastUp=false;open.WestUp=false;
                        var test=new Renderer{Field=f,Cam=shot.View(),HideSelection=true,ShowGround=false};
                        test.Render(f.Layout.World,1424,590);
                        Bin.Check(test.Pixels.SequenceEqual(r.Pixels),"A span toggle affected the ford view");
                        open.EastUp=true;open.WestUp=true;
                    }
                    d.DrawImage(r.Bitmap,new Rect(36+736*k,y+34,712,295));
                }
            }
            Text(d,"Matched cameras and room assets. The game supplies water animation, lighting and effects.",36,1543,16,Sub);
        }
        var bitmap=new RenderTargetBitmap(width,height,96,96,PixelFormats.Pbgra32);
        bitmap.Render(sheet);
        var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(bitmap));
        using(var s=new FileStream(path,FileMode.CreateNew))enc.Save(s);
    }
    public static void Ford(string mode,string dest){
        var source=Source.Default(Profile.All[0]);
        string baseline=Directory.GetDirectories("exports/Steppe-Fields-v0.8.2","*-Bank-Lit04-Azahar-all").Single();
        var old=FieldProject.Read(Path.Combine(baseline,"Steppe.mhfield"));
        Bin.Check(old.Revision=="0.8.2","Require the raised bank baseline");
        var focused=old.Copy();focused.UpgradeTerraces();
        var after=FordView(source,focused);
        if(mode=="probe"){ProbeFord(after);return;}
        bool check=mode=="check",draft=mode=="draft";
        Output.Guard(source,dest);
        if(!check)Bin.Check(!Directory.Exists(dest) && !File.Exists(dest),"Select a fresh folder");
        var lib=new SourceLibrary();lib.Remember(source);
        var rows=new List<object>();
        foreach(var p in new[]{focused,FieldProject.Adaptive(4,6,7,8,9)}.Take(draft?1:2)){
            foreach(bool luma in new[]{false,true}.Take(draft?1:2)){
                string path=check?Directory.GetDirectories(dest,"*-Ford04-"+(p==focused?"Lit04":"Lit")+"-"+(luma?"Luma3DS":"Azahar")+"-all").Single():
                    Output.Fields(source,lib,p,dest,!draft,luma);
                Bin.Check(FieldProject.Read(Path.Combine(path,"Steppe.mhfield")).Digest()==p.Digest(),"Ford project digest");
                foreach(var game in Profile.All.Take(draft?1:3)){
                    var field=game==Profile.All[0]?after:FordView(Source.Default(game),p);
                    VerifyFord(field,path,game.Region);
                }
                Console.WriteLine("Verified   "+Path.GetFileName(path));
                rows.Add(new{pack=Path.GetFileName(path),sha256=Bin.Hash(File.ReadAllBytes(Path.Combine(path,"fields.json")))});
            }
        }
        var app=typeof(FieldLayout).Assembly;
        var manifest=Bin.Json(new{version=app.GetName().Version.ToString(),editorSha256=Bin.Hash(File.ReadAllBytes(app.Location)),
            oldPlan=old.Digest(),newPlan=focused.Digest(),packs=rows});
        string record=Path.Combine(dest,"ford.json");
        if(!check){
            File.WriteAllText(record,manifest);
            FordSheet(FordView(source,old),after,Path.Combine(dest,"ford.png"));
        }
        else Bin.Check(File.ReadAllText(record)==manifest,"Ford manifest changed");
    }
}
}
