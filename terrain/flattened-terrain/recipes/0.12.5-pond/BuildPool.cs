using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
// Apply only to the private, verified regional Complete45 source supplied by
// the orchestration script. The desktop and previously saved plans stay put.
static class BuildPool {
    const string Leaf="m02a09d";
    static int[] Ids(Tri t){return new[]{t.A,t.B,t.C};}
    static byte[] Walls(Collision c){
        var drop=new HashSet<int>();
        int north=0,south=0;
        // These are the two halves of the remaining eastern bank. The west
        // front wall is already absent in the input. Protect the rear lips.
        for(int i=0;i<c.Faces.Length;i++){
            Tri t=c.Faces[i];
            if(c.Role(t)!=0 || !AreaFit.StepWall(c.Kind(i))) continue;
            V lo=t.Low(c.Original),hi=t.High(c.Original);
            if(lo.X>=-1050 && hi.X<=519 && hi.Z< -470){drop.Add(i);north++;}
            else if(lo.X>767 && hi.X<1302 && lo.Z>221){drop.Add(i);south++;}
        }
        Bin.Check(north==56 && south==40,"Unexpected pond walls "+north+"/"+south);
        var fit=c.WithoutWalls(drop);
        Console.WriteLine("{0}   faces {1} -> {2}, links {3} -> {4}",c.Member.Leaf,c.Faces.Length,fit.Faces.Length,c.Links,fit.Links);
        return fit.Bytes;
    }
    static byte[] Bed(Collision source,bool shell,float y,V[] markers){
        var c=shell?source:source.WithoutPondHelpers();
        var slots=Enumerable.Range(0,c.Faces.Length).Select(i=>FieldLayout.Slot(c,i)).ToArray();
        var wet=new HashSet<V>();
        for(int i=0;i<slots.Length;i++)if(slots[i]==(shell?2:8))
            foreach(int id in Ids(c.Faces[i]))wet.Add(c.Original[id]);
        int[] replace=shell?new[]{8,4,7}:new[]{11,13,14};
        int changed=0;
        var floor=new HashSet<int>();
        var water=new HashSet<int>();
        for(int i=0;i<slots.Length;i++){
            int slot=slots[i];var t=c.Faces[i];
            var ids=Ids(t);
            if(slot==(shell?3:1)){water.UnionWith(ids);continue;}
            if(shell?slot==5 || slot==6:slot==0 || slot==2 || slot==10)continue;
            if(c.Kind(i)==4 && ids.Any(j=>wet.Any(p=>p.DistanceXZ(c.Original[j])<99))){
                int flat=replace[slot-(shell?0:7)];
                int at=c.VertAt+16*c.Original.Length;
                for(int k=1;k<32;k++)Bin.Check(c.Bytes[at+32*slot+k]==c.Bytes[at+32*flat+k],"Surface flag mismatch");
                slots[i]=flat;changed++;
            }
            foreach(int j in ids)if(c.Original[j].Y<y)floor.Add(j);
        }
        Bin.Check(changed==187,"Shoreline surface count "+changed);
        c=c.WithSurfaceSlots(slots,shell?182:183);
        // Preserve the separation of the water marker and the bed. Three
        // vertices shared with the dry approach must belong to the bed.
        water.RemoveWhere(j=>!markers.Any(p=>c.Original[j].DistanceXZ(p)<=16));
        Bin.Check(water.Count==60 && water.Intersect(floor).Count()==3,"Water contacts");
        foreach(int j in water)c.Points[j].Y=y+18.6f;
        foreach(int j in floor)c.Points[j].Y=y;
        Console.WriteLine("{0}   floor {1}, water {2}, shared {3}, faces {4} -> {5}",c.Member.Leaf,floor.Count,water.Count,water.Intersect(floor).Count(),source.Faces.Length,c.Faces.Length);
        var fitted=Collision.InspectField(c.EncodeField(levelRoom:true,areaSet:true),c.Member);
        return fitted.SealPool().Bytes;
    }
    static float FloorY(Arc a){
        Entry e=a.Find(Entry.SBC,Leaf+"-a-g00");
        var c=Collision.InspectField(a.Raw(e),e);
        float y=c.Original[25].Y;
        Bin.Check(Math.Abs(y-52.90819)<.0001 && c.Parts==1,"Unexpected dry datum");
        return y;
    }
    static void Edit(Arc stage,Dictionary<Entry,byte[]> edits,float y){
        var main=stage.Find(Entry.SBC,Leaf+"-a-g00");
        var floor=Collision.InspectField(stage.Raw(main),main);
        V[] markers=Enumerable.Range(0,floor.Faces.Length).Where(i=>FieldLayout.Slot(floor,i)==1)
            .SelectMany(i=>Ids(floor.Faces[i])).Distinct().Select(j=>floor.Original[j]).ToArray();
        foreach(string key in new[]{"g00","g00-shell","w00","w00-shell"}){
            var e=stage.Find(Entry.SBC,Leaf+"-a-"+key);
            var c=Collision.InspectField(stage.Raw(e),e);
            var bytes=key.StartsWith("w")?Walls(c):Bed(c,key.EndsWith("-shell"),y,markers);
            Collision.InspectField(bytes,e);edits.Add(e,bytes);
        }
    }
    static float Fade(float x){x=Math.Min(1,Math.Max(0,x));return x*x*(3-2*x);}
    static float Shore(V p,float y,float d){
        // Maintain an optical lip. Around the waterline retain a shallow,
        // strictly ordered relief in the scene only. Let it fade into the
        // existing inland floor, without moving the higher ledge profiles.
        float distance=Fade((550-d)/250);
        float edge=Fade((300-d)/220);
        float low=Fade((p.Y+105)/69);
        float high=Fade((123-p.Y)/69);
        float rise=Math.Max(0,y-p.Y);
        float wet=p.Y<0 ? 1.5f+.42f*p.Y : 1.5f+.165f*Math.Min(y,p.Y);
        float correction=rise+Math.Min(wet,0)+Math.Max(wet,0)*edge;
        return p.Y+low*high*distance*correction;
    }
    static byte[] Visual(Arc stage,Arc room,float y){
        var g=stage.Find(Entry.SBC,Leaf+"-a-g00");
        var c=Collision.InspectField(stage.Raw(g),g);
        var surface=new AreaSurface(c,i=>FieldLayout.Slot(c,i)==8 || FieldLayout.Slot(c,i)==13);
        var source=new[]{Leaf,Leaf+"-ko",Leaf+"-kuro"}.Select(s=>{
            var e=room.Find(Entry.MOD,s);
            return new Model(room.Raw(e),e);
        }).ToArray();
        var pts=source.SelectMany(m=>m.Original).Distinct().ToArray();
        var indices=Enumerable.Range(0,pts.Length).ToDictionary(i=>pts[i]);
        var mesh=new Mesh{Original=pts};
        var faces=new List<Tri>();
        foreach(var m in source){
            var ids=m.Original.Select(p=>indices[p]).ToArray();
            foreach(var t in m.Faces)faces.Add(new Tri(ids[t.A],ids[t.B],ids[t.C],0));
        }
        mesh.Faces=faces.ToArray();
        mesh.Reset();
        var fixedY=new HashSet<V>();
        for(int i=0;i<pts.Length;i++){
            var p=pts[i];
            if(p.Y> -105 && p.Y<123){
                float d=surface.At(p).Outside;
                mesh.Points[i].Y=Shore(p,y,d);
            }
            if(p.Y==mesh.Points[i].Y)fixedY.Add(p);
        }
        LevelDesign.KeepFacing(mesh,fixedY,margin:.002);
        var edits=new Dictionary<Entry,byte[]>();
        foreach(var m in source){
            for(int i=0;i<m.Points.Length;i++)m.Points[i]=mesh.Points[indices[m.Original[i]]];
            Console.WriteLine("{0}   changed points {1} of {2}",m.Member.Leaf,m.Changes,m.Points.Length);
            if(m.Changes>0)edits.Add(m.Member,FieldStreams.EncodeModel(m,levelRoom:true,areaSet:true));
        }
        return room.WriteAreas(edits);
    }
    public static int Main(string[] args){
        try{
            Bin.Check(args.Length==2 && (args[0]=="inspect" || args[0]=="write"),"Expected inspect/write and region folder");
            var dir=args[1];
            var stage=new Arc(File.ReadAllBytes(Path.Combine(dir,"m02.arc")));
            var room=new Arc(File.ReadAllBytes(Path.Combine(dir,"m02a09.arc")));
            bool jp=stage.Sha=="12840f58493cbdb3fbd3a88922aadb6bacfea6ba21b9f0cb4ed8aef2dad0a6e8";
            Bin.Check((jp || stage.Sha=="91c093e83d48b2b922cb32f3e824ca8ce2e3b39fc1700bd2c1c9348d94bb8372") &&
                room.Sha==(jp?"3863a1ff81983e6da361c22e0d9c7d4dd5e249840d03ba8548e9aef8658c0202":"2be7bf9aa6ec8d0544b5898a3610870ec503534cb9271e0e3ecac8d21747bbfb"),"Wrong terrain pair");
            float y=FloorY(stage);
            if(args[0]=="inspect"){
                foreach(var e in room.Entries.Where(t=>t.Type==Entry.MOD)){
                    var m=new Model(room.Raw(e),e);m.Materials(room,true);
                    Console.WriteLine(e.Leaf);
                    foreach(var g in m.Groups.GroupBy(t=>t.TextureName))
                        Console.WriteLine("{0} {1}",g.Key,String.Join(",",g.Select(p=>Array.IndexOf(m.Groups,p))));
                }
            }
            var changes=new Dictionary<Entry,byte[]>();
            Edit(stage,changes,y);
            var altered=stage.WriteAreas(changes);
            var scene=Visual(stage,room,y);
            if(args[0]=="write"){
                using(var file=new FileStream(Path.Combine(dir,"next-m02a09.arc"),FileMode.CreateNew))file.Write(scene,0,scene.Length);
                using(var file=new FileStream(Path.Combine(dir,"next-m02.arc"),FileMode.CreateNew))file.Write(altered,0,altered.Length);
            }
            return 0;
        }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
}
