using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // Each interior sample adds one vertex, two faces and two links.
    // Restrict mesh growth to the reviewed static sheets.
    internal static int ShellSamples(string leaf){
        switch(leaf){
            case "m05a03d-a-g00-shell":return 12;
            case "m05a05d-a-g00-shell":case "m02a01d-a-g00-shell":case "m15a09d-a-g00-shell":return 6;
            case "m02a07d-a-g00-shell":return 2;
            case "m17a02d-a-g00-shell":case "m18a02d-a-g00-shell":return 4;
            case "m15a08d-a-g00-shell":return 1;
            default:return 0;
        }
    }
    // Split both sides of every shared edge. Keep the original boundary,
    // every source point and all switched parts. A jump, if present, has
    // already been encoded on a separate part of this sheet.
    Collision FitActorShell(Collision c){
        var fit=new StepSbc(c,new int[0]);
        int samples=ShellSamples(c.Member.Leaf);
        Bin.Check(samples>0 && c.Member.Leaf==Name+"d-a-g00-shell" &&
            fit.VertexStart==(Code==1509?78:0) && fit.FaceStart==(Code==1509?75:0) &&
            fit.Part==c.Parts-1,"Unexpected actor floor in "+Name);
        var faces=fit.Faces.ToList();
        var slots=fit.Slots.ToList();
        var parents=new SortedSet<int>();
        Action<int,int,float,Func<V,float>> split=(start,end,t,height)=>{
            int a=start-fit.VertexStart,b=end-fit.VertexStart;
            V q=fit.Points[a]+(fit.Points[b]-fit.Points[a])*t;
            q.Y=height(q);
            int cut=fit.Add(q),sign=0,count=0,limit=faces.Count;
            for(int i=0;i<limit;i++){
                var f=faces[i];
                for(int j=0;j<3;j++){
                    int x=f[j],y=f[(j+1)%3],z=f[(j+2)%3];
                    if(!((x==a && y==b) || (x==b && y==a)))continue;
                    if(i<fit.FaceCount)parents.Add(i);
                    faces[i]=new Tri(x,cut,z,0);
                    faces.Add(new Tri(cut,y,z,0));
                    slots.Add(slots[i]);
                    count++;sign+=x==a?1:-1;
                    break;
                }
            }
            Bin.Check(count==2 && sign==0,"Expected a paired interior actor edge");
        };
        // A raised bank can introduce a second error on its far side.
        // Constrain that child to its own bed and keep its three old sides.
        Action<int,V> inset=(index,q)=>{
            Bin.Check(index>=fit.FaceCount || parents.Contains(index),"Expected a subdivided face");
            var f=faces[index];
            V w;
            Bin.Check(f.Project(fit.Points.ToArray(),q,out w) && Math.Min(w.X,Math.Min(w.Y,w.Z))>.1f,
                "Hollow contact outside the intended child");
            int v=fit.Add(q);
            faces[index]=new Tri(f.A,f.B,v,0);
            faces.Add(new Tri(f.B,f.C,v,0));
            faces.Add(new Tri(f.C,f.A,v,0));
            slots.Add(slots[index]);slots.Add(slots[index]);
        };
        Func<int,Func<V,float>> bed=slot=>p=>{
            var seat=Floor.At(p);
            Bin.Check(seat.Outside==0 && FieldLayout.Slot(Ground,seat.Face)==slot &&
                (Code!=1509 || Ground.Material(seat.Face)==10),"Actor floor left the reviewed bank");
            return seat.Target;
        };
        int[] expected;
        if(Code==503){
            // Cut both long diagonals where the stock approach reaches
            // the new upper floor. Preserve the outside edges and slots.
            var bank=Physical["g00"];
            var solid=new AreaSurface(bank,i=>Zone(bank,i)==5 && (bank.Kind(i)==0 || bank.Kind(i)==4));
            Func<V,float> target=q=>{
                var hit=solid.At(q);
                Bin.Check(hit.Outside==0 && Math.Abs(hit.Y-q.Y)<135,"Missing 08 approach");
                return hit.Y;
            };
            Bin.Check(fit.VertexCount==175 && fit.FaceCount==211,"Unexpected pass sheet");
            // The coarse sheet cuts across the sharp bends at the throat.
            // Split both sides of each internal diagonal in the pass.
            split(74,86,.51f,target);split(83,86,.655f,target);split(87,74,.20f,target);
            split(175,83,.20f,target);split(176,86,.51f,target);
            V turn=new V(-141,Datum+MountRise,-6764);
            turn.Y=target(turn);
            inset(211,turn);
            split(175,86,.45f,target);split(86,87,.8f,target);
            split(87,93,.23f,target);split(94,86,.74f,target);
            split(179,175,.42f,target);split(86,182,.49f,target);
            expected=new[]{86,90,92,98,114,118,120};
        }else if(Code==505){
            // Compressing the bank changes how the coarser shell samples
            // its curved lip. Preserve the perimeter and both ends of
            // every existing edge. Seat the inserts on the moved bank.
            var bank=Physical["g00"];
            var solid=new AreaSurface(bank,i=>Zone(bank,i)==4 && (bank.Kind(i)==0 || bank.Kind(i)==4));
            Func<V,float> target=q=>{
                var hit=solid.At(q);
                Bin.Check(hit.Outside==0 && Math.Abs(hit.Y-q.Y)<85,"Missing Mount bank contact");
                return hit.Y;
            };
            int first=fit.VertexCount;
            split(70,69,.47f,target);split(39,70,.54f,target);
            split(39,84,.56f,target);split(39,41,.46f,target);
            split(first+3,55,.36f,target);split(first,39,.41f,target);
            expected=new[]{20,27,35,67,77,92};
        }else if(Code==201){
            split(3,176,.43f,bed(9));split(3,1,.60f,bed(9));
            split(3,0,.47f,bed(5));split(3,4,.66f,bed(5));
            inset(fit.FaceCount+2,Ground.Points[367]);
            V tip=fit.Points[fit.VertexCount+2]*.15f+fit.Points[0]*.55f+fit.Points[4]*.3f;
            tip.Y=bed(5)(tip);
            inset(fit.FaceCount+4,tip);
            expected=new[]{1,3,4,233,243};
        }else if(Code==1509){
            split(169,113,.20f,bed(2));split(169,170,.24f,bed(2));
            split(111,99,.14f,bed(2));split(111,106,.34f,bed(2));
            V inner=new V(2708,66,1271);
            inner.Y=bed(2)(inner);
            inset(fit.FaceCount+5,inner);
            V outer=new V(3135,106,784);
            outer.Y=bed(2)(outer);
            inset(93-fit.FaceStart,outer);
            expected=new[]{93,127,162,165,210,213};
        }else if(Code==207){
            // Two edges descend past the eastern floor toward the rim.
            // Preserve the type 63 material and the outer endpoints.
            split(167,27,.68f,bed(13));split(167,168,.68f,bed(13));
            expected=new[]{191,192,193};
        }else if(Code==1508){
            // The primary floor has two sheets here. The shell endpoints
            // follow the upper one. Restore the missing midpoint and allow
            // one extra unit below the upper surface for the low query.
            split(8,7,.5f,q=>{
                V top=Ground.Points[1368],bottom=Ground.Points[1267];
                Bin.Check(top.DistanceXZ(q)<.01f && top.DistanceXZ(bottom)<.01f &&
                    Math.Abs(top.Y-bottom.Y-100)<.01f,"Unexpected double sheet");
                return top.Y-2;
            });
            expected=new[]{2,27};
        }else{
            // Only the inner ridge follows the primary sheet. Keep the
            // existing peripheral dip on the west and blend out on the east.
            const float peak=1f/7,stop=.6f;
            int pivot=fit.VertexCount;
            V a=fit.Points[63],edge=fit.Points[55]-a;
            V original=a+edge*peak;
            V sample=Ground.Points[544]+(Ground.Points[993]-Ground.Points[544])*peak;
            Bin.Check(sample.DistanceXZ(original)<.01f,"Unexpected Dunes bank");
            float shift=sample.Y-original.Y;
            split(63,55,peak,q=>sample.Y);
            split(pivot,55,(stop-peak)/(1-peak),q=>a.Y+edge.Y*stop);
            split(61,pivot,.4f,q=>q.Y-.4f*shift);
            split(62,pivot,.25f,q=>q.Y-.125f*shift);
            expected=new[]{38,680};
        }
        Bin.Check(parents.Select(i=>i+fit.FaceStart).SequenceEqual(expected) &&
            faces.Count==fit.FaceCount+2*samples && fit.Points.Count==fit.VertexCount+samples,
            "Actor floor footprint");
        var points=fit.Points.ToArray();
        fit.Replace(parents);
        foreach(int i in parents.Concat(Enumerable.Range(fit.FaceCount,2*samples))){
            var f=faces[i];
            Bin.Check(f.Cross(points).Unit.Y>.5f,"Invalid actor floor inclination in "+Name);
            fit.Face(f.A,f.B,f.C,slots[i]);
        }
        return Collision.InspectField(fit.Write(),c.Member);
    }
}
}
