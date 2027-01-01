using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LevelDesign {
    // An entrance is defined in the local horizontal frame of the matched
    // arrival and exit. Move its native road, rim, canopy and far end as a
    // single section. Taper the displacement only on the field side.
    sealed class Entrance {
        public V Landing,Out;
        public float Old,New,Width,Lead,Run;
        public int Peer,Room;
        public float Shift {get{return New-Old;}}
        public float Amount(V p) {
            float x=p.X-Landing.X,z=p.Z-Landing.Z;
            float d=x*Out.X+z*Out.Z,w=Math.Abs(x*Out.Z-z*Out.X);
            float r=Width+Math.Max(0,d)*.37f;
            float weight=Blend((d+Lead)/Lead)*Blend((r+890-w)/890)*Blend((Run+2200-d)/2200);
            if(Room==4 && Peer==9) {
                // The tall east bank overlaps the side of the 09 tunnel.
                // Carry the portal roof but exclude the separate bank.
                float east=Blend((p.X-255+.29f*(p.Z+3460))/505);
                float shoulder=Blend((-p.Z-3790-.38f*Math.Max(0,p.X-950))/910);
                weight*=1-east*(1-shoulder);
            }
            return weight;
        }
    }
    Entrance[] frames;
    void Entrances(){
        var list=new List<Entrance>();
        int n=Plan.Number;
        foreach(var a in Plan.Gates.Where(q=>q.Arrival)){
            V p=a.Position;
            var e=Plan.Gates.Single(q=>!q.Arrival && q.Peer==a.Peer);
            V outwards=e.Position-p;outwards.Y=0;
            float y=Support(Plan.World.Ground,p);
            V at=new V(p.X,y,p.Z);
            float target=!Moves(a.Peer)?y:Single?(a.Peer==5?Crest:LevelFloor.Y):ValleyY(n,at);
            if(n==8 && a.Peer==7)target=y;
            list.Add(new Entrance{Room=n,Landing=p,Peer=a.Peer,Old=y,New=target,Out=outwards.Unit,
                Width=n==6 && a.Peer==10?590:n==8 && a.Peer==4?720:1100,
                Lead=n==6 && a.Peer!=10?530:n==4 && a.Peer==7?570:n==8 && a.Peer==4?480:790,
                Run=Math.Max(outwards.Length,2900)+(n==4 && a.Peer==9?8300:n==7 && a.Peer==4?25000:5100)});
        }
        frames=list.ToArray();
    }
    Entrance Closest(V p,out float weight) {
        weight=0;Entrance match=null;
        foreach(var f in frames){
            float w=f.Amount(p);
            if(w>weight){weight=w;match=f;}
        }
        return match;
    }
    float Protect(V p,float edited) {
        float amount;var entry=Closest(p,out amount);
        if(entry==null || (RaisedBridge && entry.Peer==2))return edited;
        if(Refined && Plan.Number==8 && entry.Peer==4){
            // The lip next to the western tunnel is outside the road.
            // Carrying the whole portal fringe creates another shelf on
            // the cancelled tier. Fade that fringe before the road starts.
            float field=Blend((p.X+3800)/490)*Blend((720-p.Z)/420);
            amount*=1-field;
        }
        float kept=p.Y+entry.Shift;
        return amount==1?kept:edited+(kept-edited)*amount;
    }
    float Scenery(V p,float edited){
        // Preserve the skyline behind the entry. Some backdrops are well
        // beyond both the exit and the last triangle of its playable floor.
        int n=Plan.Number;
        float r=p.DistanceXZ(new V());
        float wt=Blend((r-(n==7?10200:8200))/1600);
        float value=Protect(p,edited);
        if(wt==0)return value;
        Entrance best=null;float score=-1;
        foreach(var a in frames) {
            float s=(p.X*a.Out.X+p.Z*a.Out.Z)/r;
            if(s>score){score=s;best=a;}
        }
        float along=best==null?0:best.Shift*Blend((score-.48f)/.36f);
        // Only the local road and its trim rise in 04. The 02-facing
        // sky and distant silhouettes are independent of the entrance.
        if(RaisedBridge && best!=null && best.Peer==2)along=0;
        if(n==4 && p.Z< -7700 && p.X<(-p.Z*.49f))along=frames.Single(q=>q.Peer==9).Shift;
        if(n==7 && p.Z>12300 && p.X<5000)along=frames.Single(q=>q.Peer==4).Shift;
        if(n==8 && p.Z>7950)along=frames.Single(q=>q.Peer==3).Shift;
        float old=p.Y+along*Blend((165000-r)/74000);
        return value+(old-value)*wt;
    }
    float Exposure(V p){
        float amount;Closest(p,out amount);
        return 1-amount;
    }
    // The rebuilt sheet meets three corridors. Follow their original
    // approach grade within the entrance, bounded away from the outer
    // cliff faces and the independent roof at the east exit.
    float Threshold(V p){
        float w;var f=Closest(p,out w);
        if(f==null)return p.Y;
        float d=(p-f.Landing).Dot(f.Out);
        float axis=(f.Peer==4?-.111f:f.Peer==5?.196f:-.163f)*d;
        var era=p;era.Y=f.Old+axis;
        V b;var g=Plan.World.Ground;
        int t=g.Support(era,230,out b);
        float correction=t>=0?g.Faces[t].Y(g.Original,b)-era.Y:0;
        correction=Math.Max(-78,Math.Min(78,correction));
        return p.Y+w*(axis+correction);
    }
}
}
