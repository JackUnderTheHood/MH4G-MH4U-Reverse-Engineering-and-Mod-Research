using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    static bool WestPass(V p){return p.X< -850 && p.Z> -1000 && p.Z<1850 && p.Y>=4000 && p.Y<7100;}
    // Map the two retained lips using their own foot and head positions.
    // Keep the small below-floor aprons and above-lip offsets at their
    // authored sizes. One column used to meet three different terraces.
    float VineHeight(V p){
        if(p.Y>=7000)return p.Y;
        if(p.X< -850 && p.Z> -1000)return p.Y+mountTrim;
        int[] near=mountRim.OrderBy(t=>p.DistanceXZ(Ground.Original[t[0]])).First();
        V a=Ground.Original[near[0]],b=Ground.Original[near[1]];
        float y=p.Y;
        if(Math.Abs(p.X-3019)<2 && Math.Abs(p.Z+2149)<2 && y<=3772)
            return Datum+(y<3038?y-3054:(y-3771.1692f)*.0218f);
        if(y<=a.Y)return Datum+y-a.Y;
        if(y>=b.Y)return Datum+MountRise+y-b.Y;
        return Datum+MountRise*((y-a.Y)/(b.Y-a.Y));
    }
    float MountDrift(V p){
        if(Number==5)return LowerCorrection(p)*Fade((6000-Math.Abs(p.Y))/3400);
        if(WestPass(p))return mountTrim;
        if(p.Y>7100)return 0;
        var hit=Floor.At(p);
        float delta=hit.Delta;
        if(hit.Outside>30 || Math.Abs(p.Y-hit.Y)>300){
            float t=Fade(Math.Max((hit.Outside-30)/730,(Math.Abs(p.Y-hit.Y)-300)/1350));
            delta+=t*(Floor.MeanShift(p,720)-delta);
        }
        return delta*Fade((4950-hit.Outside)/3100)*Fade((7100-p.Y)/1200);
    }
    float MountLayerY(Collision c,V p,string key,int slot){
        float y;
        if(Number==3 && key.StartsWith("w00") && Math.Abs(p.X-3019)<2 && Math.Abs(p.Z+2149)<2 && p.Y<=3772)return VineHeight(p);
        if(mountGround.TryGetValue(p,out y))return y;
        if(Number==5){
            if(key=="g00-shell"){
                var low=mountLow.At(p);
                if(low.Outside<1 && Math.Abs(low.Y-p.Y)<120)return Datum;
            }
            if(key=="g00" || key=="g00-shell" || key=="w00" && (slot<10 || slot>=13 && slot<=15) ||
                key=="w00-shell" && slot!=0)return p.Y+LowerCorrection(p);
            return p.Y+MountDrift(p);
        }
        if(key=="g00-shell" || key=="g00"){
            if(WestPass(p) || (key=="g00" && slot==1))return p.Y+mountTrim;
            return MountFloor(p);
        }
        if(key=="w00-shell" && slot<5 || key=="w00" && (slot==1 || slot==2 || slot==3 ||
            slot>=5 && slot<=8 || slot>=14 && slot<=29))return VineHeight(p);
        float other=p.Y+MountDrift(p);
        if(key=="w00" && (p.Y==1000 || p.Y==9000))return other;
        return PassY(p,other);
    }
    void MountLayer(Collision c,string key){
        Bin.Check(c.Parts==1 && c.StaticPart()==0,"Unexpected Mount switch part");
        bool main=c==Ground,shell=key=="g00-shell";
        int[] slots=Enumerable.Repeat(-1,c.Original.Length).ToArray();
        for(int i=0;i<c.Faces.Length;i++){
            int slot=FieldLayout.Slot(c,i);
            for(int k=0;k<3;k++){
                int j=c.Faces[i][k];
                if(slots[j]<0 || c.Kind(i)==4 || c.Kind(i)==81 || c.Kind(i)==241)slots[j]=slot;
            }
        }
        var locked=new HashSet<V>();
        for(int j=0;j<c.Points.Length;j++){
            V p=c.Original[j];int slot=slots[j];
            if(slot<0 || main && slot==(Number==3?12:4)){
                locked.Add(p);
                continue;
            }
            c.Points[j].Z=MountDepth(p);
            if(Code==503 && key=="w00-shell" && (j==257 || j==208)){
                // Recess the secondary rock at the bend. Keep the welded
                // crest and a slight outward pitch to preserve winding.
                V corner=j==257?new V(2191.7483f,0,-3079.4014f):new V(2703.3284f,0,-2915.3281f);
                Bin.Check(slot==5 && p.DistanceXZ(corner)<.02f,"Unexpected shell corner");
                c.Points[j].Z-=j==257?80:68;
                locked.Add(p);
            }
            if(Code==503 && key=="w00" && (j==332 || j==333)){
                // A single rear guard corner came within 13 units of
                // the new climb. Keep its connected planes behind the
                // wall, clear of the crest and the front contact sheet.
                Bin.Check(slot==11 && p.DistanceXZ(new V(2917.725f,0,-2369.483f))<.01f,"Unexpected inner guard");
                c.Points[j].Z-=180;
                locked.Add(p);
            }
            if(main || shell || mountGround.ContainsKey(p) || Number==3 && (WestPass(p) || PassWeight(p)==1))locked.Add(p);
        }
        if(Code==505 && key=="w00")AlignMountExits(c,locked);
        MountProjection.Fit(c,true,true,locked);
        for(int j=0;j<c.Points.Length;j++){
            V p=c.Original[j];int slot=slots[j];
            if(slot<0 || main && slot==(Number==3?12:4))continue;
            c.Points[j].Y=MountLayerY(c,p,key,slot);
            if(Code==503 && shell && (j==97 || j==86)){
                // Seat the two inner knots before recomputing the normals
                // and spatial bounds of all neighbouring parent faces.
                var hit=Floor.At(p);
                Bin.Check(hit.Outside==0 && Zone(Ground,hit.Face)==5 && p.Z< -6400 &&
                    Math.Abs(c.Points[j].Y-hit.Target)<60,"Unexpected pass contact");
                c.Points[j].Y=hit.Target;
            }
        }
        // All primary columns are exact. Free environmental hull contacts
        // can move just enough to prevent a reversal on a long triangle.
        MountProjection.Fit(c,false,true,locked);
        if(main)foreach(int j in Floor.Nodes)
            Bin.Check(c.Points[j].Y==mountGround[c.Original[j]] && c.Points[j].Z==MountDepth(c.Original[j]),
                "Moved an established Mount contact");
    }
}
}
