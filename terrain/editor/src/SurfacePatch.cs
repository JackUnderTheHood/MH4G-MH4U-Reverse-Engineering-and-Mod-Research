using System;
using System.Collections.Generic;

namespace Terrain {
// New visible faces share the area's native material and texture. Keep
// the two sides of a crease separate when their normals or UVs differ.
sealed class SurfacePatch {
    public readonly List<V> Points=new List<V>();
    public readonly List<Tri> Faces=new List<Tri>();
    readonly List<V> uv=new List<V>();
    readonly List<V> rgb=new List<V>();
    public int Vertex(V p,V texture,V tint){
        int id=Points.Count;
        Points.Add(p);uv.Add(texture);rgb.Add(tint);
        return id;
    }
    public void Face(int a,int b,int c){
        Faces.Add(new Tri(a,b,c,0));
    }
    public void Quad(int a,int b,int c,int d){
        if((Points[a]-Points[c]).Length<=(Points[b]-Points[d]).Length){
            Face(a,b,c);Face(a,c,d);
        }else{
            Face(a,b,d);Face(b,c,d);
        }
    }
    static byte Clamp(float c){return (byte)Math.Max(0,Math.Min(127,(int)(c+.5f)));}
    public byte[] Append(Model m,int id,bool local=false){
        var g=m.Groups[id];int stride=g.Stride;
        bool cliff=id==68 && m.Member.Leaf=="m01a04d" && g.Name=="XfB_W_0__m00_10" && stride==32;
        if(local){
            string n=m.Member.Leaf;
            bool ice=n=="m04a09d" && id==55 && g.Name=="XfB_W_0__m00_196";
            bool hollow=((n=="m02a01d" || n=="m15a01d") && id==2 && g.Name=="XfB_N_W_0__m00_9") ||
                (n=="m02a06d" && id==37 && g.Name=="XfB_N_W_0__m00_4");
            Bin.Check((ice || hollow) && stride==32,"Unexpected low ledge material");
            cliff=true;
        }
        if(cliff){
            // The native rock09 wall has a second constant colour.
            for(int k=0;k<g.Count;k++)
                Bin.Check(Bin.I(m.Bytes,g.Stream+k*stride+28)==0x7f494949,"Unexpected cliff colour");
        }
        Bin.Check((stride==28 || cliff) && (local || g.Name.StartsWith("XfB_W_")) && Points.Count>0,"Surface material");
        var p=Points.ToArray();var normal=new V[p.Length];
        foreach(var t in Faces){
            var n=t.Cross(p);
            Bin.Check(n.Length>.1f,"Degenerate added surface");
            for(int j=0;j<3;j++)normal[t[j]]+=n;
        }
        var bytes=new byte[stride*p.Length];
        for(int j=0;j<p.Length;j++){
            int o=j*stride;
            Bin.Check(normal[j].Length>.1f,"Invalid surface normal");
            p[j].Write(bytes,o);
            FieldStreams.Normal(bytes,o+12,normal[j].Unit);bytes[o+15]=127;
            Bin.Set(bytes,o+16,uv[j].X);Bin.Set(bytes,o+20,uv[j].Y);
            bytes[o+24]=Clamp(rgb[j].X);bytes[o+25]=Clamp(rgb[j].Y);bytes[o+26]=Clamp(rgb[j].Z);
            bytes[o+27]=255;
            if(cliff)Bin.Set(bytes,o+28,0x7f494949);
        }
        return EarthworkModel.Insert(m,id,p,Faces.ToArray(),bytes);
    }
}
}
