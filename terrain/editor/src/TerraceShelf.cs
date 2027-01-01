using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LevelFloor {
    internal readonly bool Authored,Sides;
    readonly Dictionary<int,int> opposite;
    internal LevelFloor(List<V> points,List<Tri> faces,List<int> slots,bool side){
        Authored=true;Sides=side;
        Points=points.ToArray();Faces=faces.ToArray();Slots=slots.ToArray();
        Bin.Check(Points.Length<4096 && Faces.Length==Slots.Length,"Invalid terrace size");
        opposite=new Dictionary<int,int>();
        foreach(var t in Faces){
            V cross=t.Cross(Points);
            Bin.Check(side?cross.Length>1 && Math.Abs(cross.Y)<.25:cross.Y>1,"Invalid terrace triangle   "+Points[t.A]+"   /   "+Points[t.B]+"   /   "+Points[t.C]);
            Area+=cross.Y*.5;
            for(int j=0;j<3;j++){
                int a=t[j],b=t[(j+1)%3];
                opposite.Add(a*Points.Length+b,t[(j+2)%3]);
                if(opposite.ContainsKey(b*Points.Length+a))InteriorEdges++;
            }
        }
    }
    internal byte Edge(int face,int side){
        Tri t=Faces[face];
        int a=t[side],b=t[(side+1)%3];
        int peer=opposite[b*Points.Length+a];
        return (byte)(t.Cross(Points).Unit.Dot(Points[peer]-Points[a])>5?4:2);
    }
    internal static int[][] Stations { get{return rows;} }
}

