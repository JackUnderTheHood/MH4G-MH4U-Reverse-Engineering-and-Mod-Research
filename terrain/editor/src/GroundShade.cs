using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// Rebalance the near-ground vertex colours after the final mesh insertions.
// Terrain patches, their blends and the old shelves use different vertex
// densities. Estimate the broad exposure in world space so a dense trim
// strip cannot dictate the light on the entire clearing.
sealed partial class LevelDesign {
    internal static bool SoilPart(int area,int part){
        return SoilMean(area,part)>0;
    }
    // Rounded means of (R + 2G + B) / 4 in the original base-level
    // textures. Only apply a partial correction so the different types
    // of soil remain distinct. No game texture or material is rewritten.
    internal static int SoilMean(int area,int part){
        if(area==7)return part>=3 && part<=8?117:part>=11 && part<=13?63:0;
        if(area!=8)return 0;
        switch(part){
        case 10:case 11:case 12:return 117;
        case 13:return 144;
        case 18:case 19:case 21:return 83;
        case 22:case 30:return 97;
        case 23:return 105;
        case 26:return 108;
        case 27:case 28:return 96;
        case 29:return 143;
        case 57:return 93;
        default:return 0;
        }
    }
    float AboveBed(V p){return p.Y-(Single?LevelFloor.Y:MeadowBed(p));}
    static float Brightness(byte[] d,int at){
        return (d[at]+2*d[at+1]+d[at+2])*.25f;
    }
    // Use the upper envelope of nearby rock and canopy samples. Keep the
    // shadow soft at cell boundaries. The sky and distant models do not
    // cast shadows in this estimate.
    V[] Overhead(Model ground){
        var samples=new List<V>();
        foreach(var row in Plan.Models){
            if(row!=Plan.Surface && (!Single || !row.Name.EndsWith("-nolight")))continue;
            var mesh=row==Plan.Surface?ground:(Model)row.Mesh;
            for(int j=0;j<mesh.Groups.Length;j++){
                if(!Single && (j==9 || (j>=32 && j<=35) || j==44 || j==45 || j==52 || j==53 || j==55))continue;
                var g=mesh.Groups[j];
                for(int i=g.Start;i<g.Start+g.Count;i++){
                    var p=mesh.Points[i];float h=AboveBed(p);
                    if(h<180 || h>3300 || Math.Abs(p.X)>7600 || Math.Abs(p.Z)>8900)continue;
                    float reach=Math.Min(1550,640+h*.39f);
                    samples.Add(new V(p.X,reach,p.Z));
                }
            }
        }
        return samples.ToArray();
    }
    static float Shelter(V p,V[] samples){
        float best=0;
        foreach(var s in samples){
            float x=p.X-s.X,z=p.Z-s.Z;
            float d=x*x+z*z;
            if(d>=s.Y*s.Y)continue;
            float f=1-d/(s.Y*s.Y);
            best=Math.Max(best,f*f*Math.Min(1,(s.Y-640)/350));
        }
        return best;
    }
    internal float FloorExposure(V p) {
        return Exposure(p)*Window(AboveBed(p),-65,-12,106,156)*
            Blend(((Single?7400:5450)-p.DistanceXZ(new V()))/1060);
    }
    void BalanceGround(Model mesh){
        int n=Plan.Number;
        Bin.Check(mesh.Member.Leaf==(Single?"m01a07d":"m01a08d") &&
            mesh.Groups.Length==(Single?16:58),"Unrecognised light receiver");
        var bytes=mesh.Bytes;
        var amount=new float[mesh.Points.Length];
        var albedo=new int[amount.Length];
        foreach(var t in mesh.Faces){
            if(!SoilPart(n,t.Part))continue;
            Bin.Check(mesh.Groups[t.Part].Stride==28,"Ground colour format");
            float up=t.Cross(mesh.Points).Unit.Y;
            if(up<=.46f)continue;
            for(int k=0;k<3;k++){
                amount[t[k]]=Math.Max(amount[t[k]],Blend((up-.46f)/.39f));
                albedo[t[k]]=SoilMean(n,t.Part);
            }
        }
        var canopy=Overhead(mesh);
        var cells=new Dictionary<Tuple<int,int>,List<V>>();
        var receivers=new List<int>();
        for(int i=0;i<amount.Length;i++){
            if(amount[i]==0)continue;
            V p=mesh.Points[i];float h=AboveBed(p);
            // Keep the upper paths, portal cores, vertical returns and
            // buried passes out of the exposure estimate.
            amount[i]*=Exposure(p)*Window(h,-65,-12,106,156)*
                Blend(((Single?7400:5450)-p.DistanceXZ(new V()))/1060);
            if(amount[i]<=0)continue;
            receivers.Add(i);
            var key=Tuple.Create((int)Math.Floor(p.X/420),(int)Math.Floor(p.Z/420));
            List<V> bin;
            if(!cells.TryGetValue(key,out bin))cells.Add(key,bin=new List<V>());
            bin.Add(new V(p.X,Brightness(bytes,mesh.Offset[i]+24),p.Z));
        }
        var field=cells.Values.Select(a=>new V(a.Average(p=>p.X),a.Average(p=>p.Y),a.Average(p=>p.Z))).ToArray();
        foreach(int i in receivers){
            var p=mesh.Points[i];float h=AboveBed(p);
            int at=mesh.Offset[i]+24;
            float light=Brightness(bytes,at),baseLight=Single?56:68;
            float sum=baseLight*3,weight=3;
            foreach(var q in field){
                float dx=p.X-q.X,dz=p.Z-q.Z;
                float f=1-(dx*dx+dz*dz)/(1640*1640);
                if(f<=0)continue;
                sum+=q.Y*f*f;weight+=f*f;
            }
            float broad=baseLight+.20f*(sum/weight-baseLight);
            float target=broad-(Single?16:19)*Shelter(p,canopy)+6*Blend((h-34)/64);
            // Retain a fraction of fine native contrast and local colour.
            // A shared shift preserves hue on soil and grass blend passes.
            // Correct proportionally on dark soil. In particular the
            // two court textures have nearly a 2:1 ratio of base means.
            float gain=(Single?106f:103f)/albedo[i]-1;
            target+=(target+34)*Math.Max(-.18f,Math.Min(.65f,(Single?.93f:.80f)*gain));
            target=Math.Min(Single?117:114,target);
            float tone=target+(Single?.12f:.15f)*(light-target);
            for(int k=0;k<3;k++){
                float old=bytes[at+k],value=tone+.84f*(old-light);
                float mixed=old+amount[i]*(value-old);
                bytes[at+k]=(byte)Math.Round(Math.Max(0,Math.Min(127,mixed)));
            }
        }
        Bin.Check(receivers.Count>400,"Missing ground colour stream");
    }
}
}
