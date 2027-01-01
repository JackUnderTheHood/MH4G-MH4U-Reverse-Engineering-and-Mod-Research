using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Collections.Generic;
using System.Text;

namespace Terrain {
static class SyntheticChecks {
    static int count;
    static void Confirm(bool success, string message) {
        if (!success) throw new Exception(message);
        count++;
    }
    static byte[] FictionalArc(byte[] raw) {
        byte[] packed;
        using(var stream=new MemoryStream()) {
            stream.WriteByte(0x78);
            stream.WriteByte(0x9c);
            using(var compressed=new DeflateStream(stream,CompressionLevel.Optimal,true)) compressed.Write(raw,0,raw.Length);
            uint a=1,b=0;
            foreach(byte x in raw) { a=(a+x)%65521;b=(b+a)%65521; }
            uint checksum=(b<<16)|a;
            for(int n=3;n>=0;n--)stream.WriteByte((byte)(checksum>>(n*8)));
            packed=stream.ToArray();
        }
        byte[] file=new byte[92+packed.Length];
        Bin.Set(file,0,0x435241);
        file[4]=19;file[6]=1;
        Encoding.ASCII.GetBytes("synthetic").CopyTo(file,12);
        Bin.Set(file,76,0x12345678);
        Bin.Set(file,80,packed.Length);
        Bin.Set(file,84,raw.Length);
        Bin.Set(file,88,92);
        packed.CopyTo(file,92);
        return file;
    }
    [STAThread] public static int Main(string[] args) {
        if(args.Length!=1)throw new ArgumentException("Pass the authored plan directory.");
        byte[] start={11,22,33,44};
        var arc=new Arc(FictionalArc(start));
        var entry=arc.Entries.Single();
        Confirm(entry.Name=="synthetic" && arc.Raw(entry).SequenceEqual(start),"ARC reader");
        byte[] edit={4,3,2,1};
        var sequel=new Arc(arc.Write(new Dictionary<Entry,byte[]>{{entry,edit}}));
        Confirm(sequel.Raw(sequel.Entries.Single()).SequenceEqual(edit),"ARC readback");
        Confirm(arc.Raw(entry).SequenceEqual(start),"input preserved");
        bool refused=false;
        try {new Arc(arc.Data.Take(50).ToArray());}catch(InvalidDataException){refused=true;}
        Confirm(refused,"bad directory rejected");
        var vertices=new[]{new V(0,0,0),new V(0,0,10),new V(10,0,0)};
        var face=new Tri(0,1,2,0);
        V weights;
        Confirm(face.Project(vertices,new V(2,0,2),out weights),"ground barycentric support");
        vertices[0].Y=10;
        Confirm(Math.Abs(face.Y(vertices,weights)-6)<0.001,"height interpolation");
        foreach(string file in Directory.GetFiles(args[0],"*",SearchOption.AllDirectories)) {
            switch(Path.GetExtension(file)) {
            case ".terrain": Project.Read(file).Validate();count++;break;
            case ".mhfield": FieldProject.Read(file).Validate();count++;break;
            case ".mhice": SeawayPlan.Read(file).Validate();count++;break;
            case ".mhset": AreaPlan.Read(file);count++;break;
            }
        }
        Console.WriteLine("PASS   {0} synthetic checks and authored plan reads",count);
        return 0;
    }
}
}
