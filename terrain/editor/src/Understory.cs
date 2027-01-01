using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class Collision {
    // The alternate floor under the destructible pillar is a separate
    // part. Extend the two body skirts only at their original bottom.
    bool UnderstoryPart(int part,V p,V q) {
        if(Member.Leaf=="m01a09d-a-g00-shell")
            return part==2 && q.Y<0 && p.Y==LevelDesign.VineBed;
        bool body=(Member.Leaf=="m01a09d-a-w00" && part==1) ||
                  (Member.Leaf=="m01a09d-a-w00-shell" && part==0);
        return body && Math.Abs(q.Y+442.03174f)<.002f && p.Y==LevelDesign.VineBed-315;
    }
}
sealed partial class LevelDesign {
    // The plane runs up to the lip of the original nest. Keep its bone
    // bed, rim, water surfaces and all overlaid step contacts at stock Y.
    public const float VineBed=-344;
    internal static bool BelowWeb(int slot){return slot>=11 && slot<=23;}
    internal static bool Nest(int slot){
        return slot==11 || slot==12 || slot==14 || slot==16 || (slot>=20 && slot<=23);
    }
    static bool On(Collision c,int face,string key) {
        int slot=FieldLayout.Slot(c,face);
        if(key=="g00-shell")return slot!=1 && slot!=4 && c.Faces[face].High(c.Original).Y<1400;
        return key=="cam" && c.Faces[face].High(c.Original).Y<1400;
    }
    void GradeClearing(Collision g){
        var fixedBed=new HashSet<int>();
        var flat=new HashSet<int>();
        var exterior=new HashSet<int>();
        for(int i=0;i<g.Faces.Length;i++){
            int slot=FieldLayout.Slot(g,i);
            if(!BelowWeb(slot) && slot!=34)continue;
            var set=Nest(slot)?fixedBed:slot==34?exterior:flat;
            for(int k=0;k<3;k++)set.Add(g.Faces[i][k]);
        }
        Bin.Check(flat.Intersect(fixedBed).Count()==20,"Unexpected nest rim");
        // The exterior apron doubles back underneath both sides of the bowl.
        // Raising it can intercept a downward query above an unchanged bed.
        int[] apron={969,970,971,997,998};
        Bin.Check(apron.All(i=>exterior.Contains(i) && !flat.Contains(i)),"Unexpected lower apron");
        fixedBed.UnionWith(apron);
        foreach(int i in flat.Concat(exterior))
            if(!fixedBed.Contains(i) && g.Original[i].Y<1200)g.Points[i].Y=VineBed;
        // Five outer corners distribute the rise from the original rim
        // over the nearest ring. No new links or cuts through the nest.
        g.Points[700].Y=-461;g.Points[755].Y=-425;g.Points[701].Y=-380;
        g.Points[702].Y=-355;g.Points[752].Y=-374;
        int held=0,level=0,join=0,web=0;
        for(int i=0;i<g.Faces.Length;i++){
            var t=g.Faces[i];int slot=FieldLayout.Slot(g,i);
            if(slot==34)continue;
            if(Nest(slot) || !BelowWeb(slot)){
                Bin.Check(!t.Changed(g.Original,g.Points),"Changed nest or upper surface");
                if(Nest(slot))held++;
                if(slot>=1 && slot<=10)web++;
            }else if(t.Low(g.Points).Y==VineBed && t.High(g.Points).Y==VineBed)level++;
            else {
                Bin.Check(Math.Abs(t.Cross(g.Points).Unit.Y)>.983f,"Steep nest transition");
                join++;
            }
        }
        Bin.Check(level==461 && join==43 && held==296 && web==530,"Unrecognized clearing");
    }
    void LowerSupport(Collision c,string key){
        var mask=new bool[c.Original.Length];
        int count=0;
        for(int i=0;i<c.Faces.Length;i++)if(On(c,i,key)){
            count++;for(int k=0;k<3;k++)mask[c.Faces[i][k]]=true;
        }
        Bin.Check(count==(key=="cam"?38:343),"Unrecognized lower support "+key+" "+count);
        for(int i=0;i<mask.Length;i++)if(mask[i]){
            V p=c.Original[i];var site=Sheet(p);
            if(site.Fixed)continue;
            c.Points[i].Y=key=="cam"?p.Y+(site.After-site.Before):site.After;
        }
        for(int i=0;i<c.Faces.Length;i++)if(!On(c,i,key))
            Bin.Check(!c.Faces[i].Changed(c.Original,c.Points),"Changed upper auxiliary surface");
    }
    // Keep the native step strips around the nest. The climb on the
    // nest side is also fixed. Move only the feet of the other climbs.
    void LowerWalls(Collision c,bool shell){
        var slots=new int[c.Original.Length];
        for(int j=0;j<c.Faces.Length;j++){
            int slot=FieldLayout.Slot(c,j);
            for(int k=0;k<3;k++)slots[c.Faces[j][k]]|=1<<slot;
        }
        for(int i=0;i<slots.Length;i++){
            V p=c.Original[i];float y=p.Y;
            int tags=slots[i];
            if((tags&(shell?0xc0:0x1800))!=0)continue;
            else if((tags&(shell?1:1<<28))!=0 && Math.Abs(p.Y+442.03174f)<.002f)y=VineBed-315;
            else if(shell){
                if((tags&((1<<1)|(1<<9)|(1<<4)|(1<<3)))!=0)continue;
                if((tags&((1<<2)|(1<<5)|(1<<10)|(1<<11)))!=0 && p.Y<1400)y=VineBed-8;
                else if((tags&(1<<8))!=0 && p.Y<1350){
                    var site=Sheet(p);
                    if(!site.Fixed && p.Y<site.Before+130)y=site.After-10+(p.Y-site.Before)*.15f;
                }
            }else{
                if((tags&((1<<24)|(1<<25)|(1<<26)))!=0 && p.Y<0)y=VineBed-310+p.Y*.09f;
                else if((tags&((1<<19)|(1<<20)))!=0 && p.Y>0 && p.Y<800)
                    y=VineBed+(p.Y-UnderBase(p));
                else if((tags&((1<<8)|(1<<9)))!=0 && p.Y<0 && p.Y> -980)
                    // Both short climbs have a lower contact and a second
                    // corner about 100 units above it. Retain that spacing.
                    y=VineBed+(p.Y-UnderBase(p));
            }
            c.Points[i].Y=y;
        }
    }
    byte[] UnderstoryInfo(byte[] source){
        // The two tagged 05 arrivals are above the floor. Leave their
        // altitude, exit volumes and the elevated 04 arrival untouched.
        Bin.Check(source.Length==156 && Bin.I(source,0)==0x534953 && Bin.I(source,4)==6 &&
            Bin.I(source,24)==0 && Bin.I(source,28)==2 && Bin.I(source,88)==3 && Bin.I(source,152)==0 &&
            Plan.Gates.Length==5 && Plan.Gates.Count(g=>g.Arrival && g.Peer==5 && g.Position.Y==6000)==2,
            "Unexpected Area 09 entrance table");
        foreach(var gate in Plan.Gates.Where(g=>g.Arrival)){
            float old=Support(Plan.World.Ground,gate.Position);
            float target=Support(Physical["g00"],gate.Position);
            Bin.Check(gate.Peer==4?Math.Abs(old-target)<.001f:gate.Peer==5 && Math.Abs(target-VineBed)<.001f,
                "Unexpected vine floor landing");
        }
        V anchor=V.Read(source,8);
        Bin.Check(anchor.Equals(new V(-324,-217,-1256)),"Unknown Area 09 header position");
        var info=(byte[])source.Clone();
        Bin.Set(info,12,Support(Physical["g00"],anchor)+(anchor.Y-Support(Plan.World.Ground,anchor)));
        return info;
    }
    void BuildUnderstory(){
        Bin.Check(Plan.World.Ground.Faces.Length==1782 && Plan.World.Ground.Original.Length==1016,
            "Unexpected Area 09 mesh");
        var floor=Plan.World.Ground;
        underFaces=Enumerable.Range(0,floor.Faces.Length).Where(i=>BelowWeb(FieldLayout.Slot(floor,i)))
            .Select(i=>floor.Faces[i]).ToArray();
        underPoints=underFaces.SelectMany(t=>new[]{t.A,t.B,t.C}).Distinct().OrderBy(i=>i).ToArray();
        GradeClearing(floor);
        foreach(var l in Plan.Layers){
            var c=l.Mesh as Collision;
            if(c!=null){
                if(l==Plan.Walls || l==Plan.WallShell)LowerWalls(c,l==Plan.WallShell);
                else if(c!=floor)LowerSupport(c,l.Name);
                var bytes=c.EncodeField(false,true,true);
                var output=Collision.InspectField(bytes,c.Member);
                if(l.Name=="g00-shell")output=JoinNest(c,output);
                Physical.Add(l.Name,output);
            }
        }
        ShapeUnderstory(Plan.Models.OrderBy(l=>l==Plan.Surface?0:l.Name.Contains("_LODx_")?2:1)
            .Select(l=>(Model)l.Mesh).ToArray());
        RootPillar();
        if(Trail)SeatVine();
    }
    // The free-standing root is a separate model in world coordinates.
    // Its two vine passes follow both faces of the thin climb. Preserve
    // their shared positions, the UV seams and the top socket in the web.
    void SeatVine(){
        var arc=Plan.World.Visual;
        var e=arc.Find(Entry.MOD,"m01a09d-c00");
        var m=new Model(arc.Raw(e),e);
        Bin.Check(m.Groups.Length==3 && m.Original.Length==381 && m.Faces.Length==355 &&
            m.Groups[0].Count==315 && m.Groups[1].Count==33 && m.Groups[2].Count==33 &&
            Math.Abs(m.Original.Min(v=>v.Y)+232.917f)<.01f,"Unexpected root geometry");
        foreach(var group in m.Groups){
            for(int i=group.Start;i<group.Start+group.Count;i++){
                V p=m.Original[i];
                m.Points[i].Y-=184*(1-Blend((p.Y+160)/750));
            }
            var baseY=m.Points.Skip(group.Start).Take(group.Count).Min(v=>v.Y);
            Bin.Check(baseY<VineBed-40,"Unseated root");
        }
        StoreModel(m,FieldStreams.EncodeModel(m,true,true));
    }
    internal static V PillarOrigin(Arc arc,int part){
        var data=arc.Raw(arc.Find(0x4c0db839,"m01a09d-k00"));
        V p=V.Read(data,2752);
        Bin.Check(p.Equals(new V(637,443,-784)) && V.Read(data,3680).Equals(new V(-17,1163,2)) &&
            V.Read(data,4128).Equals(new V(15,1331,27)),"Unexpected Area 09 local transforms");
        return part==0?p:p+V.Read(data,part==1?3680:4128);
    }
    void RootPillar(){
        var arc=Plan.World.Visual;V p=PillarOrigin(arc,0);
        var e=arc.Entries.Single(a=>a.Type==Entry.MOD && a.Leaf=="k00m00");
        var m=new Model(arc.Raw(e),e);
        Bin.Check(m.Original.Length==212 && m.Faces.Length==194 && m.Groups.Length==2 &&
            Math.Abs(UnderBase(p)+151.94f)<1,"Unexpected pillar geometry");
        // Seat the entire lower cap in the bed while leaving the upper
        // section and all pivots in their original local coordinates.
        for(int i=0;i<m.Points.Length;i++){
            V v=m.Original[i];
            m.Points[i].Y-=325*Blend((298-v.Y)/778);
        }
        KeepFacing(m);
        var d=FieldStreams.EncodeModel(m,true,true);
        for(int i=0;i<m.Groups[0].Count;i++){
            float delta=m.Points[i].Y-m.Original[i].Y;
            if(delta!=0)Bin.Set(d,m.Offset[i]+20,m.UV[i].Y+delta*.0016f);
        }
        StoreModel(m,d);
    }
}
}
