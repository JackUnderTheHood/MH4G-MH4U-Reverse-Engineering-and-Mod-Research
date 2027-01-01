using System;
using System.Collections.Generic;

namespace Terrain {
// A local horizon estimate for static terrain. A ray stops at the first opaque
// surface within reach. Two-sided tests keep open-backed cliffs effective.
// Geometry can change height between strokes, so refit only the vertical spans.
sealed class SkyProbe {
    struct Branch {
        public V Lo,Hi;
        public int Start,End,Left,Right;
    }
    struct Ray {
        public V D,Inv;
        public float Weight;
        public Ray(float x,float y,float z,float weight) {
            D=new V(x,y,z).Unit;
            Inv=new V(1/D.X,1/D.Y,1/D.Z);
            Weight=weight;
        }
    }
    // Deliberately avoid zero components so slab intersections stay finite.
    // The low ring samples nearby cliff faces, the upper ring tests cover.
    static readonly Ray[] Rays={
        new Ray(.92f,.39f,.38f,1),new Ray(.38f,.39f,.92f,1),
        new Ray(-.38f,.39f,.92f,1),new Ray(-.92f,.39f,.38f,1),
        new Ray(-.92f,.39f,-.38f,1),new Ray(-.38f,.39f,-.92f,1),
        new Ray(.38f,.39f,-.92f,1),new Ray(.92f,.39f,-.38f,1),
        new Ray(-.45f,.83f,-.31f,2),new Ray(-.31f,.83f,.45f,1),
        new Ray(.45f,.83f,.31f,1),new Ray(.31f,.83f,-.45f,1)
    };
    readonly Tri[] triangles;
    readonly Branch[] tree;
    int size;
    const float Reach=1750;
    public SkyProbe(V[] points,IEnumerable<Tri> faces) {
        triangles=new List<Tri>(faces).ToArray();
        tree=new Branch[Math.Max(1,triangles.Length*2)];
        if(triangles.Length>0)Build(points,0,triangles.Length);
    }
    int Build(V[] p,int start,int end) {
        int id=size++;
        V lo=p[triangles[start].A],hi=lo;
        for(int i=start;i<end;i++){
            lo=V.Min(lo,triangles[i].Low(p));hi=V.Max(hi,triangles[i].High(p));
        }
        var node=new Branch{Start=start,End=end,Lo=lo,Hi=hi};
        if(end-start>10){
            bool x=hi.X-lo.X>=hi.Z-lo.Z;
            float split=x?(lo.X+hi.X)*1.5f:(lo.Z+hi.Z)*1.5f;
            int mid=start;
            for(int i=start;i<end;i++){
                Tri t=triangles[i];
                V v=p[t.A]+p[t.B]+p[t.C];
                if((x?v.X:v.Z)<split){triangles[i]=triangles[mid];triangles[mid++]=t;}
            }
            int margin=(end-start)/8;
            if(mid<=start+margin || mid>=end-margin)mid=(start+end)/2;
            node.Left=Build(p,start,mid);node.Right=Build(p,mid,end);
        }
        tree[id]=node;
        return id;
    }
    public void Refit(V[] p){
        for(int i=size-1;i>=0;i--){
            int l=tree[i].Left,r=tree[i].Right;
            if(l>0){
                tree[i].Lo.Y=Math.Min(tree[l].Lo.Y,tree[r].Lo.Y);
                tree[i].Hi.Y=Math.Max(tree[l].Hi.Y,tree[r].Hi.Y);
                continue;
            }
            float lo=float.PositiveInfinity,hi=float.NegativeInfinity;
            for(int j=tree[i].Start;j<tree[i].End;j++){
                Tri t=triangles[j];
                float a=p[t.A].Y,b=p[t.B].Y,c=p[t.C].Y;
                lo=Math.Min(lo,Math.Min(a,Math.Min(b,c)));
                hi=Math.Max(hi,Math.Max(a,Math.Max(b,c)));
            }
            tree[i].Lo.Y=lo;tree[i].Hi.Y=hi;
        }
    }
    static bool Clip(float lo,float hi,float o,float inv,ref float near,ref float far){
        float a=(lo-o)*inv,b=(hi-o)*inv;
        if(inv<0){float swap=a;a=b;b=swap;}
        if(a>near)near=a;
        if(b<far)far=b;
        return near<=far;
    }
    void Trace(int id,V[] p,ref V o,ref Ray ray,ref float best){
        float near=0,far=best;
        if(!Clip(tree[id].Lo.Y,tree[id].Hi.Y,o.Y,ray.Inv.Y,ref near,ref far) ||
           !Clip(tree[id].Lo.X,tree[id].Hi.X,o.X,ray.Inv.X,ref near,ref far) ||
           !Clip(tree[id].Lo.Z,tree[id].Hi.Z,o.Z,ray.Inv.Z,ref near,ref far))return;
        if(tree[id].Left>0){
            Trace(tree[id].Left,p,ref o,ref ray,ref best);
            Trace(tree[id].Right,p,ref o,ref ray,ref best);
            return;
        }
        for(int i=tree[id].Start;i<tree[id].End;i++){
            Tri t=triangles[i];
            V a=p[t.A],b=p[t.B]-a,c=p[t.C]-a;
            V h=ray.D.Cross(c),s=o-a;
            float d=b.Dot(h);
            if(Math.Abs(d)<.0001f)continue;
            float u=s.Dot(h)/d;
            if(u<0 || u>1)continue;
            V q=s.Cross(b);float v=ray.D.Dot(q)/d;
            if(v<0 || u+v>1)continue;
            float distance=c.Dot(q)/d;
            if(distance>2 && distance<best)best=distance;
        }
    }
    public float Cover(V[] p,V point,V normal){
        if(size==0)return 0;
        V origin=point+normal*5;origin.Y+=6;
        float sum=0,weight=0;
        for(int i=0;i<Rays.Length;i++){
            Ray ray=Rays[i];
            float facing=normal.Dot(ray.D);
            if(facing<.06f)continue;
            float reach=Reach;
            Trace(0,p,ref origin,ref ray,ref reach);
            float w=ray.Weight*Math.Min(1,2*facing);
            sum+=w*(1-reach*reach/(Reach*Reach));weight+=w;
        }
        return weight>0?sum/weight:0;
    }
}
}
