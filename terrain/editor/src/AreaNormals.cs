using System;
using System.Linq;
using System.Collections.Generic;

namespace Terrain {
sealed partial class AreaFit {
    // Refer to retail vertex ordinals, before inserting an optional jump.
    internal readonly List<int> NormalOrdinals=new List<int>();

    // A collapsed wall can have less than one unit of rise and still carry
    // a vertical geometric normal. Rotating its original vertex normals with
    // that sliver can even aim them below the floor. Limit the correction
    // to a whole fan of faces on one final, nearly horizontal contact.
    internal void AlignFloorNormals(byte[] data,LightOptions options) {
        if(!options.Enabled || options.Strength==0 || Code==1506 || Number==10)return;
        var m=Model;
        int count=m.Points.Length;
        var range=new float[count];
        var relief=new float[count];
        var exposed=new bool[count];
        var allowed=Enumerable.Range(0,m.Groups.Length).Select(j=>
            AreaAmbient.Solid(m,j) && (Code!=1502 || j==30) &&
            (Bin.I(m.Bytes,32)==1 || (Bin.I(m.Bytes,Bin.I(m.Bytes,52)+48*j+4)&4095)==0)).ToArray();
        foreach(var f in m.Faces) {
            float old=f.High(m.Original).Y-f.Low(m.Original).Y;
            float span=f.High(m.Points).Y-f.Low(m.Points).Y;
            V n=f.Cross(m.Points);
            bool front=allowed[f.Part] && n.Length>.0001f && n.Y>=-.025f*n.Length;
            for(int k=0;k<3;k++){
                int i=f[k];
                if(!allowed[f.Part])range[i]=float.MaxValue;
                range[i]=Math.Max(range[i],span);
                relief[i]=Math.Max(relief[i],old);
                exposed[i]|=front;
            }
        }
        var ground=Physical["g00"];
        float mix=Math.Min(1,options.Strength/80f);
        for(int i=0;i<count;i++){
            if(!exposed[i] || range[i]>5 || relief[i]<16 || range[i]*8>relief[i])continue;
            var p=m.Points[i];
            if(Math.Abs(p.Y-m.Original[i].Y)<12)continue;
            int at=m.Offset[i]+12;
            var packed=new V((sbyte)data[at],(sbyte)data[at+1],(sbyte)data[at+2])*(1f/127);
            if(packed.Y>=.82f || Math.Abs(packed.Length-1)>.03f)continue;
            var support=Final.At(p);
            if(support.Outside>.1f || Math.Abs(p.Y-support.Y)>7)continue;
            if((Code==1509 && ground.Material(support.Face)==27) || (Code==209 && ground.Material(support.Face)==6))continue;
            var axis=ground.Faces[support.Face].Cross(ground.Original).Unit;
            if(axis.Y<.996f)continue;
            var from=packed.Unit;
            float dot=Math.Max(-1,Math.Min(1,from.Dot(axis)));
            var tangent=from-axis*dot;
            if(tangent.Length<.0001f)tangent=axis.Cross(new V(1,0,0));
            // Keep a small fraction of the native directional variation.
            // Angular blending remains stable on inverted unit vectors.
            float angle=(float)Math.Acos(dot);
            angle+=(Math.Min(.18f,.15f*angle)-angle)*mix;
            var to=axis*(float)Math.Cos(angle)+tangent.Unit*(float)Math.Sin(angle);
            FieldStreams.Normal(data,at,to.Unit);
            NormalOrdinals.Add(i);
        }
    }
}
}
