using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;
using System.Collections.Generic;

namespace Terrain {
// Each enclosing ARC has a region-specific pin. This additional
// signature covers the common data needed to address an edit by ground index.
static class CommonGeometry {
    public const string Expected="a2b1b56b7497c27be43822d4377f8d22c64fcfe9917467d15ab4296ae15da3de";
    static void Span(BinaryWriter b,byte[] d,int start,int end) {
        Bin.Check(start>=0 && end>=start && end<=d.Length,"Invalid geometry span");
        b.Write(end-start);
        b.Write(d,start,end-start);
    }
    public static string Measure(Scene w) {
        Bin.Check(w.Writable && w.Rules!=null,"No shared geometry profile for this area");
        using(var stream=new MemoryStream())
        using(var b=new BinaryWriter(stream)) {
            b.Write(Encoding.ASCII.GetBytes("MH4T/"+w.Area.Id+"/geometry/1\0"));
            byte[] sis=w.Shared.Raw(w.Shared.Find(Entry.SIS,w.Area.Prefix+"-info"));
            Span(b,sis,0,sis.Length);
            byte[] mod=w.Surface.Bytes;
            Span(b,mod,0,128);
            Span(b,mod,Bin.I(mod,48),Bin.I(mod,52));
            for(int i=0;i<w.Surface.Groups.Length;i++) {
                int part=Bin.I(mod,52)+i*48,box=w.Surface.Groups[i].Box;
                Span(b,mod,part,part+40);
                Span(b,mod,box+16,box+144);
            }
            Span(b,mod,Bin.I(mod,56),mod.Length);
            foreach(string name in new[]{"g00","g00-shell","w00","w00-shell","cam"}) {
                var layer=w.Layers[name];
                byte[] d=layer.Bytes;
                int end=layer.VertAt+layer.Original.Length*16;
                if(!w.Rules.Reference) {
                    Span(b,d,0,72);
                    for(int j=0;j<layer.Parts;j++) {
                        int rec=72+72*j;
                        Span(b,d,rec,rec+36);
                        Span(b,d,rec+44,rec+72);
                    }
                    Span(b,d,72+layer.Parts*72,end);
                    continue;
                }
                Bin.Check(layer.Parts==1,"Unexpected collision domain for "+name);
                Span(b,d,0,108);
                Span(b,d,116,end);
                // Preserve each region's remaining bytes verbatim in the writer.
                for(int i=0;i<Bin.H(d,18);i++,end+=32)Span(b,d,end,end+20);
                Span(b,d,end,d.Length);
            }
            return Bin.Hash(stream.ToArray());
        }
    }
}

sealed class Edit {
    public int Vertex=-1;
    public float Y=float.NaN;
}

sealed class Project {
    public int Schema;
    public string Title,Version,Code,Id,SharedSha,VisualSha,GeometrySha,EditSha;
    public Edit[] Edits;
    public int[] Masks,Lighting;

