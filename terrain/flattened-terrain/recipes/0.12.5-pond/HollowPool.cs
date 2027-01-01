using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class Collision {
    // At the former step the bed and bank use separate copies of each
    // endpoint. Reciprocal edge tests on the CPU can both round outwards.
    // Extend only the wet copy by 1/16 unit into the matching flat floor.
    // No dry vertex, contact height or material changes in this pass.
    internal Collision SealPool(){
        bool shell=Member.Leaf=="m02a09d-a-g00-shell";
        Bin.Check((shell || Member.Leaf=="m02a09d-a-g00") && Parts==1 && Changes==0 &&
            Faces.Length==(shell?664:1202) && Links==(shell?636:1191),"Unexpected pond layer");
        int wet=shell?7:13;
        var drySlots=shell?new[]{4,8}:new[]{11,14};
        var dry=new HashSet<int>();
        var shore=new HashSet<V>();
        for(int i=0;i<Faces.Length;i++)if(drySlots.Contains(FieldLayout.Slot(this,i))){
            var t=Faces[i];
            for(int j=0;j<3;j++){
                dry.Add(t[j]);shore.Add(Original[t[j]]);
            }
        }
        V[] normal=new V[Original.Length];
        for(int i=0;i<Faces.Length;i++)if(FieldLayout.Slot(this,i)==wet){
            var t=Faces[i];
            for(int j=0;j<3;j++){
                int a=t[j],b=t[(j+1)%3];
                if(!shore.Contains(Original[a]) || !shore.Contains(Original[b]))continue;
                V v=Original[b]-Original[a];
                V n=new V(v.Z,0,-v.X).Unit;
                if(n.Dot(Original[t[(j+2)%3]]-Original[a])>0)n=n*(-1);
                if(!dry.Contains(a))normal[a]+=n;
                if(!dry.Contains(b))normal[b]+=n;
            }
        }
        for(int i=0;i<normal.Length;i++)if(normal[i].Length>0){
            Bin.Check(Math.Abs(Original[i].Y-52.90819)<.001,"Unexpected pond height");
            Points[i]+=normal[i].Unit*.0625f;
        }
        Bin.Check(Changes==53,"Expected 53 independent wet vertices, found "+Changes);
        return RebuildGrid(true);
    }
}
}
