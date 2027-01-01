using System;
using System.Collections.Generic;
using System.Threading.Tasks;

namespace Terrain {
sealed partial class Renderer {
    sealed class Dye {
        public readonly V A,B,C;
        public Dye Overlay;
        public Dye(V a,V b,V c){A=a;B=b;C=c;}
    }
    struct FaceDraw {
        public V A,B,C,U,T,S;
        public Texture Map;
        public SurfaceLayers.Detail Detail;
        public int Color;
        public float Light;
        public Dye Multiplier;
    }
    struct Corner {
        public V Position,UV,Layer,Shade,OverlayShade;
        public float Distance;
    }
    // Workers own disjoint scanlines. Each band preserves the source triangle
    // order for equal-depth fragments. WPF objects stay on the calling thread.
    const int BandHeight=40;
    readonly ParallelOptions options=new ParallelOptions{MaxDegreeOfParallelism=Math.Max(1,Math.Min(6,Environment.ProcessorCount-1))};
    readonly List<FaceDraw> triangles=new List<FaceDraw>(2048);
    readonly List<List<int>> bands=new List<List<int>>();
    readonly Corner[] clipped=new Corner[4];
    V[] projected=new V[0];
    int bandCount;
    internal bool SerialRaster {get;set;}

    void BeginBatches() {
        triangles.Clear();
        bandCount=(height+BandHeight-1)/BandHeight;
        while(bands.Count<bandCount)bands.Add(new List<int>(128));
        for(int i=0;i<bandCount;i++)bands[i].Clear();
    }
    void DrawBatches() {
        if(SerialRaster || bandCount<4 || options.MaxDegreeOfParallelism==1) {
            for(int i=0;i<bandCount;i++)DrawBand(i);
        } else Parallel.For(0,bandCount,options,DrawBand);
    }
    void DrawBand(int band) {
        int first=band*BandHeight,last=Math.Min(height,first+BandHeight)-1;
        foreach(int index in bands[band]) {
            var d=triangles[index];
            Triangle(d.A,d.B,d.C,d.U,d.T,d.S,d.Map,d.Color,d.Light,0,first,last,d.Detail,d.Multiplier);
        }
    }
    void Submit(V[] positions,Tri tri,V a,V b,V c,V[] uv,Texture tex,int color,float light,int overlay,SurfaceLayers.Detail detail=null,Dye paint=null) {
        if(a.Z>0 && b.Z>0 && c.Z>0) {
            Enqueue(a,b,c,uv==null?new V():uv[tri.A],uv==null?new V():uv[tri.B],
                uv==null?new V():uv[tri.C],tex,color,light,overlay,detail,paint);
            return;
        }
        if(a.Z<=0 && b.Z<=0 && c.Z<=0)return;
        int count=0;
        var previous=MakeCorner(positions,uv,tri.C);
        if(detail!=null)previous.Layer=detail.C;
        if(paint!=null)previous.Shade=paint.C;
        var extra=paint==null?null:paint.Overlay;
        if(extra!=null)previous.OverlayShade=extra.C;
        for(int i=0;i<3;i++) {
            var current=MakeCorner(positions,uv,tri[i]);
            if(paint!=null)current.Shade=i==0?paint.A:i==1?paint.B:paint.C;
            if(extra!=null)current.OverlayShade=i==0?extra.A:i==1?extra.B:extra.C;
            if(detail!=null)current.Layer=i==0?detail.A:i==1?detail.B:detail.C;
            if((current.Distance>=1)!=(previous.Distance>=1)) {
                float t=(1-previous.Distance)/(current.Distance-previous.Distance);
                clipped[count++]=new Corner {
                    Position=previous.Position+(current.Position-previous.Position)*t,
                    OverlayShade=previous.OverlayShade+(current.OverlayShade-previous.OverlayShade)*t,
                    Shade=previous.Shade+(current.Shade-previous.Shade)*t,
                    Layer=previous.Layer+(current.Layer-previous.Layer)*t,
                    UV=previous.UV+(current.UV-previous.UV)*t,Distance=1
                };
            }
            if(current.Distance>=1)clipped[count++]=current;
            previous=current;
        }
        // Anchor the fan at the most distant surviving vertex. A clipped
        // corner can project hundreds of thousands of pixels off screen.
        // Using it for 1-u-v loses the small reciprocal-depth weight and
        // produces horizontal streaks on long triangles near the camera.
        int anchor=0;
        for(int i=1;i<count;i++)if(clipped[i].Distance>clipped[anchor].Distance)anchor=i;
        for(int k=2;k<count;k++){
            Corner x=clipped[anchor],y=clipped[(anchor+k-1)%count],z=clipped[(anchor+k)%count];
            Enqueue(ProjectCorner(x),ProjectCorner(y),ProjectCorner(z),
                x.UV,y.UV,z.UV,tex,color,light,overlay,
                detail==null?null:new SurfaceLayers.Detail(detail.Map,x.Layer,y.Layer,z.Layer),
                paint==null?null:new Dye(x.Shade,y.Shade,z.Shade){Overlay=extra==null?null:new Dye(x.OverlayShade,y.OverlayShade,z.OverlayShade)});
        }
    }
    Corner MakeCorner(V[] p,V[] uv,int index) {
        V relative=p[index]-Cam.Eye;
        return new Corner {Position=relative,UV=uv==null?new V():uv[index],Distance=relative.Dot(Cam.Forward)};
    }
    V ProjectCorner(Corner c) {
        return new V(width*Cam.CenterX+Cam.Right.Dot(c.Position)*Cam.Focal/c.Distance,
            height*0.5f-Cam.Up.Dot(c.Position)*Cam.Focal/c.Distance,1/c.Distance);
    }
    void Enqueue(V a,V b,V c,V u,V t,V s,Texture tex,int color,float light,int overlay,SurfaceLayers.Detail detail,Dye paint) {
        if((a.X<0 && b.X<0 && c.X<0) || (a.X>=width && b.X>=width && c.X>=width))return;
        int top=Math.Max(0,(int)Math.Min(a.Y,Math.Min(b.Y,c.Y)));
        int bottom=Math.Min(height-1,(int)Math.Max(a.Y,Math.Max(b.Y,c.Y)));
        if(bottom<top)return;
        if(overlay!=0) {
            Triangle(a,b,c,u,t,s,tex,color,light,overlay,0,height-1,null,null);
            return;
        }
        int index=triangles.Count;
        triangles.Add(new FaceDraw{A=a,B=b,C=c,U=u,T=t,S=s,Map=tex,Color=color,Light=light,Detail=detail,Multiplier=paint});
        for(int j=top/BandHeight;j<=bottom/BandHeight;j++)bands[j].Add(index);
    }
    void Edge(V p,V q,V a,V b,int color,int opacity,bool xray) {
        if(a.Z<=0 && b.Z<=0)return;
        if(a.Z<=0 || b.Z<=0) {
            V left=p-Cam.Eye,right=q-Cam.Eye;
            float x=left.Dot(Cam.Forward),y=right.Dot(Cam.Forward);
            var cut=ProjectCorner(new Corner{Position=left+(right-left)*((1-x)/(y-x)),Distance=1});
            if(a.Z<=0)a=cut;else b=cut;
        }
        Line(a,b,color,opacity,xray);
    }
    static bool Axis(float start,float delta,float bound,ref float lo,ref float hi) {
        if(delta==0)return start>=0 && start<bound;
        float u=-start/delta,v=(bound-start)/delta;
        lo=Math.Max(lo,Math.Min(u,v));hi=Math.Min(hi,Math.Max(u,v));
        return lo<=hi;
    }
    bool ClipLine(ref V a,ref V b) {
        V d=b-a;
        float lo=0,hi=1;
        if(!Axis(a.X,d.X,width,ref lo,ref hi) || !Axis(a.Y,d.Y,height,ref lo,ref hi))return false;
        if(hi<1)b=a+d*hi;
        if(lo>0)a+=d*lo;
        return true;
    }
}
}
