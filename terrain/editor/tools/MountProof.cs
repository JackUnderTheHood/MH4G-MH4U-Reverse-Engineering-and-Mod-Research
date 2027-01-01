using System;
using System.IO;
using System.Linq;
using System.Windows.Media.Imaging;

namespace Terrain {
static partial class AreaProof {
    // The two inspection views follow the physical landmark on each
    // terrain. Keep the lens and angles fixed for all three images.
    static Station Landmark(MountLens lens,string name,bool stock){
        V p=stock?lens.Stock:lens.Edited;
        return new Station(503,p.X,p.Y,p.Z,lens.Yaw,lens.Pitch,lens.Range,name);
    }
    // The control has the revised terrain with colour adaptation disabled.
    static Station[] MountStations(){
        return new[]{
            new Station(503,1510,3700,-2010,13,39,7660,"overview"),
            new Station(503,1530,3000,-660,4,25,3950,"vines"),
            new Station(503,1610,4430,-4080,-11,35,4620,"upper"),
            Landmark(MountLens.Vines[0],"ridge",false),Landmark(MountLens.Pass,"pass",false),
            new Station(505,130,-95,-650,-8,40,4690,"overview"),
            new Station(505,-520,80,-1260,14,18,3150,"bank"),
            new Station(505,1300,100,-2070,-55,25,2910,"east")};
    }
    static void MountViews(Source src,string root){
        var stations=MountStations();
        foreach(int code in new[]{503,505}){
            var room=new AreaPreview(src,AreaChoice.Default(code));
            Confirm(room);
            foreach(var point in stations.Where(k=>k.Code==code)){
                string[] variants={"original","unlit","edited"};
                var scenes=new[]{room.Before,room.Control,room.After};
                for(int i=0;i<3;i++){
                    var camera=point;
                    if(i==0 && point.Caption=="pass")camera=Landmark(MountLens.Pass,"pass",true);
                    if(i==0 && point.Caption=="ridge")camera=Landmark(MountLens.Vines[0],"ridge",true);
                    var image=RenderLight(room,camera,scenes[i],1440,846);
                    var png=new PngBitmapEncoder();
                    png.Frames.Add(BitmapFrame.Create(image));
                    string file=room.Fit.Name+"-"+point.Caption+"-"+variants[i]+".png";
                    using(var stream=File.Open(Path.Combine(root,file),FileMode.CreateNew))png.Save(stream);
                }
            }
        }
    }
    // Reopen the released ARC in the current renderer so the two revisions
    // have identical material decoding, camera, clipping and shading.
    static void Compare03(Source src,string root){
        Bin.Check(packed!=null,"A verified Combined package is required");
        var room=new AreaPreview(src,AreaChoice.Default(503));
        Confirm(room);
        string prior=Path.Combine("exports","Areas-v0.11.0","Combined","Azahar-Steppe081",
            "JPN-Areas-Combined-Steppe081-Azahar","load","mods","000400000011D700","romfs","data","m05a03.arc");
        var bytes=File.ReadAllBytes(prior);
        string sha=Bin.Hash(bytes).ToLowerInvariant();
        Bin.Check(sha=="01abc034f71879f32d7ef37876e40a086a47d499e3ee6f118caa458f97f49ed6",
            "Different 0.11.0 map");
        var older=ArchivedScene(room,new Arc(bytes));
        var staged=ArchivedScene(room,packed["m05a03"]);
        Bin.Check(!older.AreaPieces.Any() && !staged.AreaPieces.Any(),"Unexpected secondary model");
        Console.WriteLine("Prior 0.11.0 ARC  "+sha);
        PassDepth(root,room.Before,older,staged);
        foreach(var station in MountStations().Where(s=>s.Code==503)){
            CompareFrame(room,root,station,"prior",older);
            // A second decode of the staged ARC must reproduce the same frame.
            var first=Pixels(RenderLight(room,station,staged,1440,846));
            Bin.Check(first.SequenceEqual(Pixels(RenderLight(room,station,room.After,1440,846))),
                "Direct ARC preview differs at "+station.Caption);
        }
        Console.WriteLine("Matched 5 current perspectives after reading the staged model again");
        string[] details={"west","bend","east","crest"};
        for(int j=0;j<details.Length;j++){
            string name=details[j];
            var lens=MountLens.Vines[j+1];
            var position=Landmark(lens,name,false);
            CompareFrame(room,root,position,"prior",older);
            CompareFrame(room,root,Landmark(lens,name,true),"original",room.Before);
            CompareFrame(room,root,position,"unlit",room.Control);
            CompareFrame(room,root,position,"edited",room.After);
        }
        Console.WriteLine("PASS   9 previous views, 4 new camera triplets, 21 images");
    }
    // Compare occupancy and forward depth. Sky pixels have zero depth.
    // Align to the landmark, translating the retail camera with the ramp.
    static float[] EyeDepth(Station at,Scene scene){
        var view=new Renderer{HideSelection=true,BaseLight=true,ShowGround=false};
        view.Cam.Pivot=at.Target;
        view.Cam.Pitch=at.Pitch;
        view.Cam.Yaw=at.Yaw;
        view.Cam.Distance=at.Range;
        view.Render(scene,1440,846);
        return view.Depth;
    }
    static void PassDepth(string root,Scene original,Scene prior,Scene edited){
        var pass=Landmark(MountLens.Pass,"pass",false);
        var model=EyeDepth(Landmark(MountLens.Pass,"pass",true),original);
        var old=EyeDepth(pass,prior);
        var result=EyeDepth(pass,edited);
        var c=new Camera{Pivot=pass.Target,Yaw=pass.Yaw,Pitch=pass.Pitch,Distance=pass.Range};
        c.Set(1440,846);
        long core=0,lostOld=0,lostNew=0,rigidOld=0,rigidNew=0;
        var misses=new System.Collections.Generic.List<string>{"pixelX,pixelY,x,y,z"};
        long reference=0,recovered=0,formerlyMissing=0,missing=0,stable=0,stableOld=0,extra=0,extraOld=0;
        for(int i=0;i<model.Length;i++){
            if(model[i]==0){
                if(old[i]>0)extraOld++;
                if(result[i]>0)extra++;
                continue;
            }
            reference++;
            V ray=c.Ray(i%1440+.5f,i/1440+.5f);
            V point=c.Eye+ray*(1f/(model[i]*ray.Dot(c.Forward)));
            if(result[i]==0){
                misses.Add(String.Format("{0},{1},{2:F3},{3:F3},{4:F3}",i%1440,i/1440,point.X,point.Y,point.Z));
            }
            // SIS landing, threshold and the stone run beyond the threshold.
            if(point.X>=-4000 && point.X<=800 && point.Z<=-6660 && point.Z>=-14800 &&
                point.Y>=3500 && point.Y<=5100){
                core++;
                if(old[i]==0)lostOld++;
                else if(Math.Abs(1.0/old[i]-1.0/model[i])<=5)rigidOld++;
                if(result[i]==0)lostNew++;
                else if(Math.Abs(1.0/result[i]-1.0/model[i])<=5)rigidNew++;
            }
            if(old[i]==0){
                formerlyMissing++;
                if(result[i]>0)recovered++;
            }else if(Math.Abs(1.0/old[i]-1.0/model[i])<=5)stableOld++;
            if(result[i]==0)missing++;
            else if(Math.Abs(1.0/result[i]-1.0/model[i])<=5)stable++;
        }
        Console.WriteLine("PassDepth   reference {0}   missing {1} -> {2}   recovered {3}   extra {4} -> {5}   within5 {6} -> {7}",
            reference,formerlyMissing,missing,recovered,extraOld,extra,stableOld,stable);
        Console.WriteLine("PassCore   reference {0}   missing {1} -> {2}   within5 {3} -> {4}",
            core,lostOld,lostNew,rigidOld,rigidNew);
        File.WriteAllLines(Path.Combine(root,"sightlines.csv"),misses);
        Bin.Check(core>383000 && lostNew<1200 && rigidNew>324000,"Pass coverage");
        Bin.Check(missing<formerlyMissing && stable>stableOld,"Pass view drift");
    }
    static byte[] Pixels(BitmapSource source){
        var raw=new byte[4*source.PixelWidth*source.PixelHeight];
        source.CopyPixels(raw,source.PixelWidth*4,0);
        return raw;
    }
    static void CompareFrame(AreaPreview room,string root,Station point,string version,Scene scene){
        var image=RenderLight(room,point,scene,1440,846);
        var png=new PngBitmapEncoder();
        png.Frames.Add(BitmapFrame.Create(image));
        string file=room.Fit.Name+"-"+point.Caption+"-"+version+".png";
        using(var stream=File.Open(Path.Combine(root,file),FileMode.CreateNew))png.Save(stream);
    }
}
}
