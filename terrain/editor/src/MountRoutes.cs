using System;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    internal V MountThreshold(Landing gate){
        V entry=Routes[Gates.Single(g=>g.Arrival && g.Peer==gate.Peer && g.Tag==gate.Tag)];
        V axis=gate.Position-entry;axis.Y=0;
        return gate.Position-axis.Unit*gate.Radius;
    }
    // The wall curtains behind the three 05 exits are independent from
    // the side rails. A shifted arrival turns the approach ray. Keep the
    // original clearance along the approach and normal to the wall.
    void AlignMountExits(Collision c,System.Collections.Generic.HashSet<V> pins){
        int[] peers={1,3,6};
        for(int i=0;i<peers.Length;i++){
            var exit=Gates.Single(t=>!t.Arrival && t.Peer==peers[i]);
            var entry=Gates.Single(t=>t.Arrival && t.Peer==exit.Peer && t.Tag==exit.Tag);
            V oldAxis=exit.Position-entry.Position;oldAxis.Y=0;oldAxis=oldAxis.Unit;
            V moved=MountProject(entry.Position,Floor.At(entry.Position));
            V axis=exit.Position-moved;axis.Y=0;axis=axis.Unit;
            int index=281+i;
            Tri t0=c.Faces[index];
            Bin.Check(FieldLayout.Slot(c,index)==10 && FieldLayout.Slot(c,index+3)==10,
                "Unexpected exit curtain");
            V a=c.Original[t0[0]],b=c.Original[t0[1]];
            float m=(b.Z-a.Z)/(b.X-a.X);
            V d=Threshold(exit)-a;
            float gap=(d.X*m-d.Z)/(oldAxis.Z-m*oldAxis.X);
            float slope=(MountDepth(b)-MountDepth(a))/(b.X-a.X);
            double before=Math.Abs(oldAxis.Z-m*oldAxis.X)/Math.Sqrt(1+m*m);
            double after=Math.Abs(axis.Z-slope*axis.X)/Math.Sqrt(1+slope*slope);
            Bin.Check(after>.7 && before>.9,"Oblique exit wall");
            float run=gap*(float)Math.Max(1,before/after);
            V target=exit.Position+axis*(run-exit.Radius);
            float ratio=(target.X-a.X)/(b.X-a.X);
            float shift=target.Z-(MountDepth(a)*(1-ratio)+MountDepth(b)*ratio);
            Bin.Check(gap>100 && gap<250 && ratio>.05f && ratio<.95f && Math.Abs(shift)<185,
                "Exit curtain outside the reviewed arc");
            int count=0;
            for(int j=0;j<c.Points.Length;j++){
                V p=c.Original[j];
                if((p.X==a.X && p.Z==a.Z) || (p.X==b.X && p.Z==b.Z)){
                    c.Points[j].Z+=shift;pins.Add(p);count++;
                }
            }
            Bin.Check(count==(exit.Peer==6?6:4),"Unexpected exit column count");
        }
    }
    void MountRoutes(){
        Bin.Check(Gates.Length==(Number==3?9:7),"Unexpected Mount gate count");
        Center=MountProject(Center,Floor.At(Center));
        foreach(var gate in Gates.Where(g=>g.Arrival)){
            V p=gate.Position;
            if(Number==3 && gate.Peer==4){
                // An independent high trigger sits over the western path.
                p.Y+=mountTrim;
            }else{
                var hit=Floor.At(p);
                Bin.Check(hit.Outside==0,"Missing Mount arrival surface");
                V q=MountProject(p,hit);
                var landing=Final.At(new V(q.X,hit.Target,q.Z));
                Bin.Check(landing.Outside==0 && Math.Abs(landing.Y-hit.Target)<.02f,"Shifted entry missed its original face");
                p=q;
            }
            Routes.Add(gate,p);
        }
        foreach(var gate in Gates.Where(g=>!g.Arrival)){
            V p=gate.Position;
            V source=Threshold(gate),dest=MountThreshold(gate);
            Thresholds.Add(gate.Peer,source);
            if(Number==3 && gate.Peer==4)p.Y+=mountTrim;
            else{
                var old=Floor.At(source);
                dest.Y=old.Target;
                var next=Final.At(dest);
                Bin.Check(old.Outside<1 && next.Outside<1,"Mount exit has no floor at "+Name+" to "+gate.Peer);
                p.Y+=RoundShift(next.Y-old.Y);
                Bin.Check(Math.Abs(p.Y-next.Y)<gate.HalfHeight,"Shifted threshold outside exit");
            }
            Routes.Add(gate,p);
        }
    }
    // Four vectors in the last SIS block sit under the short 05 overhang.
    // Carry their observed local offsets from the helper strip, keeping all
    // other words (including the zero tags and the 400-unit value) intact.
    V MountContact(V p){
        Bin.Check(Code==505 && p.Z< -500 && p.Z> -750 && p.Y< -240 && p.Y> -350,"Unknown overhang record");
        var layer=new AreaSurface(Ground,i=>FieldLayout.Slot(Ground,i)==17);
        var h=layer.At(p);
        Bin.Check(h.Outside<.01f && h.Y-p.Y>110 && h.Y-p.Y<165,"No Mount overhang support");
        return MountProject(p,h);
    }
    void MountCamera(byte[] d,int count){
        Bin.Check(count==(Number==3?2:1),"Unexpected Mount SCD count");
        for(int i=0;i<count;i++){
            var gate=Gates.Single(g=>g.Arrival && (Number==5?g.Peer==4:i==0?g.Peer==8 && g.Tag==1:g.Peer==4));
            V delta=Routes[gate]-gate.Position;
            int rec=40+40*i;
            // SCD blocks bound the high entries. Keep the full footprint
            // around the approach and move both ends by the same amount.
            for(int k=0;k<4;k++){
                int at=rec+8*k+4;
                Bin.Set(d,at,Bin.F(d,at)+delta.Z);
            }
            for(int k=32;k<=36;k+=4)Bin.Set(d,rec+k,Bin.F(d,rec+k)+delta.Y);
        }
    }
}
}
