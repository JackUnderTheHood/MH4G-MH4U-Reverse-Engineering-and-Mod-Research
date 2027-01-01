using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LowStep {
    // A single small jump reuses the measured Steppe soil profile.
    // All vertex attributes and material references come from this room.
    internal static LowStep Local(V center,V direction){
        var step=new LowStep(center,direction,-506,516,100);
        step.curve=new Curved(step.points,true);
        return step;
    }
    internal V[] Border {get{return curve.Loop;}}
    internal V[] Low {get{return curve.LowRow;}}
    internal V[] High {get{return curve.HighRow;}}
    internal V[] Landing {get{return curve.ReturnRow;}}
    internal Collision FitLocal(Collision c){
        string key=c.Member.Leaf;
        bool shell=key.EndsWith("-shell");
        var fit=new StepSbc(c,new int[0]);
        if(key.Contains("-a-w00")){
            int wall=-1,cap=-1;
            for(int j=0;j<Bin.H(c.Bytes,18);j++){
                int at=c.VertAt+16*c.Original.Length+32*j;
                if(c.Bytes[at]==4 && c.Bytes[at+9]==4)wall=j;
                if(c.Bytes[at]==247 && c.Bytes[at+8]==1 && c.Bytes[at+10]==1)cap=j;
            }
            Bin.Check(wall>=0 && cap>=0,"Missing ledge wall template");
            curve.Walls(fit,wall,cap);
            return Collision.InspectField(fit.Write(),c.Member);
        }
        Bin.Check(key.Contains("-a-g00"),"Missing ledge walk surface");
        int slot=key.StartsWith("m04")?(shell?0:9):key.StartsWith("m02a06")?(shell?3:20):(shell?6:12);
        var cut=new List<int>();
        var add=new List<Tri>();
        var slots=new List<int>();
        // Keep the FE underside at its original depth below the ice.
        CutRing(curve.Loop,fit,cut,add,slots,i=>c.Kind(fit.FaceStart+i)!=254);
        curve.AddFaces(fit,add,slots,slot);
        Bin.Check(add.Count>=cut.Count && fit.FaceCount>cut.Count,"The step does not fit this room");
        fit.Replace(cut);
        for(int i=0;i<add.Count;i++)fit.Face(add[i].A,add[i].B,add[i].C,slots[i]);
        var stage=Collision.InspectField(fit.Write(),c.Member);
        var extra=new LedgeGround();
        curve.Contacts(extra);
        byte[] data=extra.Fit(stage,shell);
        return Collision.InspectField(data,c.Member);
    }
    internal byte[] PaintLocal(Model m,V tint){
        int id=m.Member.Leaf=="m04a09d"?55:m.Member.Leaf=="m02a06d"?37:2;
        var step=new SurfacePatch();
        var pts=curve.Verts;
        var top=curve.Tris.Where(t=>!new[]{t.A,t.B,t.C}.Any(k=>k==LowB || k==LowC)).ToArray();
        var ids=new Dictionary<int,int>();
        foreach(int j in top.SelectMany(t=>new[]{t.A,t.B,t.C}).Distinct().OrderBy(j=>j)){
            V p=pts[j];
            var shade=tint*(.94f+(p.Y-pts[A].Y)*.0008f+.03f*(float)Math.Sin(p.X*.01f+p.Z*.006f));
            ids[j]=step.Vertex(p,new V(p.X/780,-p.Z/780,0),shade);
        }
        foreach(var t in top)step.Face(ids[t.A],ids[t.B],ids[t.C]);
        int prev=0;
        var low=Low;var high=High;
        float u=0;
        for(int i=0;i<=SoilLedge.End;i++){
            if(i>0)u+=high[i].DistanceXZ(high[i-1])/660;
            int k=step.Vertex(low[i]-new V(0,5,0),new V(u,0,0),tint*.51f);
            step.Vertex(high[i],new V(u,(high[i].Y-low[i].Y+5)/510,0),tint*.84f);
            if(i>0)step.Quad(prev,prev+1,k+1,k);
            prev=k;
        }
        return step.Append(m,id,true);
    }
}
}
