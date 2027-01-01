using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed partial class AreaFit {
    internal IEnumerable<int[]> Banks(){return steps.Concat(cliffs);}
}
static partial class Output {
    // Compare geometry, not region-dependent opaque bytes or scene labels.
    static string AreaIdentity(AreaFit a,Model visual){
        using(var mem=new MemoryStream())using(var b=new BinaryWriter(mem)){
            foreach(Mesh m in SeawayRoom.LayerNames.Select(k=>(Mesh)a.Physical[k]).Concat(new Mesh[]{visual})){
                b.Write(m.Points.Length);b.Write(m.Faces.Length);
                foreach(var p in m.Points){b.Write(p.X);b.Write(p.Y);b.Write(p.Z);}
                foreach(var t in m.Faces){b.Write(t.A);b.Write(t.B);b.Write(t.C);b.Write(t.Part);}
            }
            foreach(var m in a.Scenery){
                b.Write(m.Member.Leaf);b.Write(m.Points.Length);
                foreach(var p in m.Points){b.Write(p.X);b.Write(p.Y);b.Write(p.Z);}
            }
            b.Write(a.Model.Lighting.Digest());
            // Compare final packed normals and paint as well as the original brush pass.
            foreach(var m in new[]{visual}.Concat(a.Scenery))
                for(int j=0;j<m.Groups.Length;j++)if(TerrainLighting.Supported(m,j)){
                    var part=m.Groups[j];
                    for(int i=part.Start;i<part.Start+part.Count;i++){
                        b.Write(m.Bytes,m.Offset[i]+12,3);
                        b.Write(m.Bytes,m.Offset[i]+24,4);
                    }
                }
            b.Write(a.AreaInfo());
            if(a.Pillar!=null)foreach(var p in a.Pillar.Points){b.Write(p.X);b.Write(p.Y);b.Write(p.Z);}
            foreach(var i in a.Items){b.Write(i.Position.X);b.Write(i.Position.Y);b.Write(i.Position.Z);}
            return Bin.Hash(mem.ToArray());
        }
    }
    static object AreaReport(AreaFit a,AreaChoice choice,Model final){
        var g=a.Ground;
        var rows=a.Gates.Select(r=>{
            V p=r.Arrival?r.Position:a.Thresholds[r.Peer];
            float drop;
            bool falling=!r.Arrival && a.DropDelta.ContainsKey(r.Peer);
            if(!a.DropDelta.TryGetValue(r.Peer,out drop))drop=0;
            V next=p;next.Y+=a.Routes[r].Y-r.Position.Y;
            if(a.Stage==5)next=a.MountGatePoint(r);
            return new{peer=r.Peer,arrival=r.Arrival,tag=r.Tag,previous=Coordinates(r.Position),result=Coordinates(a.Routes[r]),
                check=Coordinates(p),expected=Coordinates(next),radius=r.Radius,halfHeight=r.HalfHeight,falling=falling,
                dropDelta=falling?(float?)drop:null};
        }).ToArray();
        var anchors=a.Banks().Select(ids=>new{lower=ids[0],upper=ids[1],
            before=g.Original[ids[1]].Y-g.Original[ids[0]].Y,after=g.Points[ids[1]].Y-g.Points[ids[0]].Y}).ToArray();
        return new{stage=a.Stage,room=a.Number,name=a.Name,reference=Coordinates(a.Reference),datum=a.Datum,trim=choice.Trim,
            center=Coordinates(a.Center),footprint=a.Footprint==null?null:a.Footprint.Report(a.Number),routes=rows,anchors=anchors,retained=a.Kept,climbs=a.Climbs,merged=a.Removed,
            wallsRemoved=a.RetiredWalls,ledge=a.Jump==null?null:a.Jump.High.Select(Coordinates).ToArray(),
            stillSand=choice.Still,lightLift=choice.Lift,brightened=a.Brightened,lighting=a.Model.Lighting.Report(),
            ambient=a.Ambient.Report(),painted=a.Painted,normalRepairs=a.NormalOrdinals.ToArray(),
            pairedPaint=a.PairedPaint,frosted=a.Frosted,apronUV=a.Projected,shoreMatches=a.ShoreMatches,planted=a.Planted,
            model=new{moved=a.Model.Changes,vertices=final.Points.Length,faces=final.Faces.Length,
                addedVertices=final.Points.Length-a.Model.Points.Length},
            layers=SeawayRoom.LayerNames.Select(k=>new{name=k,vertices=a.Physical[k].Points.Length,faces=a.Physical[k].Faces.Length,
                sha256=Bin.Hash(a.Physical[k].Bytes)}).ToArray(),
            sharedVertexRecords=a.SharedVertices,scenery=a.Scenery.Select(m=>new{member=m.Member.Leaf,vertices=m.Points.Length}).ToArray(),
            posts=a.Posts.Select(Coordinates).ToArray(),pieces=a.PieceMoves.Select(p=>new{member=p.Key,delta=Coordinates(p.Value)}).ToArray(),
            sites=a.Items.Select(i=>new{label=i.Label,offset=i.Offset,basis=i.Basis,previous=Coordinates(i.Original),result=Coordinates(i.Position),
                before=i.Before,after=i.After,radius=i.Radius,halfHeight=i.HalfHeight,witness=Coordinates(a.Witnesses[i])}).ToArray()};
    }
}
}
