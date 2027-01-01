using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// All offsets in this class refer to rItemPopSet v0x2003. Its positions
// are independent of the per-rank rItemPopList reward records.
sealed class GatherSite {
    public string File,Category,Basis;
    public int Room,Group,Index,Offset;
    public V Original,Position;
    public float Before,After,Radius,HalfHeight;
    // One eligible record. This mirrors only the spatial part of the two
    // native queries described in reports/v060/gathering.md.
    public bool InRange(V q,bool before) {
        V p=before?Original:Position;
        float x=q.X-p.X,z=q.Z-p.Z;
        return q.Y>=p.Y-HalfHeight && q.Y<p.Y+HalfHeight && x*x+z*z<=Radius*Radius;
    }
    public bool Review {get{return Basis!="Ground" || (Room==4 && Label=="G2.3");}}
    public bool Changed {get{return !Original.Equals(Position);}}
    public string Label {get{return (File.EndsWith("_tuto")?"T":"")+(Category=="Fixed"?"F"+(Group+1):"G"+(Group+1)+"."+(Index+1));}}
}
sealed class FieldGathering {
    public const uint SetType=0x52776ab1,ListType=0x25fd693f;
    readonly List<GatherSite> sites=new List<GatherSite>();
    public IList<GatherSite> Sites {get{return sites.AsReadOnly();}}
    public int Changed {get{return sites.Count(s=>s.Changed);}}
    public static IEnumerable<GatherSite> Decode(string file,byte[] d){
        bool tutorial=file=="m01d_tuto",ice=file=="m04d",mount=file=="m05d";
        bool volcano=file=="m15d",cave=file=="m02d";
        bool day=file=="m17d" || file=="m17d_q60141",night=file=="m18d";
        Bin.Check((day || night || ice || mount || tutorial || volcano || cave || file=="m01d") && d.Length==(day || night?4116:mount?2752:volcano?3436:cave?3552:ice?2524:tutorial?620:4784) &&
            Bin.I(d,0)==0x535049 && Bin.I(d,4)==0x2003 && Bin.I(d,12)==d.Length-52,"Unexpected IPS layout");
        Bin.Check(Bin.Hash(d)==(day?"bd0cd23dc3cf68c66f73f720f0ba7c65ba5ddd47ccb79861d7a6b9322df67467":
            night?"66c12fb4ee4b4d07fee046e4bbfed87f0a40072aa0aa84bfe3eb5c52a7923ab3":
            mount?"6fba7143a6122663831f9d70c41eb1dd10359f47c4d7f7a4c0274985f9ece70c":
            volcano?"82618f891a21b15020a9f6b1f2cff451812ae12d95ed738ff94b451e4dfe73ef":
            cave?"64a27f93a9a8caa66cf0eac53b170d12f0ef6726e125860f5774e85c17f46c83":ice?"92419973c89a1877807e21f2b2055c9b26be89756591dfc2281e64028dc198cd":tutorial?"3c4f4727a97ed108149d69e7325c88fba3e2e2a03d396b4df357dbadf234efd9":
            "a47df775130e930a4bead982ac3190eb62543d2e2ae9adc5b1886a68ce18e6d8"),"Unqualified item set");
        int n=Bin.I(d,8);
        int[] starts={52,52+Bin.I(d,24),52+Bin.I(d,40),d.Length};
        int[] groups=new int[n];
        var rows=new List<GatherSite>();
        for(int section=0;section<3;section++){
            int start=starts[section],next=start+8*n;
            for(int i=0;i<n;i++){
                int at=start+Bin.I(d,start+8*i),count=Bin.I(d,start+8*i+4);
                Bin.Check(at==next && count>=0,"Invalid IPS area offsets");
                if(section==1)groups[i]=count;
                if(section==2)Bin.Check(count==groups[i],"IPS option count");
                next=at+(section==0?36:8)*count;
                for(int j=0;j<count;j++){
                    int p=at+36*j+4,num=1;
                    if(section!=0){
                        p=start+Bin.I(d,at+8*j);num=Bin.I(d,at+8*j+4);
                        Bin.Check(p==next && num>=0,"Invalid IPS group offsets");
                        next=p+(section==1?28:6)*num;
                        if(section==2)continue; // Weighted choices, never coordinates.
                    }
                    for(int k=0;k<num;k++){
                        int xyz=p+28*k;
                        V point=V.Read(d,xyz);
                        rows.Add(new GatherSite{File=file,Category=section==0?"Fixed":"Group",Group=j,
                            Index=k,Room=i,Original=point,Position=point,Offset=xyz+4,
                            Radius=Bin.F(d,xyz+12),HalfHeight=.5f*Bin.F(d,xyz+16)});
                    }
                }
            }
            Bin.Check(next==starts[section+1],"Unexpected IPS section length");
        }
        Bin.Check(rows.Count==(day || night?102:mount?65:volcano?84:cave?87:ice?59:tutorial?9:120),"Unexpected IPS site count");
        Bin.Check(rows.All(p=>p.Radius>0 && p.HalfHeight>0),"Invalid gathering range");
        return rows;
    }
    static float Nearest(Mesh m,V p,float limit,out int face,out V w) {
        face=m.Support(p,limit,out w);
        return face<0?float.NaN:m.Faces[face].Y(m.Original,w);
    }
    public FieldGathering(FieldLayout l){
        var arc=l.World.Shared;
        FieldScenery detached=null;
        foreach(string name in new[]{"m01d","m01d_tuto"}){
            var member=arc.Find(SetType,name);
            Bin.Check(member!=null,"Missing item set");
            foreach(var row in Decode(name,arc.Raw(member)).Where(q=>q.Room==l.Number)){
                V w,p=row.Original;int face;
                var g=l.World.Ground;
                float y=Nearest(g,p,205,out face,out w);
                float target=y;
                string basis="Ground";
                if(face>=0)target=g.Faces[face].Y(g.Points,w);
                else if(l.Number==7) {
                    if(detached==null)detached=new FieldScenery(l);
                    // Two points sit over the central gap. Both SDL candidate
                    // poses are evaluated separately, with a strict residual.
                    foreach(int dy in new[]{0,-1000}){
                        var q=p;q.Y-=dy;
                        y=Nearest(detached.Ground,q,45,out face,out w)+dy;
                        if(face<0)continue;
                        basis=dy==0?"K00 preview":"K00 lowered hypothesis";target=y;break;
                    }
                    if(face<0) {
                        y=Nearest(l.World.Surface,p,45,out face,out w);
                        Bin.Check(face>=0 && row.Offset==0xcec,"Unresolved Area 07 item support");
                        basis="East model lip";target=y;
                    }
                }else if(l.Number==9 && row.Offset==0x484 && l.Level!=null && l.Level.Terraced){
                    // F1 is off the edge of the cap. Its original interaction
                    // volume intersects the intact pillar near the centre.
                    var contact=new V(870,p.Y,-633);
                    y=Nearest(g,contact,row.HalfHeight,out face,out w);
                    Bin.Check(face>=0 && FieldLayout.Slot(g,face)==0 && row.InRange(new V(870,y,-633),true),
                        "Missing upper pillar sample");
                    target=g.Faces[face].Y(g.Points,w);
                    Bin.Check(y==target,"Pillar contact moved");
                    basis="K00 rim (870, -633)";
                }else{
                    // Historical profiles did not sample the Area 09 cap.
                    Bin.Check(l.Number==9 && row.Offset==0x484,"Unresolved item support in "+l.World.Area.Id);
                    basis="Unresolved local support, retained";target=y=p.Y;
                }
                if(l.Level!=null && l.Level.Terraced)target=l.Level.ItemSupport(p,target);
                else if(l.Level!=null && l.Level.Single)target=LevelFloor.Y;
                else if(l.Route){
                    foreach(var t in l.Bank.Faces){
                        V weights;
                        if(t.Project(l.Bank.Points,p,out weights))target=Math.Max(target,t.Y(l.Bank.Points,weights));
                    }
                }
                row.Basis=basis;row.Before=y;row.After=target;
                if(Math.Abs(target-y)>.001f)row.Position.Y=p.Y+(target-y);
                Bin.Check(!float.IsNaN(row.Position.Y) && !float.IsInfinity(row.Position.Y) &&
                    Math.Abs((row.Original.Y-y)-(row.Position.Y-target))<.002f,"Item offset lost");
                sites.Add(row);
            }
        }
        if(l.Number==9 && l.Level!=null)Bin.Check(sites.Count==15 && Changed==1 &&
            sites.Single(s=>s.Changed).Label=="F2","Unexpected Area 09 gathering set");
        if(l.Number==4 || l.Number==7)Bin.Check(sites.Count==(l.Number==4?13:14),"Unexpected item set for focus room");
    }
    public void Merge(Arc shared,Dictionary<Entry,byte[]> edits){
        foreach(var row in sites.Where(s=>s.Changed)) {
            Entry member=shared.Find(SetType,row.File);
            byte[] bytes;
            if(!edits.TryGetValue(member,out bytes))edits.Add(member,bytes=shared.Raw(member));
            Bin.Check(V.Read(bytes,row.Offset-4).Equals(row.Original),"Conflicting IPS edit");
            Bin.Set(bytes,row.Offset,row.Position.Y);
            Bin.Check(V.Read(bytes,row.Offset-4).Equals(row.Position),"Item coordinate read-back");
        }
    }
}
}
