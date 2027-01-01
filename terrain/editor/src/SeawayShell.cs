using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class SeawayRoom {
    // One coarse triangle can span several different grades on a ledge
    // return. Minimise the vertical residual over its footprint, retaining
    // the original triangulation and the first fit at every attachment.
    void FitShell(){
        var shell=World.Shell;
        int count=shell.Points.Length;
        var joins=new HashSet<V>(Model.Original);
        foreach(var key in new[]{"g00","w00","w00-shell","cam"})
            joins.UnionWith(World.Layers[key].Original);
        var locked=shell.Original.Select(joins.Contains).ToArray();
        foreach(var f in shell.Faces){
            V w;
            if(Gates.Any(g=>g.Arrival && f.Project(shell.Original,g.Position,out w)) ||
               Paths.Values.Any(path=>f.Project(shell.Original,path.Threshold,out w)))
                for(int i=0;i<3;i++)locked[f[i]]=true;
        }

        // Integrate the normal equations at the centres of sixteen equal
        // subtriangles. Resolve overlapping decks in the original geometry.
        const int divisions=4;
        var matrix=new double[count,count];
        var rhs=new double[count];
        foreach(var f in shell.Faces){
            if(locked[f.A] && locked[f.B] && locked[f.C])continue;
            double scale=Math.Abs(f.Cross(shell.Original).Y)/(200000.0*divisions*divisions);
            for(int a=0;a<divisions;a++)for(int b=0;b<divisions-a;b++)
                for(int half=1;half<=(a+b==divisions-1?1:2);half++){
                    double x=(a+half/3.0)/divisions,z=(b+half/3.0)/divisions;
                    double[] w={x,z,1-x-z};
                    V p=shell.Original[f.A]*(float)x+shell.Original[f.B]*(float)z+
                        shell.Original[f.C]*(float)w[2];
                    V q;
                    int face=Floor.Support(p,25000,out q);
                    if(face<0)continue;
                    double height=Floor.Faces[face].Y(Floor.Points,q);
                    for(int i=0;i<3;i++){
                        rhs[f[i]]+=height*w[i]*scale;
                        for(int j=0;j<3;j++)matrix[f[i],f[j]]+=w[i]*w[j]*scale;
                    }
                }
        }

        // Leave unsupported corners at their original fit. Bound changes
        // to the local grade so a wide face cannot create a new trough.
        const double anchor=.25;
        double[] y=shell.Points.Select(p=>(double)p.Y).ToArray();
        for(int pass=0;pass<40;pass++){
            double largest=0;
            for(int i=0;i<count;i++){
                if(locked[i] || matrix[i,i]==0)continue;
                double start=shell.Points[i].Y,h=rhs[i]+start*anchor;
                for(int j=0;j<count;j++)if(j!=i)h-=matrix[i,j]*y[j];
                h/=matrix[i,i]+anchor;
                h=Math.Max(Datum,Math.Min(Datum+234,Math.Max(start-70,Math.Min(start+70,h))));
                largest=Math.Max(largest,Math.Abs(h-y[i]));y[i]=h;
            }
            if(largest<.00001)break;
        }
        for(int i=0;i<count;i++){
            if(Math.Abs(y[i]-shell.Points[i].Y)<.01)continue;
            shell.Points[i].Y=(float)y[i];
            shellTies[shell.Original[i]]=(float)y[i];
        }
    }
}
}
