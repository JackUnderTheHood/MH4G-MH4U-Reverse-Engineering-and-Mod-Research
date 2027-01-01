using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Web.Script.Serialization;
[assembly: System.Runtime.CompilerServices.InternalsVisibleTo("TerrainEditor.Tests")]

namespace Terrain {
static class Bin {
    public static void Check(bool ok, string why) { if(!ok) throw new InvalidDataException(why); }
    public static int H(byte[] d,int i) { return BitConverter.ToUInt16(d,i); }
    public static int I(byte[] d,int i) { return BitConverter.ToInt32(d,i); }
    public static uint U(byte[] d,int i) { return BitConverter.ToUInt32(d,i); }
    public static float F(byte[] d,int i) { float v=BitConverter.ToSingle(d,i); Check(!float.IsInfinity(v)&&!float.IsNaN(v),"Invalid coordinate"); return v; }
    public static void Set(byte[] d,int i,int v) { BitConverter.GetBytes(v).CopyTo(d,i); }
    public static void Set(byte[] d,int i,float v) { BitConverter.GetBytes(v).CopyTo(d,i); }
    public static string Name(byte[] d,int i,int size) {
        int n=Array.IndexOf<byte>(d,0,i,size);
        return Encoding.ASCII.GetString(d,i,(n<0 ? i+size : n)-i);
    }
    public static string Hash(byte[] d) { using(var h=SHA256.Create()) return BitConverter.ToString(h.ComputeHash(d)).Replace("-","").ToLowerInvariant(); }
    public static string Json(object o) { return new JavaScriptSerializer{MaxJsonLength=64000000}.Serialize(o); }
    public static byte[] Read(string file,long offset,long size) {
        using(var stream=new FileStream(file,FileMode.Open,FileAccess.Read,FileShare.Read)) {
            Check(size>=0 && size<=134217728 && offset>=0 && offset<=stream.Length-size,"Input exceeds file bounds");
            stream.Position=offset;
            byte[] d=new BinaryReader(stream).ReadBytes((int)size);
            Check(d.Length==size,"Short read"); return d;
        }
    }
    public static uint Crc(string s) {
        uint v=uint.MaxValue;
        foreach(byte b in Encoding.ASCII.GetBytes(s)) {
            v^=b;
            for(int n=0;n<8;n++) v=(v>>1)^((v&1)!=0?0xedb88320u:0u);
        }
        return v;
    }
}
sealed class Entry {
    public string Name; public uint Type; public int Dir,Start,Packed,Flags;
    public int Size { get { return Flags&0xffffff; } }
    public string Leaf { get { return Name.Substring(Name.LastIndexOf('\\')+1); } }
    public string Id { get { return Name+"."+Type.ToString("x8"); } }
    public const uint MOD=0x58a15856,MRL=0x2749c8a8,SBC=0x51fc779f,TEX=0x241f5deb,SIS=0x065375d5;
}
sealed class Arc {
    public readonly byte[] Data;
    public readonly List<Entry> Entries=new List<Entry>();
    public readonly string Sha;
    public Arc(byte[] d) {
        Data=d;
        Bin.Check(d.Length>=12 && Bin.I(d,0)==0x435241 && Bin.H(d,4)==19,"Expected an ARC v19 archive");
        int count=Bin.H(d,6),end=12+80*count;
        var ids=new HashSet<string>();
        Bin.Check(end<=d.Length,"Truncated ARC table");
        for(int j=12;j<12+count*80;j+=80) {
            var e=new Entry{Name=Bin.Name(d,j,64),Type=Bin.U(d,j+64),Dir=j,Packed=Bin.I(d,j+68),Flags=Bin.I(d,j+72),Start=Bin.I(d,j+76)};
            Bin.Check(e.Start>=end && e.Packed>=6 && e.Start<=d.Length-e.Packed && ids.Add(e.Id),"Bad ARC entry "+e.Id);
            end=e.Start+e.Packed; Entries.Add(e);
        }
        Sha=Bin.Hash(d);
    }
    public Entry Find(uint kind,string leaf) { return Entries.FirstOrDefault(e=>e.Type==kind && e.Leaf==leaf); }
    static uint Adler(byte[] bytes) {
        uint a=1,b=0;
        foreach(byte x in bytes) { a+=x; if(a>=65521)a-=65521; b+=a; if(b>=65521)b-=65521; }
        return b<<16 | a;
    }
    public byte[] Raw(Entry e) {
        int i=e.Start,end=i+e.Packed;
        Bin.Check((Data[i]&15)==8 && (Data[i+1]&32)==0 && (Data[i]*256+Data[i+1])%31==0,"Invalid zlib header");
        byte[] raw=new byte[e.Size];
        using(var z=new DeflateStream(new MemoryStream(Data,i+2,e.Packed-6,false),CompressionMode.Decompress)) {
            int p=0;
            while(p<raw.Length) { int n=z.Read(raw,p,raw.Length-p); Bin.Check(n>0,"Short inflate"); p+=n; }
            Bin.Check(z.ReadByte()==-1,"Incorrect expanded size");
        }
        uint a=Adler(raw);
        for(int k=0;k<4;k++) Bin.Check((byte)(a>>(k*8))==Data[end-1-k],"Bad zlib checksum in "+e.Name);
        return raw;
    }
    static byte[] Pack(byte[] bytes) {
        using(var stream=new MemoryStream()) {
            stream.WriteByte(0x78); stream.WriteByte(0x9c);
            using(var z=new DeflateStream(stream,CompressionLevel.Optimal,true)) z.Write(bytes,0,bytes.Length);
            uint a=Adler(bytes); for(int k=3;k>=0;k--) stream.WriteByte((byte)(a>>(8*k)));
            return stream.ToArray();
        }
    }
    // Rebuild the directory while retaining the original gaps, flags and compressed streams.
    public byte[] Write(Dictionary<Entry,byte[]> edits) {return Rebuild(edits,false);}
    internal byte[] WriteField(Dictionary<Entry,byte[]> edits,bool causeway) {return Rebuild(edits,causeway);}
    // Area 07 has two explicitly measured rear-row layouts for the
    // ledge profiles introduced in 0.7.6. The primary mesh is shared.
    // Reject size changes outside the exact original and replacement pair.
    static bool TrailSize(Entry entry,byte[] data){
        if(entry.Type==Entry.MOD && data.Length>=64){
            int v=Bin.I(data,12),i=Bin.I(data,16),t=Bin.I(data,20),ib=Bin.I(data,60);
            switch(entry.Leaf){
            case "m01a04d":return entry.Size==408890 && (
                data.Length==417046 && v==12135 && i==24070 && t==9632 && ib==368908 ||
                data.Length==420986 && v==12229 && i==24724 && t==9741 && ib==371540 ||
                data.Length==411922 && v==12030 && i==22978 && t==9450 && ib==365968 ||
                data.Length==427482 && v==12386 && i==25462 && t==9864 && ib==376560);
            case "m01a07d":return entry.Size==99774 && data.Length==134458 && v==3528 && i==13418 && t==4934 && ib==107624;
            case "m01a08d":return entry.Size==456266 && data.Length==457918 && v==13883 && i==27028 && t==10590 && ib==403864;
            }
        }
        if(entry.Type!=Entry.SBC)return false;
        int parts=Bin.H(data,16),count=Bin.H(data,18);
        int links=Bin.I(data,20),faces=Bin.I(data,24),points=Bin.I(data,28);
        Func<int,int,int,int,int,int,int,bool> match=(src,dst,p,c,l,f,vtx)=>
            entry.Size==src && data.Length==dst && parts==p && count==c && links==l && faces==f && points==vtx;
        switch(entry.Leaf){
        case "m01a04d-a-g00":return match(240248,279020,3,40,2443,2443,1684) || match(240248,290632,3,42,2576,2576,1784) || match(240248,288458,3,40,2553,2553,1773) || match(240248,272786,3,40,2377,2377,1627);
        case "m01a04d-a-g00-shell":return match(149722,180590,5,26,1112,1112,852) || match(149722,187752,5,27,1195,1195,913) || match(149722,190766,5,26,1230,1230,950) || match(149722,177782,5,26,1086,1086,823);
        case "m01a04d-a-cam":return match(31670,66474,3,1,471,471,387) || match(31670,72784,3,1,541,541,438) || match(31670,75940,3,1,576,576,475) || match(31670,66000,3,1,466,466,380);
        case "m01a04d-a-w00":return match(102712,108270,5,41,930,1139,953) || match(102712,113780,5,41,990,1199,1021) || match(102712,114678,5,41,990,1199,1073) || match(102712,88954,5,41,726,901,781);
        case "m01a04d-a-w00-shell":return match(92050,97606,5,16,771,806,655) || match(92050,103132,5,16,831,866,723) || match(92050,104014,5,16,831,866,775) || match(92050,86394,5,16,651,668,562);
        case "m01a07d-a-g00":return match(216088,181628,3,23,1320,1324,874);
        case "m01a07d-a-g00-shell":return match(52416,64638,1,2,474,474,313) || match(52416,67320,1,2,506,506,329);
        case "m01a07d-a-cam":return match(30228,64940,1,1,474,474,313) || match(30228,67620,1,1,506,506,329);
        case "m01a07d-a-w00":return match(97474,110056,2,26,955,1139,903);
        case "m01a07d-a-w00-shell":return match(120820,133374,1,6,973,980,774);
        case "m01a08d-a-g00":return match(141832,147912,1,27,983,983,547);
        case "m01a08d-a-g00-shell":return match(61328,64998,1,3,367,367,241);
        case "m01a08d-a-cam":return match(23902,27886,1,1,93,93,79);
        case "m01a08d-a-w00":return match(54336,57120,1,19,397,552,491);
        case "m01a08d-a-w00-shell":return match(58372,61194,1,7,413,431,348);
        }
        return false;
    }
    static bool Extension(Entry entry,byte[] data) {
        if(data.Length<32 || data.Length>=0x1000000)return false;
        if(TrailSize(entry,data))return true;
        // The two banks, rock return and meadow step reuse existing materials.
        if(entry.Type==Entry.MOD && entry.Leaf=="m01a04d" && entry.Size==408890 && data.Length==410306)
            return Bin.I(data,12)==11992 && Bin.I(data,16)==22702 && Bin.I(data,20)==9404 && Bin.I(data,60)==364904;
        if(entry.Type==Entry.MOD && entry.Leaf=="m01a07d-nolight" && entry.Size==199882 && data.Length==231718)
            return Bin.I(data,12)==6602 && Bin.I(data,16)==19192 && Bin.I(data,20)==7592 && Bin.I(data,60)==193336;
        if(entry.Type==Entry.MOD && entry.Leaf=="m01a08d" && entry.Size==456266 && data.Length==457058)
            return Bin.I(data,12)==13863 && Bin.I(data,16)==26878 && Bin.I(data,20)==10565 && Bin.I(data,60)==403304;
        // The 0.7 shelf grows the two vertical streams as well. Require
        // both the source signature and the exact new buffer topology.
        if(entry.Type==Entry.MOD && entry.Leaf=="m01a08d" && entry.Size==456266 && data.Length==456350)
            return Bin.I(data,12)==13845 && Bin.I(data,16)==26776 && Bin.I(data,20)==10548 && Bin.I(data,60)==402800;
        if(entry.Type==Entry.MOD && entry.Leaf=="m01a07d" && entry.Size==99774 && data.Length==133086)
            return Bin.I(data,12)==3497 && Bin.I(data,16)==13166 && Bin.I(data,20)==4892;
        if(entry.Type==Entry.SBC){
            int l=Bin.I(data,20),f=Bin.I(data,24),v=Bin.I(data,28);
            int parts=Bin.H(data,16),count=Bin.H(data,18);
            switch(entry.Leaf){
            case "m01a04d-a-g00":return entry.Size==240248 && data.Length==249290 && l==2133 && f==2133 && v==1246 && count==40 && parts==3;
            case "m01a04d-a-g00-shell":return entry.Size==149722 && data.Length==156260 && l==846 && f==846 && v==585 && count==26 && parts==5;
            case "m01a04d-a-cam":return entry.Size==31670 && data.Length==38790 && l==157 && f==157 && v==150 && count==1 && parts==3;
            case "m01a04d-a-w00":return entry.Size==102712 && data.Length==105024 && l==894 && f==1103 && v==917 && count==39 && parts==5;
            case "m01a04d-a-w00-shell":return entry.Size==92050 && data.Length==94362 && l==735 && f==770 && v==619 && count==14 && parts==5;
            }
            if(parts==1){
                int attrs=Bin.H(data,18);
                switch(entry.Leaf){
                case "m01a08d-a-g00":return entry.Size==141832 && data.Length==143364 && l==932 && f==932 && v==509 && attrs==23;
                case "m01a08d-a-g00-shell":return entry.Size==61328 && data.Length==62896 && l==343 && f==343 && v==224 && attrs==2;
                case "m01a08d-a-cam":return entry.Size==23902 && data.Length==25842 && l==69 && f==69 && v==62 && attrs==1;
                case "m01a08d-a-w00":return entry.Size==54336 && data.Length==55472 && l==379 && f==534 && v==473 && attrs==17;
                case "m01a08d-a-w00-shell":return entry.Size==58372 && data.Length==59516 && l==395 && f==413 && v==330 && attrs==5;
                }
                if(l==410 && f==410 && v==276 && attrs==1 &&
                    (entry.Leaf=="m01a07d-a-g00-shell" && entry.Size==52416 && data.Length==59132 ||
                     entry.Leaf=="m01a07d-a-cam" && entry.Size==30228 && data.Length==59472))return true;
            }
            if(entry.Leaf=="m01a09d-a-g00-shell" && entry.Size==78856 && data.Length==81308 &&
                l==772 && f==774 && v==536 && parts==3 && count==5)return true;
            if(entry.Leaf=="m01a06d-a-g00-shell" && entry.Size==49818 && data.Length==50922 &&
                l==311 && f==311 && v==204 && Bin.H(data,16)==1 && Bin.H(data,18)==13)return true;
            if((entry.Leaf=="m01a07d-a-g00" && entry.Size==216088 && (data.Length==173258 || data.Length==173280 || data.Length==173372) && l==1228 && f==1232 && v==803) ||
               (entry.Leaf=="m01a07d-a-w00" && entry.Size==97474 && (data.Length==108706 || data.Length==108698 || data.Length==108602) && l==939 && f==1123 && v==887) ||
               (entry.Leaf=="m01a07d-a-w00-shell" && entry.Size==120820 && (data.Length==131996 || data.Length==132036 || data.Length==131916) && l==957 && f==964 && v==758) ||
               ((entry.Leaf=="m01a07d-a-g00-shell" && entry.Size==52416 && (data.Length==56376 || data.Length==56428) ||
                 entry.Leaf=="m01a07d-a-cam" && entry.Size==30228 && (data.Length==56696 || data.Length==56746)) &&
                  l==378 && f==378 && v==260))return true;
        }
        if(entry.Type==Entry.MOD && entry.Leaf=="m01a07d" && entry.Size==99774 && data.Length==123590)
            return Bin.I(data,12)==3283 && Bin.I(data,16)==11414 && Bin.I(data,20)==4600;
        if(entry.Type==Entry.SBC) {
            bool level=(entry.Leaf=="m01a07d-a-g00" && entry.Size==216088 && data.Length==165836 &&
                Bin.I(data,20)==1144 && Bin.I(data,24)==1148 && Bin.I(data,28)==731) ||
                (entry.Leaf=="m01a07d-a-g00-shell" && entry.Size==52416 && data.Length==56240 &&
                Bin.I(data,20)==386 && Bin.I(data,24)==386 && Bin.I(data,28)==236) ||
                (entry.Leaf=="m01a07d-a-cam" && entry.Size==30228 && data.Length==44812 &&
                Bin.I(data,20)==246 && Bin.I(data,24)==246 && Bin.I(data,28)==164);
            if(level)return true;
        }
        if(data.Length<=entry.Size)return false;
        if(entry.Type==Entry.MOD && entry.Leaf=="m01a07d")
            return data.Length-entry.Size==7980 && Bin.I(data,12)==2966 && Bin.I(data,20)==4020;
        if(entry.Type!=Entry.SBC)return false;
        string leaf=entry.Leaf;
        int delta=data.Length-entry.Size;
        return (leaf=="m01a07d-a-g00" && delta==27628 && Bin.I(data,24)==2013 && Bin.I(data,28)==1280) ||
               (leaf=="m01a07d-a-g00-shell" && delta==27804 && Bin.I(data,24)==616 && Bin.I(data,28)==461) ||
               (leaf=="m01a07d-a-cam" && delta==27792 && Bin.I(data,24)==372 && Bin.I(data,28)==248);
    }
    internal byte[] WriteAreas(Dictionary<Entry,byte[]> edits){
        return Rebuild(edits,false,true);
    }
    bool AreaSize(Entry e,byte[] bytes){
        if(bytes.Length<=0 || bytes.Length>=0x1000000)return false;
        string name=e.Leaf;
        var jumps=new[]{"m02a01d","m02a06d","m15a01d","m04a09d"};
        if(e.Type==0x0a0e48d4)return Sha==Output.NativeEnemy && name.StartsWith("em") &&
            bytes.Length>e.Size && bytes.Length-e.Size<=8192 && (bytes.Length&3)==0 &&
            Bin.I(bytes,0)==0x646d65 && Bin.I(bytes,4)==1;
        if(e.Type==Entry.MOD && jumps.Contains(name)){
            var model=new Model(bytes,e);
            return bytes.Length>e.Size && bytes.Length-e.Size<8192 &&
                model.Points.Length>Bin.I(Raw(e),12) && model.Groups.Length==Bin.H(Raw(e),8);
        }
        if(e.Type!=Entry.SBC || !AreaCatalog.Layer(name))return false;
        if(name=="m02a09d-a-g00"){
            var source=Collision.InspectField(Raw(e),e);
            var expected=source.WithoutPondHelpers();
            var revised=Collision.InspectField(bytes,e);
            return revised.Parts==1 && revised.Original.Length==source.Original.Length &&
                revised.Faces.SequenceEqual(expected.Faces) && revised.Links==expected.Links &&
                bytes.Length==expected.Bytes.Length && Bin.H(bytes,18)==Bin.H(source.Bytes,18);
        }
        if((name.StartsWith("m05a03d-a-") || name.StartsWith("m05a05d-a-")) && AreaFit.ShellSamples(name)==0){
            var old=Raw(e);
            var g=Collision.InspectField(bytes,e);
            bool retired=name=="m05a03d-a-g00" || name.StartsWith("m05a03d-a-w00");
            return g.Parts==1 && g.Parts==Bin.H(old,16) && g.Points.Length==Bin.I(old,28) &&
                Bin.H(bytes,18)==Bin.H(old,18) && g.Faces.Length==Bin.I(old,24)-AreaFit.MountRemoved(name) &&
                (retired?g.Links<Bin.I(old,20):g.Links==Bin.I(old,20)) && Math.Abs(bytes.Length-e.Size)<131072;
        }
        if(name.StartsWith("m17a10d-a-") || name.StartsWith("m18a10d-a-")){
            var old=Raw(e);
            var grid=Collision.InspectField(bytes,e);
            return grid.Parts==Bin.H(old,16) && grid.Points.Length==Bin.I(old,28) &&
                grid.Faces.Length==Bin.I(old,24) && Math.Abs(bytes.Length-e.Size)<131072;
        }
        if(name.EndsWith("-cam"))return false;
        int samples=AreaFit.ShellSamples(name);
        if(samples>0 && name!="m02a01d-a-g00-shell"){
            var before=Raw(e);
            var revised=Collision.InspectField(bytes,e);
            return revised.Parts==Bin.H(before,16) && Bin.H(bytes,18)==Bin.H(before,18) &&
                revised.Links==Bin.I(before,20)+2*samples && revised.Faces.Length==Bin.I(before,24)+2*samples &&
                revised.Points.Length==Bin.I(before,28)+samples && Math.Abs(bytes.Length-e.Size)<8192;
        }
        if(name.Contains("-g00") && !jumps.Any(code=>name.StartsWith(code+"-a-")))return false;
        var c=Collision.InspectField(bytes,e);
        return c.Parts==Bin.H(Raw(e),16) && Math.Abs(bytes.Length-e.Size)<131072;
    }
    byte[] Rebuild(Dictionary<Entry,byte[]> edits,bool causeway,bool areas=false) {
        Bin.Check(edits.Keys.All(Entries.Contains),"Foreign ARC member");
        int p=12+80*Entries.Count;
        var header=new byte[p]; Array.Copy(Data,header,p);
        using(var s=new MemoryStream()) {
            s.Write(header,0,p);
            foreach(var e in Entries) {
                s.Write(Data,p,e.Start-p); Bin.Set(header,e.Dir+76,(int)s.Position);
                byte[] r;
                if(edits.TryGetValue(e,out r) && !Raw(e).SequenceEqual(r)) {
                    if(r.Length!=e.Size) {
                        Bin.Check(areas?AreaSize(e,r):causeway && Extension(e,r),"Unrecognised field topology on "+e.Leaf+" ("+e.Size+" to "+r.Length+" bytes)");
                        Bin.Set(header,e.Dir+72,(e.Flags & ~0xffffff) | r.Length);
                    }
                    byte[] z=Pack(r); Bin.Set(header,e.Dir+68,z.Length); s.Write(z,0,z.Length);
                } else s.Write(Data,e.Start,e.Packed);
                p=e.Start+e.Packed;
            }
            s.Write(Data,p,Data.Length-p);
            s.Position=0; s.Write(header,0,header.Length);
            byte[] result=s.ToArray(); var other=new Arc(result);
            int a=header.Length,b=a;
            for(int j=0;j<Entries.Count;j++) {
                var old=Entries[j];var now=other.Entries[j];
                int expected=edits.ContainsKey(old)?edits[old].Length:old.Size;
                Bin.Check(old.Id==now.Id && (old.Flags & ~0xffffff)==(now.Flags & ~0xffffff) &&
                    now.Size==expected && old.Start-a==now.Start-b,"ARC identity changed");
                while(a<old.Start)Bin.Check(Data[a++]==result[b++],"ARC gap changed");
                if(edits.ContainsKey(old)) Bin.Check(other.Raw(now).SequenceEqual(edits[old]),"Replaced stream mismatch");
                else {
                    Bin.Check(old.Packed==now.Packed,"Unexpected recompression");
                    for(int k=0;k<old.Packed;k++)Bin.Check(Data[a+k]==result[b+k],"Untouched stream changed");
                }
                a+=old.Packed;b+=now.Packed;
            }
            Bin.Check(Data.Length-a==result.Length-b,"ARC tail size");
            while(a<Data.Length)Bin.Check(Data[a++]==result[b++],"ARC tail changed");
            return result;
        }
    }
}
}
