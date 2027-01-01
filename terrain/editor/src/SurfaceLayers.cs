using System;
using System.Collections.Generic;

namespace Terrain {
// The Steppe and Seaway have material passes with identical positions but
// different texture coordinates. For the editor preview, use vertex byte
// +27 of the XfBA pass as a blend weight. This is an approximation. Nothing
// in this class changes the game streams or the collision transfer.
sealed class SurfaceLayers {
    public sealed class Detail {
        public Texture Map;
        public Tri Paint;
        public V A,B,C;
        public Detail(Texture map,V a,V b,V c){Map=map;A=a;B=b;C=c;}
    }
    sealed class Pair {
        public Tri Base,Paint;
        public Detail Layer;
        public int Primary;
    }
    public readonly Model Model;
    public int Count {get;private set;}
    internal int EdgePairs {get;private set;}
    readonly Pair[] pairs;
    public SurfaceLayers(Model model) {
        Model=model;
        pairs=new Pair[model.Faces.Length];
        string name=model.Member.Leaf;
        if(model.Rules==null && name!="m17a07d" &&
            (name.Length!=7 || name[6]!='d' || AreaPanel.Id(name.Substring(0,6))==0))return;
        var ids=new Dictionary<V,int>();
        var index=new int[model.Original.Length];
        for(int i=0;i<index.Length;i++) {
            var point=model.Original[i];
            int key;
            if(!ids.TryGetValue(point,out key))ids[point]=key=ids.Count;
            index[i]=key;
        }
        var first=new Dictionary<Tuple<int,int,int>,int>();
        for(int i=0;i<pairs.Length;i++) {
            var t=model.Faces[i];
            int a=index[t.A],b=index[t.B],c=index[t.C];
            if(a==b || b==c || a==c)continue;
            var key=a<b && a<c?Tuple.Create(a,b,c):b<c?Tuple.Create(b,c,a):Tuple.Create(c,a,b);
            int other;
            if(!first.TryGetValue(key,out other)){first[key]=i;continue;}
            var u=model.Faces[other];
            var part=model.Groups[t.Part];var prior=model.Groups[u.Part];
            if(prior.Texture==null || part.Texture==null || prior.Stride<28 || part.Stride<28 || pairs[other]!=null)continue;
            bool paint=part.Name.StartsWith("XfBA",StringComparison.Ordinal);
            if(paint==prior.Name.StartsWith("XfBA",StringComparison.Ordinal))continue;
            var baseFace=paint?u:t;
            var top=paint?t:u;
            int offset=index[top.A]==index[baseFace.A]?0:index[top.B]==index[baseFace.A]?1:2;
            top=new Tri(top[offset],top[(offset+1)%3],top[(offset+2)%3],top.Part);
            Register(paint?other:i,paint?i:other,baseFace,top);
        }
        if(name=="m04a03d" && model.Groups.Length>10)FrostEdges(index);
    }
    void Register(int primary,int overlay,Tri face,Tri top){
        var layer=new Detail(Model.Groups[top.Part].Texture,Attribute(top.A),Attribute(top.B),Attribute(top.C)){Paint=top};
        pairs[primary]=pairs[overlay]=new Pair{Base=face,Paint=top,Layer=layer,Primary=primary};
        Count++;
    }
    // Four ice triangles share an edge but miss the third vertex by
    // less than half a unit after levelling. A depth tie between two
    // opaque passes otherwise produces blue speckles in the editor.
    void FrostEdges(int[] index){
        var m=Model;
        if(m.Groups[0].Texture==null || !m.Groups[0].Name.StartsWith("XfBA",StringComparison.Ordinal))return;
        for(int i=0;i<pairs.Length;i++){
            var top=m.Faces[i];
            if(top.Part!=0 || pairs[i]!=null)continue;
            for(int j=0;j<pairs.Length && pairs[i]==null;j++){
                var face=m.Faces[j];
                if(pairs[j]!=null || (face.Part!=9 && face.Part!=10) || m.Groups[face.Part].Texture==null)continue;
                for(int k=0;k<3;k++){
                    int matches=0,other=-1;
                    for(int q=0;q<3;q++){
                        if(index[face[q]]==index[top[(k+q)%3]])matches++;
                        else other=q;
                    }
                    if(matches!=2 || (m.Original[face[other]]-m.Original[top[(k+other)%3]]).Length>=.5f)continue;
                    Register(j,i,face,new Tri(top[k],top[(k+1)%3],top[(k+2)%3],top.Part));
                    EdgePairs++;break;
                }
            }
        }
    }
    V Attribute(int i) {
        V uv=Model.UV[i];
        uv.Z=Model.Bytes[Model.Offset[i]+27]*(256f/255f);
        return uv;
    }
    public bool Include(int index,V[] points,out Detail detail) {
        var p=pairs[index];
        detail=null;
        if(p==null)return true;
        // When a free edit separates coincident vertices, display both
        // surfaces as stored instead of hiding this discrepancy.
        for(int i=0;i<3;i++){
            int a=p.Base[i],b=p.Paint[i];
            if(!points[a].Equals(points[b]) &&
                (!points[a].Equals(Model.Original[a]) || !points[b].Equals(Model.Original[b])))return true;
        }
        if(index!=p.Primary)return false;
        detail=p.Layer;
        return true;
    }
}
}
