using System;
using System.Collections.Generic;

namespace Terrain {
// Connectivity is defined in the native triangle domain. XZ proximity alone
// would connect separate floors, caves and ledges above the picked surface.
sealed class BrushSurface {
    readonly Collision ground;
    readonly int[] next;
    readonly int[] visits;
    readonly int[] queue;
    int stamp;
    public BrushSurface(Collision mesh) {
        ground=mesh;
        next=new int[mesh.Faces.Length*3];
        queue=new int[mesh.Faces.Length];
        visits=new int[queue.Length];
        var edges=new Dictionary<long,int>();
        for(int i=0;i<mesh.Faces.Length;i++)for(int j=0;j<3;j++) {
            int edge=i*3+j;
            next[edge]=-1;
            if(!Walkable(i) || mesh.Bytes[mesh.FaceAt+i*32+24+j]==0)continue;
            int a=mesh.Faces[i][j],b=mesh.Faces[i][(j+1)%3];
            long id=((long)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);
            int peer;
            if(edges.TryGetValue(id,out peer)) {
                next[edge]=peer/3;
                next[peer]=i;
            } else edges[id]=edge;
        }
    }
    public bool Walkable(int face) {
        return face>=0 && face<ground.Faces.Length && ground.Normals[face].Y>=0.65f;
    }
    // Keep exposure samples on the same connected, walkable sheet.
    internal int[] Islands() {
        var result=new int[queue.Length];
        for(int i=0;i<queue.Length;i++){
            if(result[i]!=0 || !Walkable(i))continue;
            int count=1;queue[0]=i;result[i]=i+1;
            for(int head=0;head<count;head++)for(int j=0;j<3;j++){
                int other=next[3*queue[head]+j];
                if(other<0 || result[other]!=0)continue;
                result[other]=i+1;queue[count++]=other;
            }
        }
        return result;
    }
    public static float Along(V p,V a,V b) {
        V v=b-a;v.Y=0;
        float l=v.Dot(v);
        return l<1e-6f?0:Math.Max(0,Math.Min(1,(p-a).Dot(v)/l));
    }
    public static float Distance(V p,V a,V b) {
        return p.DistanceXZ(a+(b-a)*Along(p,a,b));
    }
    static bool Near(V a,V b,V p,V q,float radius) {
        V v=b-a,w=q-p,d=p-a;
        float det=v.X*w.Z-v.Z*w.X;
        if(Math.Abs(det)>1e-6f) {
            float t=(d.X*w.Z-d.Z*w.X)/det,u=(d.X*v.Z-d.Z*v.X)/det;
            if(t>=0 && t<=1 && u>=0 && u<=1)return true;
        }
        return Distance(a,p,q)<=radius || Distance(b,p,q)<=radius ||
               Distance(p,a,b)<=radius || Distance(q,a,b)<=radius;
    }
    // Flood only through edges inside the disk or the swept path. The queue
    // and visit tags are reused on the UI thread to keep hover tests cheap.
    int Flood(V a,V b,int first,float radius) {
        if(!Walkable(first))return 0;
        if(++stamp==int.MaxValue){Array.Clear(visits,0,visits.Length);stamp=1;}
        visits[first]=stamp;
        queue[0]=first;
        int n=1;
        for(int head=0;head<n;head++) {
            int face=queue[head];
            Tri t=ground.Faces[face];
            for(int j=0;j<3;j++) {
                int f=next[face*3+j];
                if(f<0 || visits[f]==stamp)continue;
                V c=ground.Original[t[j]],d=ground.Original[t[(j+1)%3]];
                if(!Near(a,b,c,d,radius))continue;
                queue[n++]=f;
                visits[f]=stamp;
            }
        }
        return n;
    }
    public int[] Trace(V a,int start,V b,int end) {
        if(!Walkable(start) || !Walkable(end))return null;
        if(start==end)return new[]{start};
        int n=Flood(a,b,start,0.05f);
        if(visits[end]!=stamp)return null;
        var path=new int[n];
        Array.Copy(queue,path,n);
        return path;
    }
    public int FaceAt(V p,int[] path) {
        V weights;
        foreach(int f in path)if(ground.Faces[f].Project(ground.Original,p,out weights))return f;
        return -1;
    }
    public HashSet<int> Footprint(V a,V b,int face,float radius) {
        var result=new HashSet<int>();
        int n=Flood(a,b,face,radius);
        for(int k=0;k<n;k++) {
            var t=ground.Faces[queue[k]];
            for(int j=0;j<3;j++) {
                int id=t[j];
                if(Distance(ground.Original[id],a,b)<radius)result.Add(id);
            }
        }
        return result;
    }
    public static float Weight(float distance,float radius,float falloff,bool step) {
        float t=Math.Min(1,Math.Max(0,1-distance/radius));
        return step?Math.Min(1,t*5):(float)Math.Pow(t*t*(3-2*t),falloff);
    }
}
}
