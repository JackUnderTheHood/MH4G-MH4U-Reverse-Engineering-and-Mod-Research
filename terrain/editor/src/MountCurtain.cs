using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // Reuse only the old timber and foliage draws on the merged ridge.
    // The west climb has its own two material runs (34 and 40).
    sealed class MountCurtain {
        internal static bool Replaced(int group){
            return group==17 || group==20 || group>=35 && group<=39 || group>=41 && group<=45;
        }
        struct Column {
            internal V Foot,Out;
            internal float Run;
        }
        struct Vertex {
            internal V Point,Normal;
            internal float S,T;
            internal int Shade;
        }
        readonly Model model;
        readonly byte[] data;
        readonly Column[] rim;
        int budget;

        internal MountCurtain(AreaFit room,byte[] bytes){
            data=bytes;model=room.Model;
            Bin.Check(room.Code==503 && room.mountRim.Count==18 && model.Groups.Length==62 &&
                model.Points.Length==11811 && model.Faces.Length==8680,"Unexpected Mount ridge mesh");
            var points=room.mountRim.Select(p=>room.Ground.Points[p[0]]).ToArray();
            rim=new Column[points.Length];
            V up=new V(0,1,0);
            for(int i=0;i<points.Length;i++){
                V a=i==0?new V():(points[i]-points[i-1]).Unit;
                V b=i==points.Length-1?new V():(points[i+1]-points[i]).Unit;
                rim[i]=new Column{Foot=points[i],Out=(a+b).Unit.Cross(up),
                    Run=i==0?0:rim[i-1].Run+(points[i]-points[i-1]).Length};
            }
        }
        // Split long stretches first. Every change of direction remains
        // a shared column, including the short native seams at both ends.
        Column[] Columns(int spans,bool outside){
            var line=(Column[])rim.Clone();
            line[0]=Along(line[1],line[0],outside?.30f:.19f);
            line[17]=Along(line[16],line[17],outside?.42f:.24f);
            int[] cuts=Enumerable.Repeat(1,line.Length-1).ToArray();
            for(int j=cuts.Length;j<spans;j++){
                int k=0;
                float best=0;
                for(int i=0;i<cuts.Length;i++){
                    float d=(line[i+1].Run-line[i].Run)/cuts[i];
                    if(d>best){best=d;k=i;}
                }
                cuts[k]++;
            }
            var result=new List<Column>();
            for(int i=0;i<cuts.Length;i++)for(int k=0;k<cuts[i];k++)
                result.Add(Along(line[i],line[i+1],(float)k/cuts[i]));
            result.Add(line.Last());
            return result.ToArray();
        }
        static Column Along(Column a,Column b,float u){
            return new Column{Foot=a.Foot+(b.Foot-a.Foot)*u,Out=(a.Out+(b.Out-a.Out)*u).Unit,Run=a.Run+(b.Run-a.Run)*u};
        }
        static float Wave(float s){return (float)Math.Sin(s);}
        Vertex Card(Column c,int layer,int row){
            float d=c.Run,u=d/595f;
            float y,z,s,t,rise=MountRise;
            V up=new V(0,1,0),normal=c.Out;
            float w=Wave(d*.0063f)+.45f*Wave(d*.0162f);
            float light=11*w+8*Wave(d*.0027f+row*.8f)+8;
            float end=Math.Max(0,Math.Max(rim[1].Run-d,d-rim[16].Run));
            if(layer==0){
                // A solid backing curls under the top soil. Where old
                // branches ended, alpha holes now reveal wood, not sky.
                y=row==0?-34:row==1?679+80*w:row==2?rise-.4f:rise-2;
                z=row==0?-4.25f:row==1?-6.05f+2.585f*w:row==2?1:-398;
                if(row==3)normal=up;
                s=d/371+.05f*Wave(y*.005f);t=(y+(row==3?344:0))/723;
                light+=row==0?43:row==1?48:63;
            }else if(layer==1){
                // Low roots at the foot of the wall.
                y=row==0?-27:row==1?34:row==2?104+18*w:227+54*w;
                z=row==0?43:row==1?11:row==2?-5:-47;
                s=d/353+.14f*Wave(y*.005f);t=y/690+.33f;
                light+=row==3?43:51;
            }else if(layer==2){
                y=row==0?-17:row==4?rise+4:row*350+49*Wave(u*2.1f+row*.98f);
                z=23+6*Wave(u*4.2f+row)+4*Wave(y*.007f+d*.012f);
                // The east face also carries the two elevated Seltas
                // references. Keep the leaves close to their native
                // clearance without altering wall or actor placement.
                float east=Fade((c.Foot.X-2890)/250);
                float thin=3.45f+.48f*w;
                z+=(thin-z)*east;
                s=u+.11f*Wave(u*2.1f+row*.63f)+.05f*Wave(row*1.43f);
                t=y/654+.19f*Wave(u*2.6f)+.11f*Wave(u*.82f+row)+.19f;
                light+=56+row*5;
            }else{
                // A second native vine texture overlaps the crown. Turn
                // the mesh onto the plateau so the top reads from above.
                y=row==0?rise-230+65*w:row==1?rise+7:rise-4;
                z=row==0?39+3*w:row==1?34:-164;
                if(row==1)normal=(normal+up).Unit;
                if(row==2)normal=up;
                s=d/651+.06f*w+.04f*row;
                t=(y-rise+(row==2?162:0))/576+.21f;
                light+=row==0?67:81;
            }
            // Tuck the two outside returns into the old tree trunks.
            // The bent ends are beyond the two native perimeter walls.
            // Extend the back panel along the east tangent before it turns.
            // Keep its top flat through both returns.
            float turn=layer==0 && d>rim[16].Run?.415f:0;
            V tucked=c.Foot+new V(end*turn,-end*(row==0?1.1f:layer==0?0:.19f),-end*(.83f+.17f*w));
            // At tight inside bends adjacent knots can be only 31
            // units apart. Sweep the inward lip in parallel across the
            // whole ridge so the back edge cannot fold over itself.
            V sweep=(layer==0 && row==3 || layer==3 && row==2)?new V(-.365f,0,.931f):c.Out;
            return new Vertex{Point=tucked+sweep*z+up*y,Normal=normal,S=s,T=t,Shade=(int)Math.Round(light)};
        }
        void Panel(int id,Column[] columns,int first,int width,int layer,int rows,bool corner=false){
            var group=model.Groups[id];
            string material=layer<2?"108":(layer==2 || id==38)?"4":"61";
            Bin.Check(group.Name.EndsWith("_m00_"+material,StringComparison.Ordinal) && group.Stride==28 &&
                first+width<columns.Length,"Unknown Mount material");
            var vertices=new List<Vertex>();
            var indices=new List<int>();
            int stride=width+1;
            for(int j=0;j<=rows;j++)
                for(int i=first;i<=first+width;i++)vertices.Add(Card(columns[i],layer,j));
            for(int j=0;j<rows;j++){
                int bottom=j*stride,top=bottom+stride;
                if(j>0){
                    indices.Add(indices.Last());indices.Add(top);
                }
                for(int i=0;i<=width;i++){
                    indices.Add(top+i);indices.Add(bottom+i);
                }
            }
            // Split the final triangle at its outside boundary to retain
            // the source draw's odd triangle count.
            if(corner){
                int end=indices.Last();
                Vertex a=vertices[end],b=vertices[end-1];
                indices[indices.Count-1]=vertices.Count;
                vertices.Add(new Vertex{Point=(a.Point+b.Point)*.5f,Normal=(a.Normal+b.Normal).Unit,
                    S=(a.S+b.S)*.5f,T=(a.T+b.T)*.5f,Shade=(a.Shade+b.Shade)/2});
                indices.Add(end);
            }
            Bin.Check(vertices.Count<=group.Count && indices.Count<=group.IndexCount,"Vine stream capacity "+id);
            int wrap=(int)Math.Floor(.5f*(vertices[0].S+vertices[width].S));
            for(int i=0;i<group.Count;i++){
                int at=model.Offset[group.Start+i];
                var v=vertices[Math.Min(i,vertices.Count-1)];
                v.Point.Write(data,at);FieldStreams.Include(data,group.Box,v.Point);
                FieldStreams.Normal(data,at+12,v.Normal);
                Bin.Set(data,at+16,v.S-wrap);Bin.Set(data,at+20,v.T);
                for(int k=0;k<3;k++)data[at+24+k]=(byte)Math.Max(1,Math.Min(127,v.Shade+2*k));
                data[at+27]=255;
            }
            int buffer=Bin.I(data,60)+2*group.IndexStart;
            for(int i=0;i<group.IndexCount;i++)
                FieldStreams.U16(data,buffer+2*i,group.Base+indices[Math.Min(i,indices.Count-1)]);
            budget+=width*rows*2+(corner?1:0)-model.Faces.Count(t=>t.Part==id);
        }
        internal void Write(){
            Panel(17,Columns(34,true),0,34,0,3,true);
            Panel(20,rim,1,15,1,3);
            var vines=Columns(31,false);
            Panel(35,vines,0,6,2,4);
            Panel(36,vines,6,12,2,4);
            Panel(37,vines,18,5,2,4);
            Panel(39,vines,23,8,2,4);
            var crown=Columns(32,false);
            Panel(41,crown,0,8,3,2);
            Panel(42,crown,8,6,3,2);
            Panel(43,crown,14,6,3,2);
            Panel(44,crown,20,4,3,2);
            Panel(45,crown,24,6,3,2);
            Panel(38,crown,30,2,3,2);
            var result=new Model(data,model.Member);
            Bin.Check(budget==0 && result.Faces.Length==model.Faces.Length,"Vine strip count changed");
        }
    }
}
}
