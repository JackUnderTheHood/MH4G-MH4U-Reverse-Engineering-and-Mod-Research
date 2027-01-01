using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LevelDesign {
    Tri[] underFaces;
    int[] underPoints;
    struct Bed {
        public float Before,After;
        public bool Fixed {get{return Before==After;}}
    }
    readonly Dictionary<V,Bed> beds=new Dictionary<V,Bed>();
    // Query only the lower sheet. Carry the selected triangle and
    // barycentric weights across the edit, including stacked contacts.
    Bed Sheet(V p){
        Bed result;
        if(beds.TryGetValue(p,out result))return result;
        float best=float.MaxValue;
        var g=Plan.World.Ground;
        foreach(var t in underFaces){
            V w;if(!t.Project(g.Original,p,out w))continue;
            float h=t.Y(g.Original,w),error=Math.Abs(h-p.Y);
            if(error>=best)continue;
            best=error;result.Before=h;
            result.After=t.Low(g.Points).Y==VineBed && t.High(g.Points).Y==VineBed?VineBed:t.Y(g.Points,w);
        }
        if(best==float.MaxValue)foreach(int k in underPoints){
            V v=g.Original[k];
            float d=(p.X-v.X)*(p.X-v.X)+(p.Z-v.Z)*(p.Z-v.Z);
            if(d<best){
                result.Before=v.Y;result.After=g.Points[k].Y;best=d;
            }
        }
        beds.Add(p,result);return result;
    }
    float UnderBase(V p){return Sheet(p).Before;}
    static bool NestMaterial(int j){return j==25 || (j>=32 && j<=45);}
    internal static bool BedMaterial(int j){
        return j==7 || j==12 || j==13 || j==18 || (j>=30 && j<=41) || j==44 || j==45;
    }
    static bool VineApron(int j){return j==2 || j==9 || j==10 || j==23 || j==24;}
    static float CliffWeight(V p) {
        if(p.Z>3600 || p.Y>=1880)return 0;
        float baseY=840+.18f*(p.Z-2750);
        return 1-Blend((p.Y-baseY)/965);
    }
    float SoilHeight(int j,V p){
        if(NestMaterial(j))return p.Y;
        if(j==14)return p.Y+Sheet(new V(1224.652f,-323.38f,-3291)).After+316.7f;
        if(VineApron(j)){
            if(p.Y<=910)return VineBed-.48f+Math.Max(-2.6f,Math.Min(2.6f,(p.Y-UnderBase(p))*.063f));
            float w=CliffWeight(p);
            return p.Y+(VineBed-852)*w;
        }
        if(!BedMaterial(j))return p.Y;
        // Preserve paint and small differences between the layered material
        // passes. The physical floor is a separate, exact plane.
        var site=Sheet(p);
        if(site.Fixed)return p.Y;
        float e=p.Y-site.Before;
        float delta=Math.Max(-2.6f,Math.Min(2.6f,e*.063f));
        if(j==30 || j==31)delta+=.65f;
        if(j==13 && p.Z>3240 && p.Y>1050)
            return p.Y-(p.Y-VineBed)*Blend((5700-p.Z)/1680);
        return site.After-.48f+delta;
    }
    float UnderEdge(int j,V p,bool dark){
        if(p.Y>3000 || p.Z>5100 || p.Z< -6400 || Math.Abs(p.X)>7050)return p.Y;
        // Preserve the upper tangle, overhead leaves, fog and distance scenery.
        if(dark && HoldCompanion(j))return p.Y;
        if(dark && j==37)return p.Y+(VineBed-318)*(1-Blend((p.Y-410)/3000));
        var site=Sheet(p);
        if(site.Fixed)return p.Y;
        float bed=site.Before,h=p.Y-bed;
        float w=1-Blend((h-80)/(p.Z>1800?910:1550));
        if(dark && j==34)w=1-Blend((h-95)/650);
        if(dark && j==19)w=1;
        return p.Y+w*(site.After-bed-11);
    }
    static bool HoldCompanion(int j) {
        return j<5 || j==6 || j==9 || j==11 || j==12 || j==14 || j==17 || j==18 || j==21 || j==23 || j==24 ||
            j==25 || j==27 || j==28 || j==30 || j==31 || j==32 || j==33 ||
            j==35 || j==38 || j==39;
    }
    // Directions are the vertical derivatives of the native UV charts
    // at the vine climb. The two vine passes share the same adjustment.
    static void DressApron(Model m,byte[] d){
        foreach(int j in new[]{2,9,10,23,24}){
            var g=m.Groups[j];
            float u=j==2?-2.34f:j==9?2.12f:j==10?1.32f:-.92f;
            float v=j==2?-.56f:j==9?.084f:j==10?.095f:1.23f;
            for(int i=g.Start;i<g.Start+g.Count;i++){
                float drop=(m.Points[i].Y-m.Original[i].Y)*.001f;
                if(drop==0)continue;
                Bin.Set(d,m.Offset[i]+16,m.UV[i].X+drop*u);
                Bin.Set(d,m.Offset[i]+20,m.UV[i].Y+drop*v);
            }
        }
    }
    // Different strips occasionally encode the same socket one float
    // apart. Compare all three original coordinates. Only share the
    // elevation variable, so not a single packed X or Z word is replaced.
    static Dictionary<V,V> NearJoints(V[] stock,HashSet<V> fixedPoints){
        const float radius=.001f;
        var points=stock.Distinct().OrderBy(p=>p.X).ToArray();
        var ranks=new Dictionary<V,int>();
        for(int i=0;i<stock.Length;i++)if(!ranks.ContainsKey(stock[i]))ranks.Add(stock[i],i);
        var result=new Dictionary<V,V>();
        for(int i=0;i<points.Length;i++){
            var p=points[i];if(fixedPoints.Contains(p))continue;
            V best=p;
            int start=i;
            while(start>0 && p.X-points[start-1].X<=radius)start--;
            for(int j=start;j<points.Length && points[j].X-p.X<=radius;j++){
                var q=points[j];
                if((p-q).Length>radius)continue;
                if(fixedPoints.Contains(q)){best=q;break;}
                if(ranks[q]<ranks[best])best=q;
            }
            if(!best.Equals(p))result.Add(p,best);
        }
        return result;
    }
    // Solve the wall feet, floor, alternate passes and hanging sheet
    // together. Their shared positions cross file and material boundaries.
    void ShapeUnderstory(Model[] layers) {
        var pinned=new HashSet<V>();
        var old=new List<V>();var edit=new List<V>();var faces=new List<Tri>();
        foreach(var m in layers){
            int first=old.Count;
            bool main=m==Plan.World.Surface,dark=m.Member.Leaf=="m01a09d-nolight";
            Bin.Check(!main || m.Groups.Length==46,"Area 09 surface groups");
            Bin.Check(!dark || m.Groups.Length==40,"Area 09 companion groups");
            foreach(var t in m.Faces)faces.Add(new Tri(first+t.A,first+t.B,first+t.C,t.Part));
            for(int j=0;j<m.Groups.Length;j++){
                var group=m.Groups[j];
                bool keep=main?(NestMaterial(j) || (!BedMaterial(j) && !VineApron(j) && j!=14)):dark && HoldCompanion(j);
                for(int i=group.Start;i<group.Start+group.Count;i++){
                    V p=m.Original[i],q=p;
                    if(keep || (main && BedMaterial(j) && Sheet(p).Fixed))pinned.Add(p);
                    q.Y=main?SoilHeight(j,p):UnderEdge(j,p,dark);
                    old.Add(p);edit.Add(q);
                }
            }
        }
        var joined=new Mesh{Original=old.ToArray(),Points=edit.ToArray(),Faces=faces.ToArray()};
        KeepFacing(joined,pinned,NearJoints(joined.Original,pinned));
        int offset=0;
        foreach(var m in layers){
            Array.Copy(joined.Points,offset,m.Points,0,m.Points.Length);
            offset+=m.Points.Length;
            if(m.Changes==0)continue;
            var d=FieldStreams.EncodeModel(m,true,true);
            if(m==Plan.World.Surface){EarthColors.Vines(m,d);DressApron(m,d);}
            if(m.Member.Leaf=="m01a09d-nolight")
                VineWalls.Fit(m,d,5,7,8,10,15,16,20,26,36,37);
            StoreModel(m,d);
        }
    }
}
}
