using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
// Offsets are relative to the decompressed update image. The registrar copies
// the entire 24-byte record. Retain only the single approved float per room.
sealed class FlightTable {
    internal sealed class Word {
        internal readonly int Offset,Height;
        internal Word(int offset,int height){Offset=offset;Height=height;}
    }
    readonly Dictionary<int,Word> words=new Dictionary<int,Word>();
    internal readonly int Length;
    internal readonly string Fingerprint;
    internal FlightTable(Profile profile,byte[] image,string digest){
        Bin.Check(Profile.All.Contains(profile) && digest==profile.Code && BitConverter.IsLittleEndian,
            "Flight tables require an identified original update");
        Fingerprint=digest;Length=image.Length;
        bool jp=profile.Region=="JPN";
        Add(image,1,jp?0xcce940:0xced78c,11,"6e3cc802781c90b7828bb6fd4a79db0372fbc30292bce29f10427f4bc13d9af7");
        Add(image,2,jp?0xccea48:0xced894,11,"aa40e848e531ae17bc7d45bcf1d8a2fdc38e2c88ead1a271f8dcc6f35d72384a");
        Add(image,4,jp?0xccec58:0xcedaa4,10,"a17100f6f2325ea92f5bc329b03f02514556ce47e43780fb838b4ac8f1b751f5");
        Add(image,5,jp?0xcced48:0xcedb94,9,"d07d18a1c346b124ac89826ccc0363c8efc8a4995cadf03ce5cf774c1a3eed00");
        Add(image,15,jp?0xccf0f0:0xcedf3c,11,"df11f2c2f8201d1a2edf8b69dcaf901f2b7b280e4fe6f69daceb1f2c8825bd24");
        Add(image,17,jp?0xccf228:0xcee074,12,"27a574d96d8e69e81647663af8f15ff87d8c7f2775634d7163c664992f3d1a92");
        Add(image,18,jp?0xccf348:0xcee194,12,"28d5b56ea7e613f159dcaddc83ad0dff498131d614ba17496d701a05a9ec47a5");
    }
    void Add(byte[] image,int stage,int first,int count,string digest){
        Bin.Check(first+count*24<=image.Length && first+count*24<=0x1000000,"Invalid frame range");
        var data=new byte[24*count];
        Buffer.BlockCopy(image,first,data,0,data.Length);
        Bin.Check(Bin.Hash(data)==digest,"Unrecognized stage frame table");
        foreach(int n in stage==1?new[]{4,6,7,8,9}:AreaCatalog.Rooms(stage)){
            int p=first+24*n+12;
            float y=Bin.F(image,p);
            Bin.Check(n>0 && n<count && y>=10000 && y<=28000 && y==(int)y,"Invalid transfer plane");
            words.Add(stage*100+n,new Word(p,(int)y));
        }
    }
    internal Word At(int code){
        Word word;
        Bin.Check(words.TryGetValue(code,out word),"Unsupported transfer room");
        return word;
    }
}
}
