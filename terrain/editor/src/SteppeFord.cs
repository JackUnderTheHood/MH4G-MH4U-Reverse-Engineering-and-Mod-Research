using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed partial class BridgeProfile {
    public readonly bool OpenFord;
    readonly Collision riverSource;
    public readonly Dictionary<Entry,byte[]> LocalScripts=new Dictionary<Entry,byte[]>();

    // The room loader still sees its original model names, controller IDs and
    // switch indices. The two draw controllers and every corresponding
    // world-space effect move below the catch plane, far outside the arena.
    // All their original collision shapes are independently removed.
    const float Drop=6000;
    static byte[] LowerScene(byte[] src,int expected,V shift){
        var dst=(byte[])src.Clone();
        int edits=0;
        for(int i=0;i<Bin.H(src,6);i++){
            int r=24+i*24;
            int s=Bin.I(src,20)+Bin.I(src,r+8);
            string key=Bin.Name(src,s,Math.Min(40,src.Length-s));
            if(key!="mBasePos" && key!="mCameraCheckPos" &&
               key!="mKowareSeReqPos" && key!="KowareEftPos")continue;
            Bin.Check(Bin.H(src,r)==0x1407,"Invalid crossing position track");
            for(int j=0;j<Bin.H(src,r+2);j++){
                int at=Bin.I(src,r+20)+16*j;
                V p=V.Read(src,at)+shift;
                Bin.Check(p.Y < -5900,"Unexpected bridge key");
                p.Write(dst,at);edits++;
            }
        }
        Bin.Check(edits==expected,"Incomplete crossing tracks");
        return dst;
    }
    public void Retire(Model model,Entry controller,Arc room,bool east,V origin){
        var scene=room.Raw(controller);
        var extra=room.Find(0x4c0db839,east?"m01a04d-e00":"m01a04d-e01");
        var effects=room.Raw(extra);
        Bin.Check(OpenFord && Bin.Hash(scene)==(east?
            "b36d427cdb120396564adf0d5648474ac99466004c86a82752c128ac1e238a7c":
            "0fb5600236bcfa26223c63f287a4b71b1910f267a6ca6129da94702e3d95a3aa") &&
            Bin.Hash(effects)==(east?
            "f0af70b37634f69a879a109433b11f401a4d7bcbd3994aff59f75b51a23482ae":
            "9d05581606f1717933e57e80c4579fef010928077b7e4acdd2a3f473ea9f4792"),"Unrecognized crossing or effect");
        V shift=new V(-4448-origin.X,-Drop,-5280-origin.Z);
        origin+=shift;
        Bin.Check(origin.Y+650 < -5000 && model.Original.All(p=>p.Y+origin.Y < -5000),
            "Former span inside the playable height range");
        Origins.Add(model.Member.Leaf,origin);
        Scripts.Add(controller,LowerScene(scene,7,shift));
        LocalScripts.Add(extra,LowerScene(effects,3,shift));
    }

    // Ring 0..7. River banks 8..15 and 16..23 follow the two source G00
    // material boundaries from west to east. The same partition is used
    // on both ground meshes, including the former shell openings.
    static readonly int[] northBank={
        3,14,15, 3,13,14, 2,13,3, 1,13,2, 1,12,13, 12,10,11, 1,10,12, 8,10,1, 8,9,10
    };
    static readonly int[] southBank={
        0,17,16, 18,20,19, 17,20,18, 21,23,22, 21,5,23, 20,5,21, 20,6,5, 17,6,20, 0,6,17, 0,7,6
    };
    static readonly int[] waterway={
        14,4,15, 4,22,23, 14,22,4, 13,22,14, 13,21,22, 12,21,13, 12,20,21, 11,20,12,
        11,19,20, 10,19,11, 9,19,10, 9,18,19, 8,18,9, 8,17,18, 8,16,17
    };
    V[] perimeter;
    public bool WithinFord(V p){
        for(int j=0;j<perimeter.Length;j++){
            V a=perimeter[j],b=perimeter[(j+1)%perimeter.Length];
            if((b-a).Cross(p-a).Y>0)return false;
        }
        return true;
    }
    V Shore(int index){
        V p=riverSource.Original[index];p.Y=Bed;return p;
    }
    V Meet(V[] ring,int a,int b,int i){
        V p=Shore(a),d=Shore(b)-p,e=ring[i+1]-ring[i];
        float t=(ring[i]-p).Cross(e).Y/d.Cross(e).Y;
        Bin.Check(t>0 && t<1,"Unrecognized river boundary");
        return p+d*t;
    }
    // The original outer polygon intersects several long source faces at
    // non-representable coordinates. Keep those intersections away from
    // the contact rim. The final strip reaches a fraction of one unit past
    // the trim line to cover single-precision shared-edge rounding.
    internal static V Margin(V p,bool seal){
        V center=new V(980,Bed,-670);
        return p+(p-center)*(seal?3/4096f:2/4096f);
    }
    public void FordBed(V[] ring,StepSbc fit,List<Tri> keep,List<int> slots,int water){
        Bin.Check(OpenFord && ring.Length==8 && ring.All(q=>q.Y==Bed) &&
            (water==0 || water==12 || water==13),"Unknown ford layer");
        perimeter=ring;
        var points=new List<V>(ring);
        points.Add(Meet(ring,542,544,0));
        points.AddRange(new[]{544,737,736,735,731,732}.Select(Shore));
        points.Add(Meet(ring,732,733,3));
        points.Add(Meet(ring,543,541,0));
        points.AddRange(new[]{541,739,718,719,722,729}.Select(Shore));
        points.Add(Meet(ring,729,726,4));
        int rock=water==0?0:water+3,soil=water==0?0:water+1;
        int start=fit.Points.Count;
        foreach(var p in points)fit.Add(p);
        var shared=new Dictionary<V,int>();
        Func<int,int,int> midpoint=(i,j)=>{
            V p=(points[i]+points[j])*.5f;
            int k;
            if(!shared.TryGetValue(p,out k))shared.Add(p,k=fit.Add(p));
            return k;
        };
        // Share midpoints across material seams. Four smaller triangles per
        // face keep the original link slots occupied without overlapping
        // copies or raised ledge attributes.
        double twice=0;
        foreach(var strip in new[]{northBank,southBank,waterway}){
            int slot=strip==waterway?water:strip==northBank?rock:soil;
            for(int k=0;k<strip.Length;k+=3){
                int a=strip[k],b=strip[k+1],c=strip[k+2];
                float area=(points[b]-points[a]).Cross(points[c]-points[a]).Y;
                Bin.Check(area>4,"Folded river bed");twice+=area;
                int ab=midpoint(a,b),bc=midpoint(b,c),ca=midpoint(c,a);
                keep.Add(new Tri(start+a,ab,ca,0));keep.Add(new Tri(ab,start+b,bc,0));
                keep.Add(new Tri(ca,bc,start+c,0));keep.Add(new Tri(ab,bc,ca,0));
                for(int j=0;j<4;j++)slots.Add(slot);
            }
        }
        Bin.Check(Math.Abs(twice-10756490)<4,"Incomplete river bed");
        var edge=new[]{0,16,8,1,2,3,15,4,23,5,6,7};
        var path=new List<int>();
        var materials=new[]{soil,water,rock,rock,rock,rock,water,water,soil,soil,soil,soil};
        for(int i=0;i<edge.Length;i++){
            path.Add(start+edge[i]);path.Add(midpoint(edge[i],edge[(i+1)%edge.Length]));
        }
        int rim=fit.Points.Count;
        foreach(int id in path)fit.Add(Margin(fit.Points[id],true));
        for(int i=0;i<path.Count;i++){
            int j=(i+1)%path.Count;
            keep.Add(new Tri(path[i],path[j],rim+i,0));
            keep.Add(new Tri(path[j],rim+j,rim+i,0));
            slots.Add(materials[i/2]);slots.Add(materials[i/2]);
        }
    }
}
}