// The upper and lower surfaces share a footprint edge. They have separate
// vertex indices at each drop. Only the visible strip and W00 join the
// elevations vertically. G00 has no hidden plane beneath the upper shelf.
sealed partial class LevelDesign {
    public const float Rise=1260,Crest=LevelFloor.Y+Rise,WallShift=-5020;
    public const float WestStep=162,EastStep=174;
    const int North=8,West=14,EastEdge=24;
    V[] PaintPoints;
    Tri[] PaintFaces;
    readonly List<Drop> sides=new List<Drop>();
    sealed class Drop {
        public V A,B,C,D;
        public bool Climb;
    }
    sealed class Soup {
        readonly Dictionary<V,int> used=new Dictionary<V,int>();
        public readonly List<V> Verts=new List<V>();
        public readonly List<Tri> Tris=new List<Tri>();
        public readonly List<int> Slots=new List<int>();
        public int Find(V v){
            int index;
            if(!used.TryGetValue(v,out index)){index=Verts.Count;used.Add(v,index);Verts.Add(v);}
            return index;
        }
        public void Face(V a,V b,V c,int slot){
            if(a.Equals(b) || b.Equals(c) || c.Equals(a))return;
            Tris.Add(new Tri(Find(a),Find(b),Find(c),Causeway.Host));Slots.Add(slot);
        }
        public void Quad(V a,V b,V c,V d,int slot){
            if((a-c).Length<=(b-d).Length){Face(a,b,c,slot);Face(c,d,a,slot);}
            else {Face(a,b,d,slot);Face(b,c,d,slot);}
        }
        public LevelFloor Finish(bool wall){return new LevelFloor(Verts,Tris,Slots,wall);}
    }
    V[] FaceLine(){
        // Preserve the two short runs of rock flanking the normal Seltas
        // targets. Recover the contour from this title's local wall.
        var w=new FieldScenery(Plan).Wall;
        var samples=new SortedDictionary<float,float>();
        for(int i=0;i<w.Faces.Length;i++){
            if(FieldLayout.Slot(w,i)!=1)continue;
            for(int k=0;k<3;k++){
                V p=w.Original[w.Faces[i][k]];
                if(p.X> -700 && p.X<1010)samples[p.X]=p.Z;
            }
        }
        Bin.Check(samples.Count==10,"Unexpected central rock contour");
        var result=new List<V>{new V(-3230,0,-4870),new V(-2720,0,-4890),new V(-2250,0,-5010),
            new V(-1730,0,-4890),new V(-1240,0,-4760),new V(-893,0,-4640)};
        foreach(var p in samples)result.Add(new V(p.Key,0,p.Value+WallShift));
        result.AddRange(new[]{new V(1240,0,-4810),new V(1620,0,-4720),new V(1910,0,-4770),new V(2160,0,-4810)});
        return result.ToArray();
    }
    static int SurfaceSlot(V c) {
        return c.X>2500 && c.Z<1600 && c.Z> -2050?7:c.Z< -1950?5:c.Z>4300?10:11;
    }
    V[] Row(int row,bool sparse,V[] line) {
        if(row==North)return line;
        int[] r=LevelFloor.Stations[row];
        bool toe=Trail && (row==West+1 || row==EastEdge-1);
        bool back=toe || Refined && (row==West-1 || row==EastEdge+1);
        // The two rear rows connect the raised run-ups to the low field.
        // With four columns the coarse diagonal crosses a different part
        // of the slope, up to 37.7 units below the visible western bank.
        bool rear=AlignBanks && (row==West-2 || row==EastEdge+2);
        int count=sparse && row!=West && row!=EastEdge && !back && !rear?4:12;
        int extra=r.Length==4?(sparse?2:5):0;
        V[] result=new V[count+1+extra];
        for(int j=0;j<result.Length;j++){
            float x=j<=count?r[1]+(r[2]-r[1])*(float)j/count:
                r[2]+(r[3]-r[2])*(float)(j-count)/extra;
            float z=r[0];
            if(row==West || row==EastEdge)z+=(float)(75*Math.Sin(x*.0028+1)+42*Math.Cos(x*.004));
            // Keep the short lips clear of the western Gore Magala target
            // and the approach used by the Tigrex family. Move adjacent
            // rows too, preserving the widths of the sloping backs.
            if(Clearance && row>=West-3 && row<=West){
                float dz=row==West?800:row==West-1?690:row==West-2?511:244;
                z-=dz*Math.Max(0,1-Math.Abs(j*4f/count-1)*.76f);
            }
            if(Clearance && (row==EastEdge || row==EastEdge+1))
                x+=560*Window(x,-2400,-990,-820,780);
            result[j]=new V(x,0,z);
        }
        if(toe || Trail && (row==West || row==West-1 || row==EastEdge || row==EastEdge+1))
            return ShortRow(row,result,toe);
        return result;
    }
    static V[] ShortRow(int row,V[] source,bool toe){
        // Retain the horizontal spans of the two 0.7.4 lips. Keep a
        // separate nine-point row on the run-up side of each take-off.
        bool west=row==West || row==West-1 || row==West+1;
        bool back=row==West-1 || row==EastEdge+1;
        int start=Array.FindIndex(source,p=>p.X>=(west?-2800:-400));
        int stop=Array.FindLastIndex(source,p=>p.X<=(west?-200:2200));
        Bin.Check(start>0 && stop<source.Length-1 && stop-start>=4,"Unexpected shelf profile");
        var line=new List<V>(source.Take(start));
        float span=west?1243.75f:1215;
        for(int i=0;i<=SoilLedge.End;i++){
            int k=west?SoilLedge.End-i:i;
            float t=west?1-SoilLedge.Run[k]:SoilLedge.Run[k];
            float x=(west?-2100.625f:269.894f)+t*span;
            float z=west?-2065+68*(t-.5f):3164+55*(t-.5f);
            z+=(west?-1:1)*(toe?-126:span*SoilLedge.Inset[k]);
            if(back)z+=(west?-1:1)*(west?232:326);
            line.Add(new V(x,SoilLedge.Lift[k]*(back?.96f:1),z));
        }
        return line.Concat(source.Skip(stop+1)).ToArray();
    }
    V Grade(V point,int row,int band){
        if(Trail && (row==West || row==West-1 || row==EastEdge || row==EastEdge+1)){
            bool raised=(row==West || row==West-1)?band<West:band>=EastEdge;
            point.Y=LevelFloor.Y+(raised?point.Y:0);
            point.Y=Threshold(point);
            return point;
        }
        float x=point.X;point.Y=band<North?Crest:LevelFloor.Y;
        if((row==West-1 || row==West) && band<West)
            point.Y+=WestStep*Window(x,-2480,-1880,-920,-295);
        if((row==EastEdge+1 || row==EastEdge) && band>=EastEdge)
            point.Y+=EastStep*Window(x,Clearance?-240:-630,Clearance?350:90,1180,1870);
        if(Refined){
            // Compress the entire sampled front including both zero-height
            // ends. Both sheets, W00 and the painted rock use this same line.
            // Leave the access ramp deep enough to run up from behind.
            if((row==West-1 || row==West) && x>=-2800 && x<=-200){
                point.X=(x-1478.75f)*.5f;
                if(row==West)point.Z=(point.Z-2317.393f)*.5f;
            }
            if((row==EastEdge || row==EastEdge+1) && x>=-400 && x<=2200){
                point.X=(x+866.478f)*.5f;
                if(row==EastEdge)point.Z=(point.Z+3333.389f)*.5f;
            }
        }
        point.Y=Threshold(point);
        return point;
    }
    void DropLine(V[] row,int r){
        for(int j=1;j<row.Length;j++){
            V a=Grade(row[j-1],r,r),b=Grade(row[j],r,r),c=Grade(row[j],r,r-1),d=Grade(row[j-1],r,r-1);
            if(a.Y==d.Y && b.Y==c.Y)continue;
            if(r==EastEdge){V q=a;a=c;c=q;q=b;b=d;d=q;}
            Bin.Check(a.Y<=d.Y && b.Y<=c.Y,"Opposing ledge ends");
            sides.Add(new Drop{A=a,B=b,C=c,D=d,Climb=r==North});
        }
    }
    LevelFloor BuildSheet(bool sparse){
        var s=new Soup();
        var line=FaceLine();
        var rows=LevelFloor.Stations;
        V[] from=null;
        for(int r=0;r<rows.Length;r++){
            var to=Row(r,sparse,line);
            if(!sparse && (r==North || r==West || r==EastEdge))DropLine(to,r);
            if(from!=null){
                int a=0,b=0,na=from.Length-1,nb=to.Length-1;
                // The eastern spur starts and ends at an open boundary.
                if(rows[r-1].Length!=rows[r].Length){
                    if(rows[r-1].Length==4)na-=sparse?2:5;
                    if(rows[r].Length==4)nb-=sparse?2:5;
                }
                while(a<na || b<nb){
                    V left=Grade(from[a],r-1,r-1),right=Grade(to[b],r,r-1);
                    V v=Grade(to[Math.Min(nb,b+1)],r,r-1),u=Grade(from[Math.Min(na,a+1)],r-1,r-1);
                    if(a==na || (b<nb && (left-v).Length<=(right-u).Length)){
                        s.Face(left,right,v,SurfaceSlot((left+right+v)*(1f/3)));b++;
                    }else{
                        s.Face(left,right,u,SurfaceSlot((left+right+u)*(1f/3)));a++;
                    }
                }
            }
            from=to;
        }
        return s.Finish(false);
    }
    LevelFloor CreateTerraces(){
        var sheet=BuildSheet(false);
        var paint=new Soup();
        // Keep rock normals separate from the upper and lower soil.
        foreach(var side in sides){
            int slices=side.Climb?5:1;
            for(int j=0;j<slices;j++){
                float bottom=(float)j/slices,top=(float)(j+1)/slices;
                V a=side.A,b=side.B,c=side.C,d=side.D;
                paint.Quad(a+(d-a)*bottom,b+(c-b)*bottom,b+(c-b)*top,a+(d-a)*top,0);
            }
        }
        int offset=sheet.Points.Length;
        PaintPoints=sheet.Points.Concat(paint.Verts).ToArray();
        // Leave the native road visible in the mouths. The infill is
        // hidden there and still covers the gap inside the field.
        for(int i=0;i<offset;i++){
            float w;var entry=Closest(PaintPoints[i],out w);
            if(entry==null)continue;
            PaintPoints[i].Y-=w*w*(entry.Peer==5?105:entry.Peer==4?128:92);
        }
        PaintFaces=sheet.Faces.Concat(paint.Tris.Select(t=>new Tri(t.A+offset,t.B+offset,t.C+offset,Causeway.Host))).ToArray();
        return sheet;
    }
    LevelFloor WallsForShelf(bool shell){
        // The inward-facing 200-unit strip is distinct from the outward
        // climbing or step surface. Keep their adjacency independent.
        var body=new Soup();var cap=new Soup();
        foreach(var side in sides){
            V a=side.A,b=side.B,c=side.C,d=side.D,up=new V(0,200,0);
            if(Trail && !side.Climb && (a.Y==d.Y || b.Y==c.Y))
                body.Quad(a.Y==d.Y?a:a-up,b.Y==c.Y?b:b-up,c,d,shell?5:25);
            else body.Quad(a-up,b-up,c,d,side.Climb?(shell?2:0):(shell?3:23));
            cap.Quad(c,d,d+up,c+up,side.Climb?(shell?1:12):(shell?4:24));
        }
        int offset=body.Verts.Count;
        body.Verts.AddRange(cap.Verts);body.Slots.AddRange(cap.Slots);
        body.Tris.AddRange(cap.Tris.Select(t=>new Tri(t.A+offset,t.B+offset,t.C+offset,t.Part)));
        return body.Finish(true);
    }
    void ShapeShelves(){
        ShapeSeven();
        foreach(var l in Plan.Layers) {
            var m=l.Mesh;
            var shell=l==Plan.WallShell;
            if(!shell && (!(m is Model) || l.Name.Contains("_LODx_")))continue;
            var border=new HashSet<int>();
            if(shell)for(int i=0;i<m.Faces.Length;i++){
                if(FieldLayout.Slot((Collision)m,i)!=0)continue;
                for(int k=0;k<3;k++)border.Add(m.Faces[i][k]);
            }
            for(int j=0;j<m.Points.Length;j++){
                V p=m.Points[j];
                if(shell && !border.Contains(j))continue;
                float rise=Blend((-p.Z-4930)/1140)*Blend((15200-p.Y)/3600);
                if(l==Plan.Surface && p.Y<=8015)rise=Blend((-p.Z-5720)/405);
                V old=m.Original[j];
                float y=shell?Protect(old,p.Y+Rise*rise):Scenery(old,p.Y+Rise*rise);
                if(Refined && !shell){
                    // The upper soil is behind the new north return. Keep
                    // it below the court before blending into the tunnel.
                    float w=Window(p.X,1430,1730,2340,2480)*Window(p.Z,-2600,-2050,-1050,-800)*
                        Window(old.Y,6850,7350,7720,7990);
                    y+=w*(Bedding(old)-y);
                }
                m.Points[j].Y=y;
            }
            KeepFacing(m);
        }
    }
    LevelFloor coarse;
    byte[] EncodeShelf(LayoutLayer l,Collision c){
        if(l==Plan.Ground)return c.LevelSeven(Floor);
        if(l==Plan.Camera || l==Plan.Shell){
            if(coarse==null)coarse=BuildSheet(true);
            return c.LevelSeven(coarse);
        }
        var shifted=Collision.InspectField(c.EncodeField(false,true,true),c.Member);
        return shifted.LevelSeven(WallsForShelf(l==Plan.WallShell),Trail);
    }
    byte[] PaintShelf(Model m,byte[] raw){
        byte[] d=EarthworkModel.Append(new Model(raw,m.Member),PaintPoints,PaintFaces,true);
        var start=m.Groups[Causeway.Host];
        int first=start.Stream+start.Count*start.Stride;
        var normals=new V[PaintPoints.Length];
        foreach(var f in PaintFaces){
            V cross=f.Cross(PaintPoints);
            for(int j=0;j<3;j++)normals[f[j]]+=cross;
        }
        for(int i=0;i<PaintPoints.Length;i++){
            V p=PaintPoints[i];int at=first+i*28;
            if(i>=Floor.Points.Length){
                Bin.Set(d,at+16,p.X/870f+.085f*(float)Math.Sin(.004*p.Y));
                Bin.Set(d,at+20,(LevelFloor.Y-p.Y)/710f+.065f*(float)Math.Sin(.006*p.X));
            }
            EarthColors.Soil(d,at+24,p,normals[i].Unit,p.Y-LevelFloor.Y,
                BridgeAndShade && normals[i].Unit.Y>.85f && p.Y>=LevelFloor.Y+32 && p.Y<=LevelFloor.Y+101);
        }
        return d;
    }
}
}
