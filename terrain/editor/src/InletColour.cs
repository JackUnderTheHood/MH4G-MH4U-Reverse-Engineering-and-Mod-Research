using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    // Reuse the local rock shader. Continue the two axes of the bank's
    // texture through the old inlet, diffusing the residual and vertex
    // colour over a welded graph. An edge shared with the shore takes
    // its exact UV and colour from that shore, in the final lighting pass.
    struct BankSample {
        public V Tint,UV;
    }
    static V RockAxes(V p){
        return new V(.000473f*p.X-.003032f*p.Z+2.428f,-.002256f*p.X+.000144f*p.Z+5.541f,0);
    }
    internal int ShoreMatches;
    void PaintStone(byte[] d){
        var m=Model;
        var points=new Dictionary<V,int>();
        var rk=new[]{32,39};
        int table=Bin.I(d,52);
        foreach(int j in rk){
            var part=m.Groups[j];
            Bin.Check(TerrainLighting.Supported(m,j) && TerrainLighting.Supported(m,30) &&
                part.Stride==28 && m.Groups[30].Stride==28 && m.Groups[30].TextureName.Contains("yuka00"),
                "Inlet rock material changed");
            int at=table+48*j;
            Bin.Set(d,at+4,(Bin.I(d,at+4)&~0xfff000)|(m.Groups[30].Material<<12));
            d[at+9]=d[table+48*30+9];
            for(int i=part.Start;i<part.Start+part.Count;i++){
                var p=m.Points[i];
                if(!points.ContainsKey(p))points.Add(p,points.Count);
            }
        }
        var graph=points.Select(k=>new HashSet<int>()).ToArray();
        foreach(Tri face in m.Faces.Where(t=>rk.Contains(t.Part)))for(int j=0;j<3;j++){
            int a=points[m.Points[face[j]]],b=points[m.Points[face[(j+1)%3]]];
            if(a!=b){graph[a].Add(b);graph[b].Add(a);}
        }
        var nodes=new V[points.Count];
        foreach(var p in points)nodes[p.Value]=p.Key;
        var values=new BankSample[nodes.Length];
        var locked=new Dictionary<int,int>();
        var bank=m.Groups[30];
        for(int i=bank.Start;i<bank.Start+bank.Count;i++){
            int k;
            if(!points.TryGetValue(m.Points[i],out k) || locked.ContainsKey(k))continue;
            int o=m.Offset[i]+24;
            locked.Add(k,i);
            values[k].UV=m.UV[i]-RockAxes(nodes[k]);
            values[k].Tint=new V(d[o],d[o+1],d[o+2]);
        }
        ShoreMatches=locked.Count;
        Bin.Check(ShoreMatches>=60,"Missing dry inlet seam");
        var free=Enumerable.Range(0,nodes.Length).Where(k=>!locked.ContainsKey(k)).ToArray();
        foreach(int k in free){
            float sum=0;
            foreach(int i in locked.Keys){
                V delta=nodes[k]-nodes[i];
                float w=1/(1600+delta.Dot(delta));
                values[k].UV+=values[i].UV*w;
                values[k].Tint+=values[i].Tint*w;
                sum+=w;
            }
            values[k].UV*=1/sum;values[k].Tint*=1/sum;
        }
        var neighbors=graph.Select(e=>e.OrderBy(i=>i).ToArray()).ToArray();
        for(int pass=0;pass<120;pass++){
            foreach(int k in free){
                if(neighbors[k].Length==0)continue;
                float mass=0;
                V hue=new V(),uv=new V();
                foreach(int i in neighbors[k]){
                    float w=1/Math.Max(18,(nodes[k]-nodes[i]).Length);
                    hue+=values[i].Tint*w;
                    uv+=values[i].UV*w;
                    mass+=w;
                }
                values[k].Tint=hue*(1/mass);values[k].UV=uv*(1/mass);
            }
        }
        foreach(int j in rk)for(int i=m.Groups[j].Start;i<m.Groups[j].Start+m.Groups[j].Count;i++){
            int k=points[m.Points[i]],o=m.Offset[i],source;
            if(locked.TryGetValue(k,out source))Buffer.BlockCopy(d,m.Offset[source]+16,d,o+16,11);
            else{
                var p=nodes[k];
                V uv=RockAxes(p)+values[k].UV;
                Bin.Set(d,o+16,uv.X);Bin.Set(d,o+20,uv.Y);
                float gain=(float)(1+.036*Math.Sin(p.X*.007+p.Z*.003)+.027*Math.Cos(p.Z*.008));
                V v=values[k].Tint*gain;
                for(int t=0;t<3;t++)d[o+24+t]=(byte)Math.Min(127,Math.Round(t==0?v.X:t==1?v.Y:v.Z));
            }
            d[o+27]=255;
        }
    }
}
}
