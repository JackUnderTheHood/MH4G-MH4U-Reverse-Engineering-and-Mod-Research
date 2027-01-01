using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// Every height difference at a fixed XZ coordinate is a linear combination
// of the original g00 height edits. Build those combinations once, including
// both barycentric projections when a model or shell is involved.
sealed partial class MotionLimits {
    sealed class Bound {
        public int[] Ids;
        public float[] Weights;
        public float Lower,Upper;
        public string Reason;
        public int Stamp;
        // Reduce only the movements that push this sample out of range.
        // Do not invent motion or change the sign of a requested displacement.
        public bool Reduce(float[] start,float[] step) {
            float target=0;
            for(int k=0;k<Ids.Length;k++)target+=(start[Ids[k]]+step[Ids[k]])*Weights[k];
            float excess=target>Upper?target-Upper:target<Lower?target-Lower:0;
            if(excess==0)return false;
            float push=0;
            for(int k=0;k<Ids.Length;k++) {
                float contribution=step[Ids[k]]*Weights[k];
                if(contribution*excess>0)push+=contribution;
            }
            if(push==0)return false;
            float keep=Math.Max(0,1-excess/push);
            if(keep>=1)return false;
            for(int k=0;k<Ids.Length;k++)if(step[Ids[k]]*Weights[k]*excess>0)step[Ids[k]]*=keep;
            return true;
        }
    }
    readonly Collision ground;
    readonly List<Bound>[] byVertex;
    readonly List<Bound> active=new List<Bound>();
    readonly List<int> used=new List<int>();
    readonly float[] weights,start,step;
    readonly bool[] local;
    readonly float limit;
    readonly int[] indices;
    int stamp;
    public MotionLimits(Collision g,bool[] sites,AreaRules rules) {
        local=sites;
        limit=rules.MaxChange;indices=rules.Sites;
        ground=g;
        byVertex=sites.Select(x=>new List<Bound>()).ToArray();
        weights=new float[sites.Length];start=new float[sites.Length];step=new float[sites.Length];
        for(int i=0;i<sites.Length;i++)if(sites[i]) {
            Add(i,1);Store(-limit,limit,"height limit");
        }
    }
    void Add(int id,float value) {
        if(!local[id] || value==0)return;
        if(weights[id]==0 && !used.Contains(id))used.Add(id);
        weights[id]+=value;
    }
    void Project(Tri t,V w,Binding[] links,float sign) {
        for(int j=0;j<3;j++) {
            float amount=sign*(j==0?w.X:j==1?w.Y:w.Z);
            if(links==null){Add(t[j],amount);continue;}
            var link=links[t[j]];
            if(link.Face<0 || amount==0)continue;
            var face=ground.Faces[link.Face];
            Add(face.A,amount*link.Weight.X);Add(face.B,amount*link.Weight.Y);Add(face.C,amount*link.Weight.Z);
        }
    }
    void Store(float low,float high,string reason) {
        float span=0;
        foreach(int i in used)span+=Math.Abs(weights[i])*(limit+.001f);
        if(span>0 && (span>high || -span<low)) {
            var ids=used.Where(i=>weights[i]!=0).ToArray();
            var b=new Bound{Ids=ids,Weights=ids.Select(i=>weights[i]).ToArray(),Lower=low,Upper=high,Reason=reason};
            foreach(int id in ids)byVertex[id].Add(b);
        }
        foreach(int i in used)weights[i]=0;
        used.Clear();
    }
    public void Drift(HeightSample sample,Binding[] transfer,float tolerance,string reason) {
        Project(sample.Ground,sample.W,null,1);
        Project(sample.Other,sample.U,transfer,-1);
        Store(-tolerance+0.002f,tolerance-0.002f,reason);
    }
    public void Pinned(Binding link) {
        Project(ground.Faces[link.Face],link.Weight,null,1);
        Store(-3.998f,3.998f,"fixed contact");
    }
    public void Camera(HeightSample[] samples,Binding[] transfer,string reason) {
        foreach(var s in samples) {
            if(Math.Abs(s.Before)>limit+.01f)continue;
            Project(s.Ground,s.W,transfer,1);
            float gap=Math.Max(0,Math.Abs(s.Before)-0.003f);
            Store(s.Before>=0?-gap:float.NegativeInfinity,s.Before<=0?gap:float.PositiveInfinity,reason);
        }
    }
    public string Reduce(List<Edit> edits) {
        active.Clear();
        stamp++;
        Array.Clear(step,0,step.Length);
        foreach(int i in indices)start[i]=ground.Points[i].Y-ground.Original[i].Y;
        foreach(var e in edits) {
            int i=e.Vertex;
            Bin.Check(local[i],"Unchecked patch vertex "+i);
            step[i]=e.Y-ground.Points[i].Y;
            foreach(var bound in byVertex[i])if(bound.Stamp!=stamp) {
                active.Add(bound);bound.Stamp=stamp;
            }
        }
        string reason=null;
        for(int pass=0;pass<6;pass++) {
            bool reduced=false;
            foreach(var bound in active)if(bound.Reduce(start,step)) {
                if(reason==null || bound.Reason.Contains("corner"))reason=bound.Reason;
                reduced=true;
            }
            if(!reduced)break;
        }
        if(reason!=null)foreach(var e in edits) {
            int i=e.Vertex;
            if(e.Y-ground.Points[i].Y!=step[i])e.Y=ground.Points[i].Y+step[i];
        }
        return reason;
    }
}
}
