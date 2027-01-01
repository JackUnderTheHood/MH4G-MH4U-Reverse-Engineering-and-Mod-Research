using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// Use the same connected-face definition in the preview and in the
// independent comparative survey. Distinct stacked sheets count separately.
sealed class FieldStats {
    public int Faces,Changed,OverTen,OverHundred,Landings;
    public double Area,Before,After,MeanBefore,MeanAfter,Peak,ChangedArea,LargestBefore,LargestAfter;
    public int Focus=-1;
    public FieldSection South;
    public sealed class FieldSection {
        public int Faces;
        public double Area,Before,After,ConnectedBefore,ConnectedAfter;
    }
    static FieldSection MeasureSouth(Link[] links,Link[] section) {
        var patch=new HashSet<int>(section.Select(s=>s.Index));
        var result=new FieldSection{Faces=section.Length,Area=section.Sum(s=>s.Size)};
        result.Before=100*section.Where(s=>s.Original<=10).Sum(s=>s.Size)/result.Area;
        result.After=100*section.Where(s=>s.Edited<=10).Sum(s=>s.Size)/result.Area;
        result.ConnectedBefore=Components(links,l=>patch.Contains(l.Index) && l.Size>0 && l.Original<=10)
            .Select(g=>g.Sum(s=>s.Size)).DefaultIfEmpty(0).Max();
        result.ConnectedAfter=Components(links,l=>patch.Contains(l.Index) && l.Size>0 && l.Edited<=10)
            .Select(g=>g.Sum(s=>s.Size)).DefaultIfEmpty(0).Max();
        return result;
    }
    sealed class Link {
        public int Index;
        public readonly List<int> Near=new List<int>();
        public double Size,Original,Edited;
        public bool Border;
    }
    static List<Link[]> Components(Link[] nodes,Func<Link,bool> filter){
        var seen=new bool[nodes.Length];var parts=new List<Link[]>();
        foreach(var v in nodes) {
            if(seen[v.Index] || !filter(v))continue;
            var list=new List<Link>{v};seen[v.Index]=true;
            for(int j=0;j<list.Count;j++)foreach(int i in list[j].Near) {
                if(seen[i] || !filter(nodes[i]))continue;
                seen[i]=true;list.Add(nodes[i]);
            }
            parts.Add(list.ToArray());
        }
        return parts;
    }
    static Link[] Build(FieldLayout layout,Collision output=null) {
        var mesh=output??layout.World.Ground;var p=mesh.Original;var q=mesh.Points;
        var links=new Link[mesh.Faces.Length];
        var edges=new Dictionary<long,List<int>>();
        for(int i=0;i<links.Length;i++){
            var t=mesh.Faces[i];
            var a=Gradient.Of(t,p);var b=Gradient.Of(t,q);
            var rec=links[i]=new Link{Index=i,Size=a.Area,Original=FloorMetrics.Angle(a),Edited=FloorMetrics.Angle(b)};
            for(int k=0;k<3;k++) {
                int j=t[k],n=t[(k+1)%3];
                if(Math.Max(Math.Abs(p[j].X),Math.Abs(p[j].Z))>=9990)rec.Border=true;
                byte flag=mesh.Bytes[mesh.FaceAt+32*i+24+k];
                if(flag!=2 && flag!=4)continue;
                long edge=((long)Math.Min(j,n)<<32)|(uint)Math.Max(j,n);
                List<int> ids;
                if(!edges.TryGetValue(edge,out ids))edges.Add(edge,ids=new List<int>());
                ids.Add(i);
            }
        }
        foreach(var ids in edges.Values)if(ids.Count==2) {
            links[ids[0]].Near.Add(ids[1]);links[ids[1]].Near.Add(ids[0]);
        }
        return links;
    }
    internal static HashSet<int> SouthFaces(FieldLayout layout) {
        var section=Components(Build(layout),a=>true).Single(group=>group.Any(link=>link.Index==367));
        Bin.Check(layout.Number==4 && section.Length==241,"Different Area 04 south floor");
        return new HashSet<int>(section.Select(link=>link.Index));
    }
    public static FieldStats Measure(FieldLayout layout) {
        var mesh=layout.World.Ground;var p=mesh.Original;var q=mesh.Points;
        var links=Build(layout);
        var stats=new FieldStats {Landings=layout.Gates.Count(g=>g.Arrival)};
        foreach(var component in Components(links,a=>true)) {
            if(component.Any(x=>x.Border))foreach(var v in component)v.Border=true;
            if(layout.Number==4 && component.Any(x=>x.Index==367))stats.South=MeasureSouth(links,component);
        }
        double best=0;var used=new HashSet<int>();
        foreach(var l in links)if(!l.Border){
            stats.Faces++;stats.Area+=l.Size;
            stats.MeanBefore+=l.Original*l.Size;stats.MeanAfter+=l.Edited*l.Size;
            if(l.Original<=10)stats.Before+=l.Size;
            if(l.Edited<=10)stats.After+=l.Size;
            var t=mesh.Faces[l.Index];
            if(!t.Changed(p,q))continue;
            stats.Changed++;stats.ChangedArea+=l.Size;
            double shift=0;
            for(int k=0;k<3;k++) {
                double delta=Math.Abs(p[t[k]].Y-q[t[k]].Y);
                shift+=delta/3;
                if(!used.Add(t[k]))continue;
                stats.Peak=Math.Max(stats.Peak,delta);
                if(delta>=10)stats.OverTen++;
                if(delta>=100)stats.OverHundred++;
            }
            double score=Math.Sqrt(l.Size)*(l.Original-l.Edited+shift*.04)*(l.Edited<=10?2:1);
            if(score>best){best=score;stats.Focus=l.Index;}
        }
        stats.LargestBefore=Components(links,l=>!l.Border && l.Original<=10 && l.Size>0).Select(g=>g.Sum(v=>v.Size)).DefaultIfEmpty(0).Max();
        stats.LargestAfter=Components(links,l=>!l.Border && l.Edited<=10 && l.Size>0).Select(g=>g.Sum(v=>v.Size)).DefaultIfEmpty(0).Max();
        Bin.Check(stats.Area>0,"No interior ground in "+layout.World.Area.Id);
        stats.MeanBefore/=stats.Area;stats.MeanAfter/=stats.Area;
        stats.Before*=100/stats.Area;stats.After*=100/stats.Area;
        if(layout.Level!=null && layout.Level.Refined && (layout.Number==4 || layout.Number==8)){
            var final=Build(layout,layout.Level.Physical["g00"]);
            foreach(var component in Components(final,t=>true))
                if(component.Any(t=>t.Border))foreach(var t in component)t.Border=true;
            double area=final.Where(t=>!t.Border).Sum(t=>t.Size);
            Bin.Check(area>0,"Empty graded area");
            stats.After=100*final.Where(t=>!t.Border && t.Edited<=10).Sum(t=>t.Size)/area;
            stats.MeanAfter=final.Where(t=>!t.Border).Sum(t=>t.Edited*t.Size)/area;
            stats.LargestAfter=Components(final,t=>!t.Border && t.Size>0 && t.Edited<=10)
                .Select(group=>group.Sum(t=>t.Size)).DefaultIfEmpty(0).Max();
        }
        if(layout.Level!=null && layout.Level.Single){
            // The replacement is an independent disk including aprons. The
            // old mesh counts describe the reference only, with no face map.
            stats.After=100;stats.MeanAfter=0;stats.LargestAfter=layout.Level.Floor.Area;
            if(layout.Level.Terraced){
                var edited=Build(layout,layout.Level.Physical["g00"]);
                int count=layout.Level.Floor.Faces.Length;
                var patch=edited.Skip(176).Take(count).ToArray();
                double area=patch.Sum(t=>t.Size);
                stats.After=100*patch.Where(t=>t.Edited<=10).Sum(t=>t.Size)/area;
                stats.MeanAfter=patch.Sum(t=>t.Edited*t.Size)/area;
                stats.LargestAfter=Components(edited,t=>t.Index>=176 && t.Index<176+count && t.Size>0 && t.Edited<=10)
                    .Select(group=>group.Sum(t=>t.Size)).DefaultIfEmpty(0).Max();
            }
        }
        return stats;
    }
}
}
