using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;
using System.Text;
using System.Globalization;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Terrain {
static class Interchange {
    static string Safe(string name) {
        var b=new StringBuilder();
        foreach(char c in name)b.Append(char.IsLetterOrDigit(c)||c=='-'||c=='_'?c:'_');
        return b.ToString();
    }
    static void Raw(Arc arc,string folder) {
        Directory.CreateDirectory(folder);
        var records=new List<object>();int i=0;
        foreach(var e in arc.Entries) {
            var raw=arc.Raw(e);string name=(i++).ToString("0000")+"_"+Safe(e.Leaf);
            string magic=raw.Length>=3?Safe(Encoding.ASCII.GetString(raw,0,3)):"bin";
            string file=name+"."+magic;
            File.WriteAllBytes(Path.Combine(folder,file),raw);
            records.Add(new {path=e.Name,type=e.Type.ToString("X8"),file=file,rawSha256=Bin.Hash(raw),flags=e.Flags,
                offset=e.Start,compressedSize=e.Packed,expandedSize=e.Size});
        }
        File.WriteAllText(Path.Combine(folder,"members.json"),Bin.Json(new {archiveSha256=arc.Sha,records=records}));
    }
    public static string Batch(Source s,string parent) {
        string folder=Output.NewFolder(s,parent,s.Game.Region+"-stages");
        var resources=s.Areas.SelectMany(a=>new[]{a.Shared,a.Visual}).Where(r=>r!=null).Distinct().ToList();
        foreach(var r in resources)Raw(new Arc(r.Read()),Path.Combine(folder,r.Key));
        File.WriteAllText(Path.Combine(folder,"catalog.json"),Bin.Json(s.Areas.Select(a=>new {area=a.Id,
            shared=a.Shared==null?null:a.Shared.Key,visual=a.Visual==null?null:a.Visual.Key}).ToArray()));
        return folder;
    }
    static string N(float x){return x.ToString("R",CultureInfo.InvariantCulture);}
    internal static byte[] Png(Texture t) {
        var png=new PngBitmapEncoder();var image=BitmapSource.Create(t.Width,t.Height,96,96,PixelFormats.Bgr32,null,t.Pixels,t.Width*4);
        png.Frames.Add(BitmapFrame.Create(image));
        using(var buf=new MemoryStream()){png.Save(buf);return buf.ToArray();}
    }
    static void Obj(Mesh mesh,string folder,string name) {
        var m=mesh as Model;
        using(var o=new StreamWriter(Path.Combine(folder,name+".obj"),false,Encoding.ASCII)) {
            o.WriteLine("# Game units, Y up. OBJ indices are 1-based.");
            if(m!=null)o.WriteLine("mtllib "+name+".mtl");
            foreach(var a in mesh.Points)o.WriteLine("v "+N(a.X)+" "+N(a.Y)+" "+N(a.Z));
            if(m!=null)foreach(var uv in m.UV)o.WriteLine("vt "+N(uv.X)+" "+N(1-uv.Y));
            int last=-1;
            foreach(var t in mesh.Faces) {
                if(last!=t.Part) {
                    o.WriteLine("g part_"+t.Part);
                    if(m!=null)o.WriteLine("usemtl mat_"+m.Groups[t.Part].Material);
                    last=t.Part;
                }
                if(m!=null)o.WriteLine("f {0}/{0} {1}/{1} {2}/{2}",t.A+1,t.B+1,t.C+1);
                else o.WriteLine("f {0} {1} {2}",t.A+1,t.B+1,t.C+1);
            }
        }
        if(m==null)return;
        using(var o=new StreamWriter(Path.Combine(folder,name+".mtl"))) {
            foreach(var p in m.Groups.GroupBy(x=>x.Material).Select(g=>g.First())) {
                o.WriteLine("newmtl mat_"+p.Material+"\nKd 1 1 1");
                if(p.Texture!=null) {
                    string png="base_"+p.Material+".png";
                    File.WriteAllBytes(Path.Combine(folder,png),Png(p.Texture));o.WriteLine("map_Kd "+png);
                }
            }
        }
    }
    public static string Export(Scene w,string parent) {
        string root=Output.NewFolder(w.Source,parent,w.Source.Game.Region+"-"+w.Area.Id+"-assets");
        if(w.Shared!=null)Raw(w.Shared,Path.Combine(root,"original",w.Area.Shared.Key));
        if(w.Visual!=null && w.Shared!=w.Visual)Raw(w.Visual,Path.Combine(root,"original",w.Area.Visual.Key));
        foreach(var layer in w.Layers)Obj(layer.Value,root,Safe(layer.Key));
        var m=w.Surface;
        if(m!=null) {
            Obj(m,root,"surface");
            new Glb().Write(m,Path.Combine(root,"surface.glb"));
        }
        var info=new {title=w.Source.Game.Title,area=w.Area.Id,units="game units, Y up. Static local coordinates. No runtime instance transform assumed.",
            indexing="Zero-based arrays. OBJ vertex = array index + 1. GLB retains global vertex indices. Original streams in original/.",
            lighting=m==null || m.Lighting==null?null:m.Lighting.Report(),
            colorEncoding=m!=null && m.Lighting!=null && m.Lighting.Changed>0?"GLB COLOR_0 on supported ground parts stores MOD RGB divided by 127. No native lighting or alpha simulation.":null,
            model=m==null?null:m.Member.Id,vertexOffsets=m==null?null:m.Offset,
            parts=m==null?null:m.Groups.Select(p=>new{p.Name,p.Material,p.TextureName,p.Base,p.Start,p.Count,p.Stride,p.Stream,p.IndexStart,p.IndexCount}).ToArray(),
            layers=w.Layers.Select(pair=>new {key=pair.Key,member=pair.Value.Member.Id,vertexOffset=pair.Value.VertAt,faceOffset=pair.Value.FaceAt,
                count=pair.Value.Points.Length,faces=pair.Value.Faces.Length}).ToArray(),
            groundBinding=w.VisualLinks==null?null:w.VisualLinks.Select(link=>new {face=link.Face,weights=new[]{link.Weight.X,link.Weight.Y,link.Weight.Z}}).ToArray()};
        File.WriteAllText(Path.Combine(root,"mapping.json"),Bin.Json(info));
        if(w.Writable)File.WriteAllText(Path.Combine(root,"edit.terrain"),Bin.Json(Project.From(w)));
        return root;
    }
}
sealed class Glb {
    readonly MemoryStream bin=new MemoryStream();
    readonly List<object> views=new List<object>(),accessors=new List<object>(),primitives=new List<object>();
    int View(byte[] bytes) {
        while(bin.Length%4!=0)bin.WriteByte(0);
        views.Add(new {buffer=0,byteOffset=bin.Length,byteLength=bytes.Length});
        bin.Write(bytes,0,bytes.Length);return views.Count-1;
    }
    public void Write(Model m,string file) {
        var xyz=new MemoryStream();var uv=new MemoryStream();
        var positions=new BinaryWriter(xyz);var coords=new BinaryWriter(uv);
        V lo=m.Points[0],hi=lo;
        foreach(var p in m.Points){positions.Write(p.X);positions.Write(p.Y);positions.Write(p.Z);lo=V.Min(lo,p);hi=V.Max(hi,p);}
        foreach(var t in m.UV){coords.Write(t.X);coords.Write(t.Y);}
        accessors.Add(new {bufferView=View(xyz.ToArray()),componentType=5126,count=m.Points.Length,type="VEC3",min=new[]{lo.X,lo.Y,lo.Z},max=new[]{hi.X,hi.Y,hi.Z}});
        accessors.Add(new {bufferView=View(uv.ToArray()),componentType=5126,count=m.Points.Length,type="VEC2"});
        bool colored=m.Lighting!=null && m.Lighting.Changed>0;
        if(colored){
            // Preserve the global vertex IDs used by the index accessors.
            // Unsupported primitives never reference the colour accessor.
            var bytes=m.Lighting.Colors;
            using(var rgb=new MemoryStream())
            using(var values=new BinaryWriter(rgb)){
                for(int slot=0;slot<m.Groups.Length;slot++){
                    var part=m.Groups[slot];bool include=m.Lighting.Shows(slot);
                    for(int i=part.Start;i<part.Start+part.Count;i++)for(int c=0;c<3;c++)
                        values.Write(include?Math.Min(1f,bytes[m.Offset[i]+24+c]/127f):1f);
                }
                accessors.Add(new {bufferView=View(rgb.ToArray()),componentType=5126,count=m.Points.Length,type="VEC3"});
            }
        }
        var materials=new List<object>();var images=new List<object>();var textures=new List<object>();
        var ids=new Dictionary<int,int>();
        foreach(var group in m.Faces.GroupBy(t=>t.Part)) {
            var p=m.Groups[group.Key];
            if(!ids.ContainsKey(p.Material)) {
                ids[p.Material]=materials.Count;
                var props=new Dictionary<string,object>{{"metallicFactor",0},{"roughnessFactor",1}};
                if(p.Texture!=null) {
                    props["baseColorTexture"]=new {index=textures.Count};
                    textures.Add(new {source=images.Count});
                    images.Add(new {bufferView=View(Interchange.Png(p.Texture)),mimeType="image/png"});
                }
                materials.Add(new {name=p.Name,pbrMetallicRoughness=props,doubleSided=true});
            }
            using(var index=new MemoryStream()) {
                var stream=new BinaryWriter(index);int count=0;
                foreach(var t in group){stream.Write(t.A);stream.Write(t.B);stream.Write(t.C);count+=3;}
                int bufferView=View(index.ToArray());
                var attributes=new Dictionary<string,int>{{"POSITION",0},{"TEXCOORD_0",1}};
                if(colored && m.Lighting.Shows(group.Key))attributes.Add("COLOR_0",2);
                primitives.Add(new {attributes=attributes,indices=accessors.Count,material=ids[p.Material],extras=new {part=group.Key}});
                accessors.Add(new {bufferView=bufferView,componentType=5125,count=count,type="SCALAR"});
            }
        }
        var header=new Dictionary<string,object> {
            {"asset",new {version="2.0",generator="Terrain Editor"}},{"scene",0},{"scenes",new[]{new{nodes=new[]{0}}}},
            {"nodes",new[]{new{mesh=0}}},{"meshes",new[]{new{name=m.Member.Leaf,primitives=primitives}}},
            {"buffers",new[]{new{byteLength=bin.Length}}},{"bufferViews",views},{"accessors",accessors},{"materials",materials}
        };
        if(images.Count!=0){header["images"]=images;header["textures"]=textures;}
        var json=Encoding.UTF8.GetBytes(Bin.Json(header));
        int length=(json.Length+3)&~3;
        using(var w=new BinaryWriter(File.Create(file))) {
            w.Write(0x46546c67);w.Write(2);w.Write(28+length+(int)bin.Length);w.Write(length);w.Write(0x4e4f534a);
            w.Write(json);for(int i=json.Length;i<length;i++)w.Write((byte)32);
            w.Write((int)bin.Length);w.Write(0x004e4942);w.Write(bin.ToArray());
        }
    }
}
}
