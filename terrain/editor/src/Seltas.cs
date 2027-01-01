using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
static partial class Output {
    internal const string SeltasNote=
        "Optional normal Seltas wall targets in Area 07. This also replaces data/em_data.arc.\r\n"+
        "Two EMD coordinates move onto the new wall. To omit em_data.arc, turn off both monster options.\r\n"+
        "Check retreat, approach, wall contact and waking in a suitable quest. These behaviours are unverified.\r\n";
    internal const string NativeEnemy="1db9c6ec8ac38a1783059e2d429d0ccf09d93104af821066335f7290ec50d66e";
    public static readonly V RestShift=new V(0,5050,LevelDesign.WallShift);
    public static readonly V[] RestStarts={new V(737,3559,94),new V(-127,3484,204)};
    // Both branches point to the original moving rock. The new wall uses
    // the same two XZ segments with a fixed translation. Leave every
    // other map, species, target index and selector byte as supplied.
    static Payload SeltasArchive(Source source){
        var input=source.EnemyData;
        Bin.Check(input!=null && input.Key=="data/em_data.arc" && input.Size==463555,
             "Original data/em_data.arc required. Turn off Seltas targets for a terrain-only build.");
        var arc=new Arc(input.Read());
        Bin.Check(arc.Sha==NativeEnemy,
             "Unknown em_data.arc. Use an original source or turn off Seltas targets.");
        var member=arc.Entries.Single(m=>m.Type==0x0a0e48d4 && m.Name==@"enemy\em025\data\em025");
        var raw=arc.Raw(member);
        Bin.Check(raw.Length==16108 && Bin.Hash(raw)=="858185f204c4be39d88cf5acc89fcedb31e0c1946cc1e56b3189f84265b91a6a" &&
            Bin.I(raw,0)==0x646d65 && Bin.I(raw,4)==1 && Bin.I(raw,0x48)==0x57c &&
            raw[0x57c]==1 && Bin.I(raw,0x580)==0xae8 && raw[0xb18]==7 && raw[0xb19]==13 &&
            Bin.I(raw,0xb1c)==0x12fc,"Unknown normal Seltas target table");
        byte[] changed=(byte[])raw.Clone();
        for(int i=0;i<2;i++){
            int off=0x12fc+12*(8+i);
            var v=V.Read(raw,off);
            Bin.Check(v.Equals(RestStarts[i]),"Unexpected source wall target");
            (v+RestShift).Write(changed,off);
        }
        var edits=new Dictionary<Entry,byte[]>{{member,changed}};
        return new Payload{Input=input,Original=arc,Changed=edits,Bytes=arc.Write(edits)};
    }
}
}
