using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed partial class Scene {
    internal Model[] AreaPieces;
    internal Scene Preview(AreaFit fit,bool control=false){
        // The view is read only. Reparse the encoded mesh to include added
        // triangles, inserted material groups and the baked colour bytes.
        var result=(Scene)MemberwiseClone();
        result.Layers=fit.Physical;
        result.Ground=result.Layers["g00"];result.Shell=result.Layers["g00-shell"];
        result.Surface=new Model(control?fit.Control:fit.Visual,Surface.Member);
        result.Surface.Materials(Visual,true);
        result.Surface.Lighting=TerrainLighting.AreaDisplay(result,result.Surface,fit.Model.Lighting.ReferenceGain);
        return result;
    }
}
sealed class AreaPreview {
    internal readonly string Key;
    internal readonly AreaFit Fit;
    internal readonly Scene Before,After,Day,Control;
    internal readonly bool[] OldFaces,NewFaces,DayFaces;
    internal readonly V[][] Ledges;
    internal readonly V OldCenter,NewCenter;
    internal readonly float Extent;
    static Model Local(Arc arc,string name,V shift,byte[] replacement=null,Arc visual=null){
        var e=arc.Find(Entry.MOD,name);var m=new Model(replacement??arc.Raw(e),e);
        m.Materials(arc,true);
        if(visual!=null && m.Groups.All(g=>g.Texture==null))m.Materials(visual,true);
        for(int i=0;i<m.Points.Length;i++)m.Original[i]+=shift;
        m.Reset();return m;
    }
    static bool[] Mask(Collision c,AreaSurface surface){
        var flags=new bool[c.Faces.Length];
        foreach(int i in surface.SourceFaces)flags[i]=true;
        return flags;
    }
    internal AreaPreview(Source source,AreaChoice c){
        var recipe=c.Copy();recipe.Include=true;
        Key=Bin.Json(recipe.Fields());
        Fit=recipe.Fit(source,true);
        Before=new Scene(source,Fit.World.Area);
        AreaCatalog.Check(Before,Fit.Stage,Fit.Number);
        Before.Surface.Materials(Before.Visual,true);
        float gain=Fit.Model.Lighting.ReferenceGain;
        Before.Surface.Lighting=TerrainLighting.AreaDisplay(Before,Before.Surface,gain);
        Control=Before.Preview(Fit,true);
        After=Before.Preview(Fit);
        Before.AreaPieces=Fit.PieceBases.Select(p=>Local(Before.Shared,p.Key,p.Value)).ToArray();
        After.AreaPieces=Fit.PieceBases.Select(p=>Local(After.Shared,p.Key,p.Value+Fit.PieceMoves[p.Key])).ToArray();
        if(Fit.Pillar!=null){
            string leaf=Fit.Pillar.Member.Leaf;
            Before.AreaPieces=Fit.Posts.Select(p=>Local(Before.Shared,leaf,p,visual:Before.Visual)).ToArray();
            After.AreaPieces=Fit.Posts.Select(p=>Local(After.Shared,leaf,p,Fit.Pillar.Bytes,After.Visual)).ToArray();
        }
        if(Fit.Code==1509){
            var rocks=new List<Model>();
            for(int i=1;i<=2;i++){
                string group="m15a09d-k";
                var ctrl=Before.Shared.Raw(Before.Shared.Find(AreaFit.SceneTracks,group+"0"+i));
                for(int j=0;j<3;j++){
                    int at=2176+240*j;
                    V pivot=V.Read(ctrl,at);
                    Bin.Check(pivot.Equals(V.Read(ctrl,at+16)),"Unknown rock track");
                    rocks.Add(Local(Before.Shared,group+i+j,pivot));
                }
            }
            Before.AreaPieces=After.AreaPieces=rocks.ToArray();
        }
        if(Fit.Dunes && Fit.Number==10){
            string key=Fit.Name+"d-k00";
            var ctrl=Before.Shared.Raw(Before.Shared.Find(AreaFit.SceneTracks,key));
            V p=V.Read(ctrl,1616);
            Bin.Check(p.DistanceXZ(new V(1860,450,-1780))<1,"Unknown shelf stone");
            Before.AreaPieces=After.AreaPieces=new[]{Local(Before.Shared,key,p)};
        }
        Control.AreaPieces=After.AreaPieces.Concat(Fit.ControlPieces.Select(m=>Local(Control.Visual,m.Member.Leaf,Fit.SceneryPivot(m.Member.Leaf),m.Bytes))).ToArray();
        Before.AreaPieces=Before.AreaPieces.Concat(Fit.Scenery.Select(m=>Local(Before.Visual,m.Member.Leaf,Fit.SceneryPivot(m.Member.Leaf)))).ToArray();
        After.AreaPieces=After.AreaPieces.Concat(Fit.Scenery.Select(m=>Local(After.Visual,m.Member.Leaf,Fit.SceneryPivot(m.Member.Leaf),m.Bytes))).ToArray();
        if(Fit.Dunes && Fit.Number==2){
            string name=Fit.Name+"d-c00";
            var horizon=Local(Before.Visual,name,Fit.SceneryPivot(name));
            Before.AreaPieces=Before.AreaPieces.Concat(new[]{horizon}).ToArray();
            After.AreaPieces=After.AreaPieces.Concat(new[]{horizon}).ToArray();
            Control.AreaPieces=Control.AreaPieces.Concat(new[]{horizon}).ToArray();
        }
        foreach(var scene in new[]{Before,After,Control})
            foreach(var piece in scene.AreaPieces)if(AreaFit.IsFollower(piece.Member.Leaf))
                piece.Lighting=TerrainLighting.AreaDisplay(scene,piece,gain);
        OldFaces=Mask(Before.Ground,Fit.Code==503?AreaFit.MountSurface(Before.Ground):Fit.Floor);
        NewFaces=Mask(After.Ground,Fit.Final);
        if(Fit.Code==1807){
            Day=new Scene(source,source.Areas.Single(a=>a.Id=="m17a07"));
            Bin.Check(Day.Shared.Sha==AreaCatalog.DayReference(source).Sha && Day.Visual.Sha==(source.Game.Region=="JPN"?
                "87b08ae5bc256b14748c66f0b090d44b0f2262c3d0d1c6e5087252fa863d7335":
                "444c8776fb6016116492ac7a33caf0a000dbbefb990255aa9307f621ee77ea68"),"Day 07 preview reference mismatch");
            Day.Surface.Materials(Day.Visual,true);
            Day.Surface.Lighting=new TerrainLighting(Day,LightOptions.Off,areaSet:true,previewGain:1);
            Day.AreaPieces=new[]{Local(Day.Shared,"m17a07d-s00",new V(-370,0,2310))};
            // Build a display-only compound mesh. Never write it to m17.
            var g=Day.Ground;var sheet=Fit.Cover;int k=g.Points.Length;
            g.Original=g.Original.Concat(sheet.Original).ToArray();g.Reset();
            g.Faces=g.Faces.Concat(sheet.Faces.Select(t=>new Tri(k+t.A,k+t.B,k+t.C,0))).ToArray();
            DayFaces=g.Faces.Select(t=>t.Cross(g.Original).Y>0).ToArray();
        }
        var ledges=new List<V[]>();
        if(Fit.Jump!=null){
            V top=Fit.Jump.High[Fit.Jump.High.Length/2],before=top;
            before.Y=Fit.Floor.At(top).Y;ledges.Add(new[]{before,top});
        }
        foreach(var pair in Fit.Banks()){
            V p=Fit.Ground.Original[pair[1]],q=Fit.Ground.Points[pair[1]];
            if(ledges.All(v=>v[1].DistanceXZ(q)>720))ledges.Add(new[]{p,q});
        }
        Ledges=ledges.ToArray();
        var pts=Fit.Floor.Nodes.Select(i=>Fit.Ground.Original[i]).ToArray();
        V lo=pts.Aggregate(V.Min),hi=pts.Aggregate(V.Max);
        V center=(lo+hi)*.5f;center.Y=Fit.Datum;
        var sample=Fit.Floor.At(center);
        OldCenter=new V(center.X,sample.Y,center.Z);NewCenter=new V(center.X,sample.Target,center.Z);
        Extent=Math.Max(hi.X-lo.X,hi.Z-lo.Z);
    }
}
}
