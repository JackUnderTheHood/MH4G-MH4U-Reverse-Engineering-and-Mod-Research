using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
sealed partial class Collision {
    // Replace only the leading static part of the three pinned Area 07
    // meshes. The separate lower catch surface and the eastern overhead
    // pair retain their own slots. The two switchable parts, their local
    // indices, grids, attributes and BVHC leaves are copied verbatim.
    internal byte[] LevelSeven(LevelFloor sheet,bool trail=false) {
        string name=Member.Leaf;
        bool ground=name=="m01a07d-a-g00";
        bool shell=name=="m01a07d-a-g00-shell";
        bool camera=name=="m01a07d-a-cam";
        bool wall=sheet.Sides && name=="m01a07d-a-w00";
        bool skirt=sheet.Sides && name=="m01a07d-a-w00-shell";
        Bin.Check((ground && Parts==3 && Links==1729 && Faces.Length==1733 && Original.Length==1115) ||
            (shell && Parts==1 && Links==336 && Faces.Length==336 && Original.Length==296) ||
            (camera && Parts==1 && Links==91 && Faces.Length==92 && Original.Length==83) ||
            (wall && Parts==2 && Links==819 && Faces.Length==1003 && Original.Length==755) ||
            (skirt && Parts==1 && Links==837 && Faces.Length==844 && Original.Length==626),
            "Unexpected level mesh on "+name);
        byte[] d=Bytes;
        int first=72+72*Parts;
        int oldL=Bin.I(d,120),oldF=Bin.I(d,128),oldV=Bin.I(d,136);
        Bin.Check(Bin.I(d,116)==0 && Bin.I(d,124)==0 && Bin.I(d,132)==0 &&
            Bin.I(d,140)==0 && Bin.I(d,4)==2010091000,"Unknown level SBC layout");
        int prefixL=ground?172:0,prefixF=ground?176:0,prefixV=ground?161:0;
        if(sheet.Sides){
            Bin.Check(wall || skirt,"Not a wall layer");
            prefixL=oldL;prefixF=oldF;prefixV=oldV;
        }
        int nf=sheet.Faces.Length,nv=sheet.Points.Length;
        int newL=prefixL+nf+(ground?2:0),newF=prefixF+nf+(ground?2:0),newV=prefixV+nv+(ground?4:0);
        var head=d.Take(first).ToArray();
        var extra=new byte[0];
        if(sheet.Sides){
            int attributes=Bin.H(d,18);
            Bin.Check(attributes==(wall?23:3),"Unknown wall attributes");
            extra=new byte[64];
            // Local opaque tails stay local. Reuse the observed action
            // bytes of the native low steps shared by 04, 06 and 08.
            for(int k=0;k<2;k++){
                int template=wall?(k==0?0:12):(k==0?2:1);
                Buffer.BlockCopy(d,VertAt+16*Original.Length+32*template,extra,k*32,32);
                byte[] kind=k==0?new byte[]{4,0,0,2,0,0,0,0,0,4,0,0}:
                    new byte[]{247,4,0,2,0,0,0,0,1,0,1,0};
                Buffer.BlockCopy(kind,0,extra,k*32,kind.Length);
            }
            if(trail)extra=SoilLedge.Actions(this,wall?0:2,wall?12:1,true);
            FieldStreams.U16(head,18,attributes+extra.Length/32);
        }
        Bin.Set(head,20,Links+newL-oldL);
        Bin.Set(head,24,Faces.Length+newF-oldF);
        Bin.Set(head,28,Original.Length+newV-oldV);
        for(int j=0;j<Parts;j++){
            int off=72+72*j+(j==0?48:44);
            Bin.Set(head,off,Bin.I(d,off)+newL-oldL);
            Bin.Set(head,off+8,Bin.I(d,off+8)+newF-oldF);
            Bin.Set(head,off+16,Bin.I(d,off+16)+newV-oldV);
        }
        var links=new byte[10*newL];var triangles=new byte[32*newF];var coords=new byte[16*newV];
        Buffer.BlockCopy(d,first,links,0,10*prefixL);
        Buffer.BlockCopy(d,FaceAt,triangles,0,32*prefixF);
        Buffer.BlockCopy(d,VertAt,coords,0,16*prefixV);
        for(int i=0;i<prefixF && !sheet.Sides;i++)Bin.Check(FieldLayout.Slot(this,i)==0 &&
            Faces[i].A<prefixV && Faces[i].B<prefixV && Faces[i].C<prefixV,"Ground catch surface changed");
        var sides=new HashSet<int>();
        for(int i=0;i<nv;i++)sheet.Points[i].Write(coords,16*(i+prefixV));
        for(int i=0;i<nf;i++) {
            var t=sheet.Faces[i];int link=(i+prefixL)*10,face=(i+prefixF)*32;
            int slot=(ground || sheet.Sides)?sheet.Slots[i]:0;
            FieldStreams.U16(links,link,i+prefixF);
            for(int k=1;k<=3;k++)FieldStreams.U16(links,link+2*k,65535);
            FieldStreams.U16(links,link+8,slot);
            if(sheet.Authored)t.Cross(sheet.Points).Unit.Write(triangles,face);else Bin.Set(triangles,face+4,1f);
            FieldStreams.U16(triangles,face+18,slot);
            for(int k=0;k<3;k++){
                FieldStreams.U16(triangles,face+12+2*k,prefixV+t[k]);
                sides.Add(t[k]*nv+t[(k+1)%3]);
            }
        }
        for(int i=0;i<nf;i++){
            var t=sheet.Faces[i];
            for(int k=0;k<3;k++)if(sides.Contains(t[(k+1)%3]*nv+t[k]))
                triangles[32*(prefixF+i)+24+k]=sheet.Authored?sheet.Edge(i,k):(byte)2;
        }
        int oldGrid=Grid-40;
        var descriptor=d.Skip(oldGrid).Take(46).ToArray();
        int end=d.Length-176;
        var tail=d.Skip(end).ToArray();
        Bin.Check(Bin.Name(tail,0,4)=="BVHC" && Bin.I(tail,48)==1 && Bin.Name(descriptor,0,4)=="grco",
            "Unverified level grid tail");
        if(ground){
            // Keep the separate high sheet above the 08 gate at its old
            // relative clearance, away from the new walking surface.
            int at=prefixV+nv;
            Buffer.BlockCopy(d,VertAt+16*(oldV-4),coords,at*16,64);
            for(int i=0;i<4;i++){
                var p=Original[oldV-4+i];
                Bin.Check(Math.Abs(p.Y-6528.7183f)<.01,"Unexpected high sheet");
                Bin.Set(coords,(at+i)*16+4,p.Y+LevelFloor.EastLift);
            }
            int face=prefixF+nf,link=prefixL+nf;
            Buffer.BlockCopy(d,FaceAt+32*(oldF-2),triangles,face*32,64);
            Buffer.BlockCopy(d,first+10*(oldL-2),links,link*10,20);
            for(int i=0;i<2;i++){
                Bin.Check(FieldLayout.Slot(this,oldF-2+i)==17 && Bin.H(links,10*(link+i))==oldF-2+i,
                    "Unexpected high links");
                FieldStreams.U16(links,10*(link+i),face+i);
                for(int j=0;j<3;j++)FieldStreams.U16(triangles,(face+i)*32+12+2*j,at+Faces[oldF-2+i][j]-(oldV-4));
            }
            float high=Bin.F(coords,16*at+4);
            if(sheet.Authored)high=Math.Max(high,sheet.Points.Max(p=>p.Y));
            // Root, grco and the two packed lanes referring to part zero.
            Bin.Check(Bin.F(head,60)==Bin.F(head,92) && Bin.F(tail,144)==Bin.F(head,60) &&
                Bin.F(tail,156)==Bin.F(head,60) && Bin.F(tail,148)==Bin.F(head,164) &&
                Bin.F(tail,152)==Bin.F(head,236),"Unverified BVHC lanes");
            Bin.Set(head,60,high);Bin.Set(head,92,high);Bin.Set(descriptor,28,high);
            Bin.Set(tail,36,high);Bin.Set(tail,144,high);Bin.Set(tail,156,high);
        }
        if(sheet.Authored && (shell || camera)){
            float high=sheet.Points.Max(v=>v.Y);
            Bin.Check(Parts==1 && high>Bin.F(head,60) && Bin.F(head,60)==Bin.F(head,92),"Unexpected crest envelope");
            Bin.Set(head,60,high);Bin.Set(head,92,high);Bin.Set(descriptor,28,high);
            Bin.Set(tail,36,high);
            for(int lane=144;lane<=156;lane+=4){
                Bin.Check(Bin.F(tail,lane)==Bin.F(d,60),"Unknown upper lane");
                Bin.Set(tail,lane,high);
            }
        }
        int width=Bin.H(d,oldGrid+40),height=Bin.H(d,oldGrid+42);
        int table=oldGrid+46,pool=table+8*width*height+4,oldBoxes=pool+Bin.I(d,pool-4)*2;
        int oldGridEnd=oldBoxes+28*oldL;
        var cells=Enumerable.Range(0,width*height).Select(x=>new List<int>()).ToArray();
        var boxes=new byte[28*newL];
        V min=V.Read(head,72),max=V.Read(head,88);
        for(int i=0;i<newL;i++){
            int box=i*28;
            if(i<prefixL)Buffer.BlockCopy(d,oldBoxes+box,boxes,box,28);
            else {
                int o=Bin.H(links,10*i)*32+12;
                V p=V.Read(coords,16*Bin.H(triangles,o)),q=V.Read(coords,16*Bin.H(triangles,o+2)),r=V.Read(coords,16*Bin.H(triangles,o+4));
                V lo=V.Min(p,V.Min(q,r)),hi=V.Max(p,V.Max(q,r)),pad=new V(1,1,1);
                Bin.Check(V.Min(lo,min).Equals(min) && V.Max(hi,max).Equals(max),"Level floor outside "+name);
                (lo-pad).Write(boxes,box);(hi+pad).Write(boxes,box+16);Bin.Set(boxes,box+12,i);
            }
            V a=V.Read(boxes,box),b=V.Read(boxes,box+16);
            for(int x=PartCell(a.X,min.X,max.X,width);x<=PartCell(b.X,min.X,max.X,width);x++)
                for(int z=PartCell(a.Z,min.Z,max.Z,height);z<=PartCell(b.Z,min.Z,max.Z,height);z++)
                    cells[x+z*width].Add(i);
        }
        var records=new byte[8*cells.Length+4];var ids=new List<int>();
        for(int x=0;x<width;x++)for(int z=0;z<height;z++){
            int i=x+z*width;
            Bin.Set(records,i*8,cells[i].Count);Bin.Set(records,i*8+4,ids.Count);ids.AddRange(cells[i]);
        }
        Bin.Set(records,8*cells.Length,ids.Count);
        using(var ms=new MemoryStream()){
            ms.Write(head,0,head.Length);ms.Write(links,0,links.Length);
            ms.Write(d,first+10*oldL,10*(Links-oldL));ms.Write(triangles,0,triangles.Length);
            ms.Write(d,FaceAt+32*oldF,32*(Faces.Length-oldF));ms.Write(coords,0,coords.Length);
            int attr=VertAt+16*oldV;
            ms.Write(d,attr,oldGrid-attr);ms.Write(extra,0,extra.Length);ms.Write(descriptor,0,descriptor.Length);ms.Write(records,0,records.Length);
            foreach(int id in ids){ms.WriteByte((byte)id);ms.WriteByte((byte)(id>>8));}
            ms.Write(boxes,0,boxes.Length);ms.Write(d,oldGridEnd,end-oldGridEnd);
            ms.Write(tail,0,tail.Length);
            var output=ms.ToArray();
            Bin.Check(output.Length%(sheet.Authored?2:4)==0,"Misaligned level SBC");
            var read=InspectField(output,Member);
            Bin.Check(read.Original.Skip(prefixV).Take(nv).SequenceEqual(sheet.Points) &&
                read.Original.Skip(newV).SequenceEqual(Original.Skip(oldV)),"Rebuilt floor coordinate mismatch");
            return output;
        }
    }
}
}
