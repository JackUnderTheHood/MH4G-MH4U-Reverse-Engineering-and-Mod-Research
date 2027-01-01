using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class Collision {
    // The coarser Area 06 shell spans two changes of grade near each
    // entrance. Preserve all existing vertices and split both sides of a
    // selected edge together. No new boundaries, slots or surface types.
    sealed class PoolTriangles {
        public readonly List<Tri> Faces;
        public readonly List<int> Parents;
        public readonly List<V> Points;
        readonly Collision shell,ground;
        public PoolTriangles(Collision source,Collision bed){
            shell=source;ground=bed;
            Faces=source.Faces.ToList();
            Parents=Enumerable.Range(0,Faces.Count).ToList();
            Points=source.Points.ToList();
        }
        public void Split(int a,int b,float fraction){
            int k=Points.Count;
            var p=shell.Original[a]*(1-fraction)+shell.Original[b]*fraction;
            var q=Points[a]*(1-fraction)+Points[b]*fraction;
            V weights;
            int face=ground.Support(p,180,out weights);
            Bin.Check(face>=0,"No corresponding pool bed");
            float old=ground.Faces[face].Y(ground.Original,weights);
            float height=ground.Faces[face].Y(ground.Points,weights);
            // Retain a little of the original separation. The coarse
            // surface can otherwise be higher than the query origin.
            q.Y=height+Math.Max(-12,Math.Min(14,p.Y-old));
            Points.Add(q);
            int sides=0,limit=Faces.Count;
            for(int i=0;i<limit;i++){
                Tri t=Faces[i];
                for(int j=0;j<3;j++){
                    int x=t[j],y=t[(j+1)%3],z=t[(j+2)%3];
                    if(!(x==a && y==b || x==b && y==a))continue;
                    int src=Parents[i];
                    Bin.Check(SharedEdge(src,x,y)>=2,"Split restricted pool edge");
                    Faces[i]=new Tri(x,k,z,0);
                    Faces.Add(new Tri(k,y,z,0));Parents.Add(src);
                    sides|=x==a?1:2;
                    break;
                }
            }
            Bin.Check(sides==3 && Faces.Count==limit+2,"Non-manifold pool seam");
        }
        public int SharedEdge(int src,int a,int b){
            var f=shell.Faces[src];
            for(int j=0;j<3;j++)if(f[j]==a && f[(j+1)%3]==b)
                return shell.Bytes[shell.FaceAt+src*32+24+j];
            return -1;
        }
    }

    internal byte[] PoolShell(Collision ground){
        Bin.Check(Member.Leaf=="m01a06d-a-g00-shell" && ground.Member.Leaf=="m01a06d-a-g00" &&
            Parts==1 && Links==299 && Faces.Length==299 && Original.Length==198 &&
            Bytes.Length==49818 && Bin.H(Bytes,18)==13 && Bin.I(Bytes,140)==0,"Unexpected pool shell");
        var edited=EncodeField(false,true,true);
        var fit=new PoolTriangles(this,ground);
        fit.Split(31,35,.53f);fit.Split(17,35,.58f);fit.Split(30,35,.61f);
        fit.Split(21,86,.42f);fit.Split(21,91,.405f);fit.Split(86,91,.50f);
        V[] p=fit.Points.ToArray();
        var faces=fit.Faces;
        int count=faces.Count,fa=144+10*count,va=fa+32*count,gr=va+16*p.Length+13*32;
        int width=Bin.H(edited,Grid),depth=Bin.H(edited,Grid+2);
        int oldTail=edited.Length-176,gridStart=gr+46,tableEnd=gridStart+width*depth*8;
        Bin.Check(count==311 && p.Length==204 && width==43 && depth==47 &&
            Bin.Name(edited,oldTail,4)=="BVHC" && Bin.I(edited,oldTail+48)==1,"Unknown pool tree");
        var cells=Enumerable.Range(0,width*depth).Select(i=>new List<int>()).ToArray();
        var boxes=new byte[28*count];
        var pad=new V(1,1,1);
        V low=V.Read(edited,72),high=V.Read(edited,88);
        for(int i=0;i<count;i++){
            int off=i*28;V a,b;
            if(i<Links && faces[i].Equals(Faces[i])){
                Buffer.BlockCopy(edited,FaceBoxes[i],boxes,off,28);
                a=V.Read(boxes,off);b=V.Read(boxes,off+16);
            }else{
                a=faces[i].Low(p)-pad;b=faces[i].High(p)+pad;
                a.Write(boxes,off);b.Write(boxes,off+16);Bin.Set(boxes,off+12,i);
            }
            for(int z=PartCell(a.Z,low.Z,high.Z,depth);z<=PartCell(b.Z,low.Z,high.Z,depth);z++)
                for(int x=PartCell(a.X,low.X,high.X,width);x<=PartCell(b.X,low.X,high.X,width);x++)
                    cells[z*width+x].Add(i);
        }
        int total=cells.Sum(c=>c.Count);
        var d=new byte[tableEnd+4+total*2+boxes.Length+176];
        Bin.Check(total==4467 && d.Length==50922,"Unrecognized pool lookup");
        Buffer.BlockCopy(edited,0,d,0,144);
        foreach(int k in new[]{20,24,120,128})Bin.Set(d,k,count);
        Bin.Set(d,28,p.Length);Bin.Set(d,136,p.Length);
        Buffer.BlockCopy(edited,VertAt,d,va,16*Original.Length);
        for(int i=Original.Length;i<p.Length;i++)p[i].Write(d,va+16*i);
        Buffer.BlockCopy(edited,Grid-40-13*32,d,gr-13*32,13*32+46);
        var sides=new Dictionary<int,List<int>>();
        for(int i=0;i<count;i++){
            var t=faces[i];int src=fit.Parents[i],at=fa+32*i;
            int sourceLink=144+10*src;
            Bin.Check(Bin.H(edited,sourceLink)==src && Bin.H(edited,sourceLink+2)==65535,"Unexpected pool link");
            Buffer.BlockCopy(edited,sourceLink,d,144+10*i,10);FieldStreams.U16(d,144+10*i,i);
            Buffer.BlockCopy(edited,FaceAt+32*src,d,at,32);
            if(!Faces[src].Equals(t)){
                V normal=t.Cross(p).Unit;
                Bin.Check(normal.Y>.80f && normal.Dot(Normals[src])>0,"Reversed pool surface");
                normal.Write(d,at);
            }
            for(int j=0;j<3;j++){
                int a=t[j],b=t[(j+1)%3],key=Math.Min(a,b)*p.Length+Math.Max(a,b);
                FieldStreams.U16(d,at+12+2*j,a);
                int marker=fit.SharedEdge(src,a,b);
                d[at+24+j]=(byte)(marker<0?2:marker);
                if(!sides.ContainsKey(key))sides.Add(key,new List<int>());
                sides[key].Add(i*3+j);
            }
        }
        foreach(var pair in sides.Values)foreach(int id in pair){
            int i=id/3,j=id%3,pos=fa+32*i+24+j;
            if(d[pos]<2 || pair.Count!=2)continue;
            var t=faces[i];int other=pair[0]==id?pair[1]:pair[0];
            int opposite=faces[other/3][(other%3+2)%3];
            d[pos]=(byte)(t.Cross(p).Unit.Dot(p[opposite]-p[t[j]])>5?4:2);
        }
        int cursor=0;
        Bin.Set(d,tableEnd,total);
        for(int x=0;x<width;x++)for(int z=0;z<depth;z++){
            int cell=z*width+x,at=gridStart+8*cell;
            Bin.Set(d,at,cells[cell].Count);Bin.Set(d,at+4,cursor);
            foreach(int id in cells[cell])FieldStreams.U16(d,tableEnd+4+2*cursor++,id);
        }
        Buffer.BlockCopy(boxes,0,d,tableEnd+4+total*2,boxes.Length);
        Buffer.BlockCopy(edited,oldTail,d,d.Length-176,176);
        var check=InspectField(d,Member);
        Bin.Check(check.Original.SequenceEqual(p) && check.Faces.SequenceEqual(faces),"Pool read-back mismatch");
        return d;
    }
}
}
