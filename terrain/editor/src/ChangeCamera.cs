using System;

namespace Terrain {
// For a selected ground face, find the nearest obstruction on the segment
// from the pivot back toward the proposed camera. Position the eye below it.
// A model hit within the local contact tolerance can be the floor itself.
static class ChangeCamera {
    static float Clearance(Mesh mesh,V[] p,V pivot,V forward,int skip,float ignore,float limit) {
        for(int i=0;i<mesh.Faces.Length;i++) {
            if(i==skip)continue;
            var t=mesh.Faces[i];
            V a=p[t.A],e=p[t.B]-a,f=p[t.C]-a,h=forward.Cross(f);
            float det=e.Dot(h);
            if(det<=.0001f)continue;
            var q=pivot-a;
            float u=q.Dot(h)/det;
            if(u<-.00001f || u>1.00001f)continue;
            var k=q.Cross(e);
            float v=forward.Dot(k)/det;
            if(v<-.00001f || u+v>1.00001f)continue;
            float distance=-f.Dot(k)/det;
            if(distance>ignore && distance<limit)limit=distance;
        }
        return limit;
    }
    static float Room(Scene w,FloorMetrics.Spot spot,float pitch,float yaw,float desired) {
        float c=(float)Math.Cos(pitch);
        var ray=new V((float)Math.Sin(yaw)*c,-(float)Math.Sin(pitch),-(float)Math.Cos(yaw)*c);
        float limit=desired+80;
        var g=w.Ground;
        var t=g.Faces[spot.Face];
        V old=(g.Original[t.A]+g.Original[t.B]+g.Original[t.C])*(1f/3);
        limit=Clearance(g,g.Points,spot.Center,ray,spot.Face,.01f,limit);
        limit=Clearance(g,g.Original,old,ray,spot.Face,.01f,limit);
        if(w.Surface!=null) {
            limit=Clearance(w.Surface,w.Surface.Points,spot.Center,ray,-1,45,limit);
            limit=Clearance(w.Surface,w.Surface.Original,old,ray,-1,45,limit);
        }
        return limit-80;
    }
    public static bool Fit(Scene w,FloorMetrics.Spot spot,ref float pitch,ref float yaw,ref float distance) {
        float best=Room(w,spot,pitch,yaw,distance);
        if(best>=distance)return true;
        float turn=0,angle=pitch;
        // Keep a requested top view vertical. In perspective, prefer a clear
        // oblique view to an extreme close-up underneath a raised platform.
        if(pitch<1.569f && best<1200) {
            foreach(float delta in new[]{0f,.8f,-.8f,1.6f,-1.6f,2.4f,-2.4f,3.14f}) {
                float available=Room(w,spot,.78f,yaw+delta,distance);
                if(available>best+50){best=available;turn=delta;angle=.78f;}
                if(best>=1500)break;
            }
        }
        if(best<420)return false;
        pitch=angle;yaw+=turn;distance=Math.Min(distance,best);
        return true;
    }
}
}