    // Binary32 and explicit counts make this independent of JSON formatting,
    // regional settings, archive compression and the active output profile.
    string EditHash() {
        using(var stream=new MemoryStream())
        using(var b=new BinaryWriter(stream)) {
            b.Write(Encoding.ASCII.GetBytes("MH4T/"+Id+"/edits/1\0"+GeometrySha));
            b.Write(Edits.Length);
            foreach(var e in Edits){b.Write(e.Vertex);b.Write(e.Y);}
            b.Write(Masks.Length);
            foreach(int i in Masks)b.Write(i);
            if(Schema==3){
                b.Write(Encoding.ASCII.GetBytes("MH4T/light/1\0"));
                foreach(int i in Lighting)b.Write(i);
            }
            return Bin.Hash(stream.ToArray());
        }
    }
    public static Project From(Scene w) {
        Bin.Check(w.Writable,"This area has no project writer");
        var g=w.Ground;
        var range=Enumerable.Range(0,g.Points.Length);
        var origin=w.Origin;
        var p=new Project {
            Schema=w.LegacyLighting && w.Light.Same(LightOptions.Off)?2:3,Title=origin.Title,Version=origin.Version,
            Code=w.Source.Game==origin && w.Source.Verified?origin.Code:w.OriginCode??"",
            Id=w.Area.Id,SharedSha=origin.Main,VisualSha=w.Rules.VisualHash(origin),GeometrySha=CommonGeometry.Measure(w),
            Edits=range.Where(i=>g.Points[i].Y!=g.Original[i].Y).Select(i=>new Edit{Vertex=i,Y=g.Points[i].Y}).ToArray(),
            Masks=range.Where(i=>w.Mask[i]).ToArray()
        };
        if(p.Schema==3)p.Lighting=w.Light.Pack();
        p.EditSha=p.EditHash();
        p.Validate();
        return p;
    }
    public Profile Validate() {
        var rules=AreaRules.Get(Id);
        Bin.Check((Schema==3 || Schema==2 || (Schema==1 && Id=="m01a01")) && Edits!=null && Masks!=null && rules!=null,"Unsupported terrain project");
        var origin=Profile.All.SingleOrDefault(g=>g.Title==Title);
        Bin.Check(origin!=null && origin.Version==Version && (string.IsNullOrEmpty(Code) || origin.Code==Code),
            "Project region or revision is unknown");
        Bin.Check(SharedSha==origin.Main && VisualSha==rules.VisualHash(origin),"Project source hash mismatch");
        var ids=new HashSet<int>();
        foreach(var e in Edits)
            Bin.Check(e!=null && e.Vertex>=0 && ids.Add(e.Vertex) && Math.Abs(e.Y)<100000,"Invalid vertex edit");
        ids.Clear();
        foreach(int i in Masks)Bin.Check(i>=0 && ids.Add(i),"Invalid mask");
        if(Schema==3)LightOptions.Read(Lighting);
        else Bin.Check(Lighting==null,"Lighting requires a schema 3 project");
        if(Schema>=2) {
            Bin.Check(GeometrySha==rules.Geometry,"Project geometry does not match the shared area layout");
            Bin.Check(EditSha==EditHash(),"Project edit checksum mismatch");
        } else Bin.Check(GeometrySha==null && EditSha==null,"Inconsistent project format");
        return origin;
    }
    public static Project Read(string file) {
        Bin.Check(new FileInfo(file).Length<1048576,"Project too large");
        var p=new JavaScriptSerializer().Deserialize<Project>(File.ReadAllText(file));
        Bin.Check(p!=null,"Empty project");
        p.Validate();
        return p;
    }
    public Scene Open(Source s) {
        var origin=Validate();
        var area=s.Areas.SingleOrDefault(a=>a.Id==Id);
        Bin.Check(area!=null,s.Game.Region+" is missing "+Id);
        var w=new Scene(s,area);
        Bin.Check(w.Writable && w.Shared.Sha==s.Game.Main && w.Visual.Sha==w.Rules.VisualHash(s.Game),
            s.Game.Region+" does not have the expected original "+Id+" archives");
        // A v1 file has no geometry key. Its exact title and archive pins above
        // identify one of the three measured origins, including on another PC.
        Bin.Check(CommonGeometry.Measure(w)==w.Rules.Geometry,"Incompatible terrain or collision layout");
        w.LegacyLighting=Schema<3;
        w.Light=Schema==3?LightOptions.Read(Lighting):LightOptions.Off;
        w.Origin=origin;
        w.OriginCode=Code;
        foreach(var e in Edits) {
            Bin.Check(e.Vertex<w.Mask.Length,"Ground vertex out of range");
            w.Ground.Points[e.Vertex].Y=e.Y;
        }
        foreach(int i in Masks) {
            Bin.Check(i<w.Mask.Length,"Mask vertex out of range");
            w.Mask[i]=true;
        }
        w.Synchronize();
        w.MarkSaved();
        return w;
    }
    public static Scene Switch(Scene previous,Source target) {
        var next=From(previous).Open(target);
        Bin.Check(next.Ground.Points.SequenceEqual(previous.Ground.Points) &&
            next.Shell.Points.SequenceEqual(previous.Shell.Points) &&
            next.Surface.Points.SequenceEqual(previous.Surface.Points) &&
            next.Surface.Lighting.Digest()==previous.Surface.Lighting.Digest(),"Regional projection or lighting differs");
        next.Undo=new Stack<Snapshot>(previous.Undo.Reverse().Select(s=>s.Clone()));
        next.Redo=new Stack<Snapshot>(previous.Redo.Reverse().Select(s=>s.Clone()));
        next.CopySavedState(previous);
        return next;
    }
    public static void Save(Scene w,string file) {
        Output.Guard(w.Source,file);
        Bin.Check(Path.GetExtension(file).ToLowerInvariant()==".terrain","Choose a .terrain file");
        string tmp=file+"."+Guid.NewGuid().ToString("N")+".tmp";
        var p=From(w);
        File.WriteAllText(tmp,Bin.Json(p));
        Bin.Check(Read(tmp).EditSha==p.EditSha,"Project read-back mismatch");
        if(File.Exists(file))File.Replace(tmp,file,null);else File.Move(tmp,file);
        w.MarkSaved();
    }
}
}
