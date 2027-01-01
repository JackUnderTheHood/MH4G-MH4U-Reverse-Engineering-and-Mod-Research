using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class BridgeProfile {
    V[] banks;
    // Boundary indices 0..7 enclose the bed. Stations 8..19 are the
    // western outline, 20..27 the eastern rock and 28..31 interior points.
    // The west panel has twelve additional 0x7B faces. Repeat their exact
    // horizontal subdivision on the permanent abutment so changing the
    // ground filter cannot introduce an invisible ramp on either flank.
    static readonly int[] channel={
        0,19,1, 0,7,16, 0,16,17, 0,17,18, 0,18,19, 1,25,2, 1,19,27, 1,26,25, 1,27,26,
        2,23,3, 2,24,23, 2,25,24, 3,21,4, 3,22,21, 3,23,22, 4,11,5, 4,19,11, 4,27,19,
        4,21,20, 4,20,27, 5,13,6, 5,11,12, 5,12,13, 6,14,7, 6,13,14, 7,14,15, 7,15,16,
        8,9,19, 9,10,11, 9,11,19
    };
    static readonly int[] landings={
        9,8,30, 30,29,9, 10,29,28, 8,31,30, 10,12,11, 19,18,8,
        17,16,31, 8,18,31, 12,10,28, 31,18,17, 9,29,10, 30,31,16,
        12,28,13, 13,29,14, 13,28,29, 14,30,15, 14,29,30, 15,30,16,
        20,21,25, 20,25,26, 20,26,27, 21,22,23, 21,23,25, 23,24,25
    };
    static readonly int[] ramp={30,29,28,31,12,11,19,18,17,16};
    void Ends(V[] source){
        banks=new V[32];
        int[] seams={1054,1055,1070,4,0,2};
        for(int j=0;j<6;j++){
            V v=source[seams[j]];
            v.Y+=Lift(v,j>=3);
            banks[(j<3?8:17)+j]=v;
        }
        int[] heights={-62,-59,-79,-30,-109,46,16,-21,-165,-138};
        for(int j=0;j<ramp.Length;j++){
            V v=source[1082+j];
            v.Y=heights[j];
            banks[ramp[j]]=v;
        }
        banks[13]=new V(320,Bed,706);
        banks[14]=new V(-106,Bed,537);
        banks[15]=new V(-358,Bed,267);
        // Tuck the eastern toe in behind the 600-unit landing fan of
        // the low bank. All walls and the ground share these stations.
        banks[23]=new V(2425,633,-1566);
        banks[24]=new V(2392,669,-1748);
        banks[25]=new V(2290,703,-1925);
        banks[26]=new V(2000,718,-2080);
        banks[27]=new V(1830,727,-1980);
    }
    public int Shape(V[] ring,List<V> points,List<Tri> faces){
        Array.Copy(ring,banks,8);
        var map=new Dictionary<V,int>();
        Func<V,int> add=p=>{
            int id;
            if(!map.TryGetValue(p,out id)){map.Add(p,id=points.Count);points.Add(p);}
            return id;
        };
        // Canonical evaluation of thirds keeps neighbouring fragments
        // joined even at non-integral native seam coordinates.
        for(int i=0;i<channel.Length;i+=3){
            V a=banks[channel[i]],b=banks[channel[i+1]],c=banks[channel[i+2]];
            var index=new int[4,4];
            for(int j=0;j<=3;j++)for(int k=0;k<=3-j;k++){
                int h=3-j-k;
                double x=((double)a.X*h+(double)b.X*j+(double)c.X*k)/3;
                double z=((double)a.Z*h+(double)b.Z*j+(double)c.Z*k)/3;
                index[j,k]=add(new V((float)x,Bed,(float)z));
            }
            for(int j=0;j<3;j++)for(int k=0;k<3-j;k++){
                faces.Add(new Tri(index[j,k],index[j+1,k],index[j,k+1],0));
                if(k<2-j)faces.Add(new Tri(index[j+1,k],index[j+1,k+1],index[j,k+1],0));
            }
        }
        int first=points.Count;
        for(int j=8;j<banks.Length;j++)points.Add(banks[j]);
        for(int i=0;i<landings.Length;i+=3)
            faces.Add(new Tri(first-8+landings[i],first-8+landings[i+1],first-8+landings[i+2],0));
        var v=points.ToArray();
        Bin.Check(faces.Count==294 && faces.All(t=>t.Cross(v).Y>1 && t.Cross(v).Unit.Y>.84f),
            "Invalid channel or abutment orientation");
        return first;
    }
    // The original wall group 2 and lip group 4 mark the exposed ends.
    // Complete the west wall in group 4, so it never crosses the intact
    // approach. The east uses the original high wall pair.
    static void Wall(StepSbc fit,V a,V b,int slot,int cap){
        var up=new V(0,200,0);
        int i=fit.Add(new V(a.X,Bed-200,a.Z)),j=fit.Add(a);
        int k=fit.Add(b),l=fit.Add(new V(b.X,Bed-200,b.Z));
        fit.Face(i,j,k,slot);fit.Face(i,k,l,slot);
        if(cap<0)return;
        int s=fit.Add(a),t=fit.Add(b),u=fit.Add(b+up),v=fit.Add(a+up);
        fit.Face(s,t,u,cap);fit.Face(s,u,v,cap);
    }
    public void Walls(StepSbc fit,bool shell){
        for(int i=2;i<12;i++)if(i!=5 && i!=6)
            Wall(fit,banks[8+i],banks[8+(i+1)%12],shell?2:1,shell?4:7);
        for(int i=2;i<8;i++)
            Wall(fit,banks[20+(i+1)%8],banks[20+i],shell?0:11,shell?1:8);
    }
    public byte[] ExposedEnd(Collision c,bool shell){
        var end=new StepSbc(c,new int[0],4);
        Bin.Check(end.FaceCount==4 && end.VertexCount==6 && end.LinkCount==4,"Unexpected end switch");
        for(int i=0;i<2;i++)Wall(end,banks[8+i],banks[9+i],shell?2:1,-1);
        return end.Write();
    }
    static void Side(SurfacePatch rock,V left,V right,float start,int slices){
        float end=start+left.DistanceXZ(right)/640;
        int previous=-1;
        for(int j=0;j<=slices;j++){
            float f=(float)j/slices;
            V a=new V(left.X,Bed-10+(left.Y-Bed+10)*f,left.Z);
            V b=new V(right.X,Bed-10+(right.Y-Bed+10)*f,right.Z);
            // Reuse the original cliff's UV direction and ambient range.
            // The contact rims and the foot of the rock stay on the wall.
            float u=.041f*(float)Math.Sin(f*5);
            float tint=33+16*f+6*(float)Math.Sin((start+end)*2+f*3);
            var rgb=new V(tint,tint,tint+18);
            int i=rock.Vertex(a,new V(start+u,.12f+a.Y/655,0),rgb);
            int k=rock.Vertex(b,new V(end+u,.12f+b.Y/655,0),rgb);
            if(j>0)rock.Quad(previous,i,k,previous+1);
            previous=i;
        }
    }
    public void PaintSides(SurfacePatch rock){
        float s=1.37f,t=3.88f;
        for(int i=0;i<12;i++){
            int j=(i+1)%12;
            if(i!=5 && i!=6)Side(rock,banks[8+i],banks[8+j],s,2);
            s+=banks[8+i].DistanceXZ(banks[8+j])/640;
        }
        for(int i=0;i<8;i++){
            int j=(i+1)%8;
            t-=banks[20+i].DistanceXZ(banks[20+j])/640;
            Side(rock,banks[20+j],banks[20+i],t,5);
        }
    }
}
}
