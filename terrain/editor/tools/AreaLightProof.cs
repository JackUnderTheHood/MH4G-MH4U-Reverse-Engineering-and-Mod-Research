using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static partial class AreaProof {
    sealed class Station {
        public readonly int Code;
        public readonly V Target;
        public readonly float Yaw,Pitch,Range;
        public readonly string Caption;
        public Station(int code,float x,float y,float z,float yaw,float pitch,float dist,string note){
            Code=code;Target=new V(x,y,z);Yaw=yaw*.0174532925f;Pitch=pitch*.0174532925f;Range=dist;Caption=note;
        }
    }
    // These are editor coordinates inferred from the user's views.
    // They are neither a camera trace nor a reconstruction of game pixels.
    static Station[] Review(int stage){
        if(stage==4)return new[]{
            new Station(403,60,1210,1600,-32,13,900,"Retired ice wall on the central route"),
            new Station(409,1590,2830,2240,156,19,1070,"Filled depression and the central jump"),
            new Station(409,1210,2810,3140,160,14,1020,"Join on the approach to Area 03")};
        if(stage==2)return new[]{
            new Station(201,1380,1330,360,-66,12,650,"Foot of the climb"),
            new Station(208,-1578,2770,-306,-60,10,550,"Two footholds below the high ledge"),
            new Station(209,-370,195,-3180,-126,10,520,"Near step level with the shore, rear bank retained")};
        if(stage==15)return new[]{
            new Station(1501,1100,1390,250,-60,12,525,"Approach to the climb"),
            new Station(1502,581,52,-983,149,10,620,"Dry channel and both rocky banks"),
            new Station(1508,-1578,2770,-306,-60,9,550,"Both lower steps and the high ledge")};
        return new[]{
            new Station(stage*100+2,589,-431,2071,180,9,680,"Ruin foundations beyond the sand"),
            new Station(stage*100+4,-1450,270,-1400,22,10,520,"Lowered mining shelf and cave opening"),
            new Station(stage*100+4,922,260,1523,90,9,650,"East approach and upper ledge")};
    }

    // The same renderer reads both versions. Only use stations without
    // moving posts. Resolve secondary models in the matching SDL frame.
    static Scene Prior(AreaPreview q){
        var a=q.Fit;
        var file=Path.Combine("exports/Areas-v0.10.0/Combined/Azahar-Stock/JPN-Areas-Combined-Stock-Azahar",
            "load/mods/000400000011D700/romfs/data",a.Name+".arc");
        return ArchivedScene(q,new Arc(File.ReadAllBytes(file)));
    }
    static Scene ArchivedScene(AreaPreview q,Arc arc){
        var a=q.Fit;
        var world=q.After.Preview(a);
        world.Visual=arc;
        Func<string,Model> part=name=>{
            var entry=arc.Find(Entry.MOD,name);
            Bin.Check(entry!=null,"Missing prior scene member "+name);
            var model=new Model(arc.Raw(entry),entry);
            model.Materials(arc,true);
            return model;
        };
        var gain=a.Model.Lighting.ReferenceGain;
        var main=world.Surface=part(a.Name+"d");
        main.Lighting=TerrainLighting.AreaDisplay(world,main,gain);
        world.AreaPieces=q.After.AreaPieces.Select(current=>{
            var leaf=current.Member.Leaf;
            var other=part(leaf);
            var pivot=a.SceneryPivot(leaf);
            for(int i=0;i<other.Original.Length;i++)other.Original[i]+=pivot;
            other.Reset();
            if(AreaFit.IsFollower(leaf))other.Lighting=TerrainLighting.AreaDisplay(world,other,gain);
            return other;
        }).ToArray();
        return world;
    }
    static BitmapSource RenderLight(AreaPreview q,Station station,Scene scene,int w,int h){
        var view=new Renderer{HideSelection=true,BaseLight=true,ShowGround=false};
        var c=view.Cam;
        if(station==null){
            V before,after;
            AreaPanel.FieldCamera(q,c,out before,out after);
        }else{
            c.Pivot=station.Target;c.Pitch=station.Pitch;c.Yaw=station.Yaw;c.Distance=station.Range;
        }
        view.Render(scene,w,h);
        return view.Bitmap;
    }
    static void LightSheet(string root,int stage,int index,AreaPreview[] rows,bool previous){
        var stations=previous?Review(stage):null;
        int w=previous?720:610,h=previous?366:304;
        int x=30,right=x+w+16,width=right+w+30, height=176+(h+52)*rows.Length;
        var panel=new DrawingVisual();
        using(var g=panel.RenderOpen()){
            g.DrawRectangle(Ink(0x10171f),null,new Rect(0,0,width,height));
            Label(g,x,18,previous?"TERRAIN EDITOR     /     JPN     /     PATCH COMPARISON":"TERRAIN EDITOR     /     JPN     /     LIGHTING     /     "+FlightExport.Revision,15,0x8bcfba,true);
            Label(g,x-1,39,AreaCatalog.Stage(stage),30,0xf0f3f6,true);
            Label(g,x,88,previous?"0.10.0":"Edited ground   /   base colours",19,0xc0cdd5,true);
            Label(g,right,88,previous?FlightExport.Revision:"Edited ground   /   adjusted shading",19,0x8addc0,true);
            int y=122;
            for(int i=0;i<rows.Length;i++){
                var q=rows[i];var a=q.Fit;
                var cam=previous?stations[i]:null;
                var left=RenderLight(q,cam,previous?Prior(q):q.Control,w,h);
                var result=RenderLight(q,cam,q.After,w,h);
                g.DrawImage(left,new Rect(x,y,w,h));g.DrawImage(result,new Rect(right,y,w,h));
                Label(g,x,y+h+7,"Area "+a.Number.ToString("00"),18,0xf3c88a,true);
                Label(g,x+98,y+h+8,previous?cam.Caption:a.Painted+" ground and rim vertices    /    "+
                    a.Ambient.Static+" scenery vertices    /    "+a.PairedPaint+" layer blends",16,0xc6d2df);
                y+=h+52;
            }
            Label(g,x,height-38,"Fixed editor cameras. The game handles moving effects, reflections, opacity and live lighting.",15,0x96aaba);
        }
        Save(root,(previous?"review-":"shade-")+AreaCatalog.Name(stage,0)+(previous?"":"-"+index),panel,width,height);
    }
}
}
