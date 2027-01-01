using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    internal Model Pillar;
    internal readonly List<V> Posts=new List<V>();
    internal static bool IsPost(string leaf){return leaf=="m02a03d-k01" || leaf=="m15a03d-k01";}
    // Four intact posts share one mesh and reach the upper floor. Preserve
    // the anchors, rotation tracks, switch IDs and high ceiling contacts.
    // The two original copies must agree. Encode one replacement for both.
    void FitPosts(){
        string prefix=Name+"d-k";
        Entry mesh=World.Shared.Find(Entry.MOD,prefix+"01");
        byte[] raw=World.Shared.Raw(mesh);
        Bin.Check(raw.SequenceEqual(World.Visual.Raw(World.Visual.Find(Entry.MOD,mesh.Leaf))),"Post copies differ");
        var m=new Model(raw,mesh);
        var shell=World.Shell;
        float delta=Datum+10;
        for(int i=1;i<=4;i++){
            string key=prefix+"0"+i;
            var shared=World.Shared.Find(SceneTracks,key);
            var local=World.Visual.Find(SceneTracks,key);
            var effect=World.Visual.Find(SceneTracks,Name+"d-e0"+i);
            byte[] d=World.Shared.Raw(shared),e=World.Visual.Raw(effect);
            Bin.Check(World.Visual.Raw(local).SequenceEqual(d),"Post controls differ");
            int top=Stage==15?1696:1664,contact=Stage==15?2464:2432,fx=Stage==15?2800:2752;
            V pivot=V.Read(d,top);
            var r=Floor.At(pivot);
            Bin.Check(pivot.Y==750 && pivot.DistanceXZ(V.Read(d,contact))<.01 &&
                V.Read(e,272).Equals(V.Read(d,fx)) && Math.Abs(r.Y+10)<.025 &&
                Math.Abs(r.Delta-delta)<.025,"Unexpected post support");
            Posts.Add(pivot);
            V by=new V(0,delta,0);
            Track(d,contact,by);Track(d,fx,by);Track(e,272,by);
            if(Stage==15){
                // In Sunken Hollow the two corresponding values are at
                // the original pivot height, not on the lower bed.
                Track(d,2704,by);Track(d,2720,by);
            }
            SharedTracks.Add(shared,d);RoomTracks.Add(local,d);RoomTracks.Add(effect,e);
            int part=Enumerable.Range(0,shell.Parts).Single(j=>Bin.I(shell.Bytes,72+72*j+68)==2*i);
            int at=72+72*part,start=Bin.I(shell.Bytes,at+60);
            Bin.Check(Bin.I(shell.Bytes,at+64)==4,"Unexpected post shell");
            for(int j=start;j<start+4;j++){
                Bin.Check(pivot.DistanceXZ(shell.Original[j])<320 && Math.Abs(shell.Original[j].Y)<45,"Unmatched shell corner");
                shell.Points[j]=shell.Original[j]+by;
            }
        }
        for(int i=0;i<m.Points.Length;i++){
            float weight=Math.Max(0,Math.Min(1,(580-m.Original[i].Y)/1310));
            m.Points[i].Y+=delta*weight;
        }
        var bytes=FieldStreams.EncodeModel(m,levelRoom:true,areaSet:true);
        Pillar=new Model(bytes,mesh);
    }
}
}
