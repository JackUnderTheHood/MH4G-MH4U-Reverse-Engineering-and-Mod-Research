using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // The hot stream turns inward between two stone banks. The dam joins
    // existing endpoints at the mouth, leaving the outside lava field.
    static bool Inlet(V p){
        return p.X>=588 && p.X<2750 && p.Z> -690 && p.X+.59f*p.Z<2956 && p.Z<1740;
    }
    static float StoneY(V p){
        float border=Math.Min(Math.Min(p.X-278,3200-p.X),Math.Min(p.Z+1180,1920-p.Z));
        return p.Y+(-120-p.Y)*Fade(border/490)*Fade((p.Y+680)/417)*Fade((300-p.Y)/300);
    }
    internal int NewStone;
    Collision DryBank(Collision c,bool shell){
        var d=(byte[])c.Bytes.Clone();
        var dry=new HashSet<int>();
        var moved=new HashSet<int>();
        for(int i=0;i<c.Faces.Length;i++){
            var face=c.Faces[i];int slot=FieldLayout.Slot(c,i);
            if(shell?slot!=2 && slot!=4 && slot!=0:slot!=3 && slot!=4 && slot!=6)continue;
            if(!Enumerable.Range(0,3).Any(j=>Inlet(c.Original[face[j]])))continue;
            for(int k=0;k<3;k++)moved.Add(face[k]);
            if(slot==(shell?0:6))continue;
            dry.Add(i);FieldStreams.U16(d,c.FaceAt+32*i+18,1);
        }
        Bin.Check(dry.Count==(shell?55:77),"Unexpected lava inlet in "+c.Member.Leaf+" "+dry.Count);
        for(int i=0;i<c.Links;i++){
            int rec=144+10*i,first=Bin.H(d,rec),second=Bin.H(d,rec+2);
            Bin.Check(second==65535 || dry.Contains(first)==dry.Contains(second),"Split lava link");
            if(dry.Contains(first))FieldStreams.U16(d,rec+8,1);
        }
        var result=Collision.InspectField(d,c.Member);
        for(int i=0;i<c.Points.Length;i++)result.Points[i].Y=moved.Contains(i)?-120:StoneY(c.Original[i]);
        NewStone+=dry.Count;
        return result;
    }
    void FillInlet(){
        var w=World.Layers["w00"];
        var gone=new HashSet<int>(Enumerable.Range(18,18).Concat(Enumerable.Range(38,12)));
        Bin.Check(gone.All(i=>FieldLayout.Slot(w,i)==0) &&
            w.Original[12].DistanceXZ(new V(2746,0,355))<1 && w.Original[42].DistanceXZ(new V(2063,0,1510))<1,
            "Unexpected inlet wall");
        var fit=new StepSbc(w.WithoutWalls(gone),new int[0]);
        fit.Face(12,42,45,0);fit.Face(12,45,13,0);
        World.Layers["w00"]=Collision.InspectField(fit.Write(),w.Member);
        RetiredWalls=gone.Count;
        World.Ground=World.Layers["g00"]=DryBank(Ground,false);
        World.Shell=World.Layers["g00-shell"]=DryBank(World.Shell,true);
        Floor=new AreaSurface(Ground,i=>Primary[2].Contains(FieldLayout.Slot(Ground,i)));
        tied.Clear();
        foreach(int i in Floor.Nodes)tied[Ground.Original[i]]=Ground.Points[i].Y;
        Datum=-120;
    }
}
}
