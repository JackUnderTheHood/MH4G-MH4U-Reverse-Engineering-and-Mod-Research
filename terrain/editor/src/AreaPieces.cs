using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    internal const uint SceneTracks=0x4c0db839;
    internal readonly Dictionary<Entry,byte[]> SharedTracks=new Dictionary<Entry,byte[]>();
    internal readonly Dictionary<Entry,byte[]> RoomTracks=new Dictionary<Entry,byte[]>();
    internal readonly Dictionary<string,V> PieceBases=new Dictionary<string,V>();
    internal readonly Dictionary<string,V> PieceMoves=new Dictionary<string,V>();
    readonly Dictionary<int,V> switchMove=new Dictionary<int,V>();

    static void Track(byte[] data,int at,V by){
        Bin.Check(Bin.I(data,0)==0x4c4453 && Bin.H(data,4)==21 && at>=24 && (at&15)==0 &&
            at+12<=Bin.I(data,20),"Unknown SDL track");
        V p=V.Read(data,at);
        Bin.Check(p.Length<21000 && p.Length>1,"Unknown scene position");
        (p+by).Write(data,at);
    }
    void ReadDunePieces(){
        // Odd roles are intact. The larger pillars have an alternate shell
        // role on the very next number. Slots can arrive in either order.
        for(int i=1;i<=5;i++){
            string leaf=Name+"d-k0"+i;
            var shared=World.Shared.Find(SceneTracks,leaf);
            var room=World.Visual.Find(SceneTracks,Name+"d-e0"+i);
            var ctrl=World.Shared.Raw(shared);
            var effect=World.Visual.Raw(room);
            bool pillar=Stage==17?i==5:i>=3;
            bool third=Stage==17 && i==3;
            int[] locations=pillar?new[]{1616,2336,2544,2560,2640,2656,2672}:
                third?new[]{1616,2512,2528,2608}:new[]{Code==1705 && i==1?1984:1600,2480,2496,2576};
            int fx=pillar?2640:locations.Last();
            V pivot=V.Read(ctrl,pillar?2336:locations[0]);
            var sample=Floor.At(pivot);
            Bin.Check(sample.Outside<.01 && Math.Abs(pivot.Y-sample.Y)<240,"Dune piece is off the bed");
            var by=new V(0,sample.Delta,0);
            for(int k=0;k<(pillar?3:1);k++){
                int at=272+16*k;
                Bin.Check(V.Read(effect,at).Equals(V.Read(ctrl,fx+16*k)),"Detached rock effect");
                Track(effect,at,by);
            }
            foreach(int at in locations)Track(ctrl,at,by);
            SharedTracks.Add(shared,ctrl);
            RoomTracks.Add(room,effect);
            PieceBases.Add(leaf,pivot);PieceMoves.Add(leaf,by);
            switchMove.Add(i*2-1,by);
            if(pillar)switchMove.Add(i*2,by);
        }
    }
    void MoveDunePieces(){
        foreach(var c in World.Layers.Values)for(int part=0;part<c.Parts;part++){
            int at=72+part*72,role=Bin.I(c.Bytes,at+68);
            if(role==0)continue;
            V by;
            Bin.Check(switchMove.TryGetValue(role,out by),"Unknown Dunes switch role");
            int start=Bin.I(c.Bytes,at+60),end=start+Bin.I(c.Bytes,at+64);
            for(int i=start;i<end;i++)c.Points[i]=c.Original[i]+by;
        }
    }
    // This check is deliberately separate from a free edit of switch geometry.
    internal static bool RigidRock(Collision c,int part){
        string s=c.Member.Leaf;
        bool post=s=="m02a03d-a-g00-shell" || s=="m15a03d-a-g00-shell";
        if(!post && !s.StartsWith("m17a05d-") && !s.StartsWith("m18a05d-"))return false;
        int at=72+part*72,start=Bin.I(c.Bytes,at+60),end=start+Bin.I(c.Bytes,at+64);
        float shift=c.Points[start].Y-c.Original[start].Y;
        for(int i=start;i<end;i++)
            if(Math.Abs(c.Points[i].Y-c.Original[i].Y-shift)>.001f)return false;
        return post?shift< -140 && shift> -341 && end-start==4:Math.Abs(shift)<1100;
    }
}
}
