using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
struct HeightSample {
    public Tri Ground,Other;
    public int GroundFace,OtherFace;
    public V W,U;
    public float Before;
    public float Gap(V[] ground,V[] other) {return Ground.Y(ground,W)-Other.Y(other,U);}
    public float Error(V[] ground,V[] other) {
        return Math.Abs(Gap(ground,other)-Before);
    }
}
// An overlap polygon can contain a corner that is not a vertex of either
// original triangle. Retain the side at each corner. This allows an existing
// intersection segment to move within the same pair of polygon edges.
sealed class CamOverlap {
    public int Samples,SurfaceFace,CamFace;
    public float MinOriginalGap,MinEditedGap;
    public static HeightSample[] Collect(Mesh surface,Mesh cam,Func<Tri,bool> affected) {
        var corners=new List<HeightSample>();
        Comparison.Measure(surface,cam,float.PositiveInfinity,corners,affected,t=>false);
        return corners.ToArray();
    }
    static bool Preserved(float before,float after) {
        // 0.001 game units keeps float roundoff away from a sign change.
        // Never demand more separation than the original surface provides.
        if(before==0)return after==0;
        return after*Math.Sign(before)>=Math.Min(0.001f,Math.Abs(before));
    }
    public static bool Fits(HeightSample[] corners,V[] points,V[] cam) {
        foreach(var s in corners)if(!Preserved(s.Before,s.Gap(points,cam)))return false;
        return true;
    }
    public static CamOverlap Inspect(Mesh surface,Mesh cam,string name) {
        var corners=Collect(surface,cam,t=>t.Changed(surface.Original,surface.Points));
        var result=new CamOverlap{Samples=corners.Length,SurfaceFace=-1,CamFace=-1};
        Bin.Check(corners.Length!=0 || surface.Changes==0,"No cam samples for the changed "+name+" faces");
        foreach(var s in corners) {
            float gap=s.Gap(surface.Points,cam.Points);
            if(!Preserved(s.Before,gap))
                throw new InvalidOperationException(name+" face "+s.GroundFace+" reaches or crosses cam face "+
                    s.OtherFace+" at an overlap corner. Reduce height or radius, or undo.");
            if(result.SurfaceFace<0 || Math.Abs(s.Before)<result.MinOriginalGap)result.MinOriginalGap=Math.Abs(s.Before);
            if(result.SurfaceFace<0 || Math.Abs(gap)<result.MinEditedGap) {
                result.MinEditedGap=Math.Abs(gap);
                result.SurfaceFace=s.GroundFace;result.CamFace=s.OtherFace;
            }
        }
        return result;
    }
}
sealed class Comparison {
    public int Samples;
    public float MaxBefore,MaxAfter,MaxDeltaError;
    public int GroundFace,OtherFace;
    void Sample(Mesh g,Mesh b,int i,int j,V p,float cutoff,List<HeightSample> samples) {
        V w,v;
        var t=g.Faces[i];var u=b.Faces[j];
        if(!t.Project(g.Original,p,out w) || !u.Project(b.Original,p,out v))return;
        float before=t.Y(g.Original,w)-u.Y(b.Original,v);
        if(Math.Abs(before)>cutoff)return;
        Record(g,b,i,j,w,v,before,samples);
    }
    void Record(Mesh g,Mesh b,int i,int j,V w,V v,float before,List<HeightSample> samples) {
        var t=g.Faces[i];var u=b.Faces[j];
        if(samples!=null) {
            samples.Add(new HeightSample{Ground=t,Other=u,GroundFace=i,OtherFace=j,W=w,U=v,Before=before});
            return;
        }
        float after=t.Y(g.Points,w)-u.Y(b.Points,v);
        MaxBefore=Math.Max(Math.Abs(before),MaxBefore);
        MaxAfter=Math.Max(Math.Abs(after),MaxAfter);
        if(Math.Abs(after-before)>MaxDeltaError){MaxDeltaError=Math.Abs(after-before);GroundFace=i;OtherFace=j;}
        Samples++;
    }
    // Each pair of planes has affine height error. Evaluate polygon corners in XZ,
    // including intersections that are vertices of neither of the original triangles.
    public static Comparison Measure(Mesh g,Mesh b,float cutoff,List<HeightSample> samples=null,
                                     Func<Tri,bool> includeGround=null,Func<Tri,bool> includeOther=null) {
        var result=new Comparison();
        var collision=g as Collision;
        var polygon=collision!=null && collision.SteppeLayout && !float.IsInfinity(cutoff)?new ContactPolygon():null;
        var left=Enumerable.Range(0,g.Faces.Length).Where(i=>includeGround==null?
            g.Faces[i].Changed(g.Original,g.Points):includeGround(g.Faces[i])).ToArray();
        var lows=new V[g.Faces.Length];
        var highs=new V[g.Faces.Length];
        for(int i=0;i<g.Faces.Length;i++) {
            lows[i]=g.Faces[i].Low(g.Original);
            highs[i]=g.Faces[i].High(g.Original);
        }
        for(int j=0;j<b.Faces.Length;j++) {
            Tri u=b.Faces[j]; V lo=u.Low(b.Original),hi=u.High(b.Original);
            bool changed=includeOther==null?u.Changed(b.Original,b.Points):includeOther(u);
            if(!changed && left.Length==0)continue;
            for(int k=0;k<(changed?g.Faces.Length:left.Length);k++) {
                int i=changed?k:left[k];Tri t=g.Faces[i];V a=lows[i],z=highs[i];
                if(lo.X>z.X || lo.Z>z.Z || hi.X<a.X || hi.Z<a.Z || lo.Y>z.Y+cutoff || hi.Y<a.Y-cutoff)continue;
                if(polygon!=null) {
                    int n=polygon.Collect(t,g.Original,u,b.Original,cutoff);
                    for(int q=0;q<n;q++) {
                        V w=polygon[q].Ground,v=polygon[q].Other;
                        result.Record(g,b,i,j,w,v,t.Y(g.Original,w)-u.Y(b.Original,v),samples);
                    }
                    continue;
                }
                for(int r=0;r<3;r++) {
                    V p=g.Original[t[r]],dp=g.Original[t[(r+1)%3]]-p;
                    result.Sample(g,b,i,j,p,cutoff,samples);
                    result.Sample(g,b,i,j,b.Original[u[r]],cutoff,samples);
                    for(int s=0;s<3;s++) {
                        V q=b.Original[u[s]],dq=b.Original[u[(s+1)%3]]-q;
                        float det=dp.X*dq.Z-dp.Z*dq.X;
                        if(Math.Abs(det)<0.000001f)continue;
                        float f=((q.X-p.X)*dq.Z-(q.Z-p.Z)*dq.X)/det;
                        if(f>=0 && f<=1)result.Sample(g,b,i,j,p+dp*f,cutoff,samples);
                    }
                }
            }
        }
        return result;
    }
}
sealed class CheckResult {
    static void VerifyCoincidence(Mesh m) {
        var byPoint=new Dictionary<V,float>();
        for(int i=0;i<m.Original.Length;i++) {
            V key=m.Original[i];
            float previous;
            if(byPoint.TryGetValue(key,out previous))
                Bin.Check(m.Points[i].Y==previous,"The edit splits a shared vertex in "+m.Member.Leaf);
            else byPoint.Add(key,m.Points[i].Y);
        }
    }
    public Comparison Model,Shell,Camera;
    public CamOverlap GroundCam,ShellCam,ModelCam;
    public int ModifiedGround,ModifiedShell,ModifiedModel;
    public int GroundFaces,ShellFaces;
    public int GroundOrderCorners,ShellOrderCorners;
    public float MaxDelta,FixedContactDrift;
    public string Message;
    public bool Ok;
    public static CheckResult Run(Scene w) {
        return Run(w,true);
    }
    public static CheckResult Run(Scene w,bool requireUpdate) {
        var result=new CheckResult();
        try { result.Validate(w,requireUpdate);result.Ok=true; }
        catch(Exception ex){result.Message=ex.Message;}
        return result;
    }
    void Validate(Scene w,bool requireUpdate) {
        Bin.Check(w.Writable,w.Restriction);
        if(requireUpdate)Bin.Check(w.Source.Verified,"Update unconfirmed. Select a matching update image to stage a patch.");
        var g=w.Ground;
        ModifiedGround=g.Changes;ModifiedModel=w.Surface.Changes;ModifiedShell=w.Shell.Changes;
        if(!w.Rules.Reference) {
            VerifyCoincidence(g);VerifyCoincidence(w.Surface);VerifyCoincidence(w.Shell);
            GroundOrderCorners=LayerOrder.Verify(g);
            ShellOrderCorners=LayerOrder.Verify(w.Shell);
            foreach(var link in w.FixedContacts)FixedContactDrift=Math.Max(FixedContactDrift,Math.Abs(link.Delta(g)));
            Bin.Check(FixedContactDrift<4,"Ground moves too far from a fixed model or shell contact.");
        }
        Bin.Check(ModifiedGround>0,"No height edits. Pick the test patch or drag a brush.");
        Bin.Check(ModifiedModel>0,"No matching visible terrain. Move the brush closer to the test point.");
        for(int i=0;i<g.Points.Length;i++) {
            V p=g.Points[i],q=g.Original[i];float delta=Math.Abs(p.Y-q.Y);
            if(delta==0)continue;
            MaxDelta=Math.Max(MaxDelta,delta);
            Bin.Check(!w.Border[i] && w.Rules.Allowed(i),"Ground vertex "+i+" is outside the checked patch sites. Save the full project or choose Fit to patch.");
            Bin.Check(delta<=w.Rules.MaxChange,"Height exceeds the "+w.Rules.MaxChange+"-unit trial limit at vertex "+i);
            Bin.Check(w.Markers.All(m=>m.DistanceXZ(q)>800),"Close to an SIS marker at vertex "+i);
            foreach(string layer in new[]{"w00","w00-shell"}) {
                var c=w.Layers[layer];
                foreach(Tri t in c.Faces) {
                    V lo=t.Low(c.Points),hi=t.High(c.Points);
                    if(!w.Rules.Reference && (q.Y<lo.Y-300 || q.Y>hi.Y+300))continue;
                    if(q.X<lo.X-160 || q.X>hi.X+160 || q.Z<lo.Z-160 || q.Z>hi.Z+160)continue;
                    for(int j=0;j<3;j++) {
                        V a=c.Points[t[j]],v=c.Points[t[(j+1)%3]]-a;v.Y=0;
                        float u=Math.Max(0,Math.Min(1,(q-a).Dot(v)/Math.Max(0.001f,v.Dot(v))));
                        Bin.Check((a+v*u).DistanceXZ(q)>160,"Close to "+layer+" at vertex "+i);
                    }
                }
            }
            V weights;
            int face=w.Rules.Reference?w.Surface.Closest(q,12,out weights):w.Surface.Support(q,12,out weights);
            Bin.Check(face>=0,"No close visual match at ground vertex "+i);
            var tri=w.Surface.Faces[face];
            float actual=tri.Y(w.Surface.Points,weights)-tri.Y(w.Surface.Original,weights);
            Bin.Check(Math.Abs((p.Y-q.Y)-actual)<4,"Visual height mismatch at vertex "+i);
            var camera=w.Layers["cam"];
            int f=camera.Closest(q,w.Rules.CameraRange,out weights);
            Bin.Check(f>=0,"Missing cam sample at vertex "+i);
            float camY=camera.Faces[f].Y(camera.Original,weights);
            Bin.Check((camY-p.Y)*(camY-q.Y)>=0,"Edit crosses cam at vertex "+i+". Reduce radius or height.");
        }
        foreach(var p in w.Surface.Groups)if(Enumerable.Range(p.Start,p.Count).Any(k=>w.Surface.Points[k].Y!=w.Surface.Original[k].Y))
            Bin.Check(w.Rules.Materials.Contains(p.Material),"Unqualified MOD material "+p.Name);
        GroundFaces=g.Faces.Count(t=>t.Changed(g.Original,g.Points));
        ShellFaces=w.Shell.Faces.Count(t=>t.Changed(w.Shell.Original,w.Shell.Points));
        Model=Comparison.Measure(g,w.Surface,45);
        Shell=Comparison.Measure(g,w.Shell,150);
        Camera=Comparison.Measure(g,w.Layers["cam"],w.Rules.Reference?180:float.PositiveInfinity);
        Bin.Check(Model.Samples>0 && Model.MaxDeltaError<=6,"Visual drift at ground face "+Model.GroundFace+" exceeds 6 units.");
        Bin.Check((Shell.Samples>0 || (!w.Rules.Reference && ModifiedShell==0)) && Shell.MaxDeltaError<=30,
            "Shell overlap missing or displacement drift exceeds 30 units at ground face "+Shell.GroundFace);
        Bin.Check(Camera.Samples>0 && Camera.MaxDeltaError<=w.Rules.MaxChange+.01,"Unqualified cam overlap");
        GroundCam=CamOverlap.Inspect(g,w.Layers["cam"],"g00");
        ShellCam=CamOverlap.Inspect(w.Shell,w.Layers["cam"],"g00-shell");
        ModelCam=CamOverlap.Inspect(w.Surface,w.Layers["cam"],"Model");
        g.Encode();w.Shell.Encode();w.Surface.Encode();
        Message=string.Format("Offline checks passed   ·   {0} ground faces   ·   {1:0.00} max visual drift",GroundFaces,Model.MaxDeltaError);
    }
}
}
