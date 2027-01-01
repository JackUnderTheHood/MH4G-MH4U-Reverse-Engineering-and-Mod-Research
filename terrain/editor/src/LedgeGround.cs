using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// On the native Area 02 shelf the 0x04 surface is split at the step.
// G00 also has a 0x7b path that reaches the same rim on an incline.
// Keep the paths on different indices. The alternate path can see a
// different surface below the rim, never below the raised landing.
sealed class LedgeGround {
    public int FirstRamp {get;private set;}
    public int RampCount {get;private set;}
    readonly Dictionary<V,V> rim=new Dictionary<V,V>();
    public void Add(V low,V high){
        if(low.Equals(high))return;
        Bin.Check(low.DistanceXZ(high)<.001f && high.Y>low.Y && high.Y-low.Y<=100.01f,
            "Unrecognised low ledge");
        rim[low]=high;rim[high]=high;
    }
    static int Slot(StepSbc fit,int original,byte kind){
        var c=fit.Source;
        int attr=c.VertAt+16*c.Original.Length,count=Bin.H(c.Bytes,18);
        byte[] record=new byte[32];
        Buffer.BlockCopy(c.Bytes,attr+32*original,record,0,32);
        Bin.Check(record[0]==0 || record[0]==4 || record[0]==63,"Unexpected ledge bed");
        record[0]=kind;
        for(int j=0;j<count;j++){
            bool same=true;
            for(int i=0;i<32;i++)if(record[i]!=c.Bytes[attr+32*j+i]){same=false;break;}
            if(same)return j;
        }
        for(int j=0;j<fit.Actions.Length;j+=32)
            if(fit.Actions.Skip(j).Take(32).SequenceEqual(record))return count+j/32;
        int slot=count+fit.Actions.Length/32;
        fit.Actions=fit.Actions.Concat(record).ToArray();
        return slot;
    }
    public byte[] Fit(Collision c,bool shell){
        var fit=new StepSbc(c,new int[0]);
        var path=new List<Tri>();
        var ids=new Dictionary<V,int>();
        var slots=new List<int>();
        var touched=new HashSet<V>();
        for(int i=0;i<fit.FaceCount;i++){
            var t=fit.Faces[i];
            V a=fit.Points[t.A],b=fit.Points[t.B],d=fit.Points[t.C];
            if(!rim.ContainsKey(a) && !rim.ContainsKey(b) && !rim.ContainsKey(d))continue;
            int parent=fit.Slots[i],ground=Slot(fit,parent,4);
            if(parent!=ground){
                fit.Replace(new[]{i});
                fit.Face(t.A,t.B,t.C,ground);
            }
            int[] draw=new int[3];
            for(int k=0;k<3;k++){
                V p=fit.Points[t[k]],lift;
                if(rim.TryGetValue(p,out lift)){touched.Add(p);p=lift;}
                if(shell)continue;
                if(!ids.TryGetValue(p,out draw[k]))ids.Add(p,draw[k]=fit.Add(p));
            }
            if(shell)continue;
            var ramp=new Tri(draw[0],draw[1],draw[2],0);
            path.Add(ramp);slots.Add(Slot(fit,parent,123));
        }
        Bin.Check(rim.Count==touched.Count && (rim.Count==14 || rim.Count==28 || rim.Count==56),"Missing ledge contacts");
        if(!shell){
            // The final run of static faces belongs to this new approach.
            // Older 0x7B faces outside the cut must stay visible and pickable.
            FirstRamp=fit.FaceStart+fit.FaceCount;RampCount=path.Count;
        }
        var points=fit.Points.ToArray();
        for(int i=0;i<path.Count;i++){
            var t=path[i];
            Bin.Check(t.Cross(points).Unit.Y>.60f,"Approach too steep on "+c.Member.Leaf+" at "+points[t.A]+" "+t.Cross(points).Unit.Y);
            fit.Face(t.A,t.B,t.C,slots[i]);
        }
        return fit.NewFaces.Count==0?c.Bytes:fit.Write();
    }
}
}
