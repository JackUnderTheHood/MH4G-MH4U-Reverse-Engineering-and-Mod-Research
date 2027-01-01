using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class LevelDesign {
    // A single coarse face can span the old bowl and the new clearing.
    // Insert a short contour just outside the primary lip, on the original
    // coarse plane. The inner fragments then keep their original heights
    // everywhere over the nest. Only the outer fragments change grade.
    static Collision JoinNest(Collision stock,Collision edited){
        var fit=new StepSbc(edited,new int[0]);
        Bin.Check(fit.Part==0 && fit.VertexStart==0 && fit.VertexCount==492 &&
            fit.FaceCount==713 && fit.LinkCount==711,"Unexpected nest support");
        var cuts=new Dictionary<int,int>();
        Action<int,int,float> cut=(x,y,w)=>{
            Bin.Check(!stock.Points[x].Equals(stock.Original[x]) && stock.Points[y].Equals(stock.Original[y]),
                "Unexpected support edge");
            int k=fit.Add(stock.Original[x]*(1-w)+stock.Original[y]*w);
            cuts.Add(1024*x+y,k);cuts.Add(1024*y+x,k);
        };
        cut(328,327,.47f);cut(328,329,.52f);cut(328,412,.52f);
        cut(328,222,.51f);cut(328,395,.68f);
        cut(263,264,.535f);cut(263,265,.90f);cut(263,331,.49f);
        cut(223,222,.56f);cut(223,224,.605f);cut(223,278,.95f);cut(223,279,.95f);
        cut(416,222,.51f);cut(399,408,.98f);cut(399,233,.98f);
        var uses=new Dictionary<int,int>();
        for(int i=0;i<fit.FaceCount;i++){
            var t=fit.Faces[i];
            for(int j=0;j<3;j++){
                int a=t[j],b=t[(j+1)%3],c=t[(j+2)%3],u,v;
                if(!cuts.TryGetValue(1024*a+b,out u))continue;
                if(cuts.ContainsKey(1024*b+c))continue;
                Bin.Check(fit.Slots[i]==2,"Unexpected material across join");
                uses[u]=uses.ContainsKey(u)?uses[u]+1:1;
                fit.Replace(new[]{i});
                if(cuts.TryGetValue(1024*a+c,out v)){
                    uses[v]=uses.ContainsKey(v)?uses[v]+1:1;
                    fit.Face(a,u,v,2);fit.Face(u,b,c,2);fit.Face(u,c,v,2);
                }else{
                    fit.Face(a,u,c,2);fit.Face(u,b,c,2);
                }
                break;
            }
        }
        Bin.Check(uses.Count==15 && uses.All(p=>p.Value==(p.Key==cuts[263*1024+331]?1:2)),
            "Incomplete support contour");
        var points=fit.Points.ToArray();
        foreach(int i in fit.NewFaces)
            Bin.Check(fit.Faces[i].Cross(points).Unit.Y>.5f,"Unexpected support slope "+i);
        return Collision.InspectField(fit.Write(),edited.Member);
    }
}
}
