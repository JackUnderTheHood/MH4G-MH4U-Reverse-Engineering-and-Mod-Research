using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class AreaFit {
    internal GatherSite[] Items;
    internal readonly Dictionary<GatherSite,V> Witnesses=new Dictionary<GatherSite,V>();
    internal AreaSurface Final;
    AreaSurface Upper;
    // Separate the primary bed from secondary approaches, auxiliary faces
    // and high isolated shelves. Re-intersect the final mesh after the cut.
    internal void BuildSupports(){
        var g=Physical["g00"];
        var baseSet=new HashSet<int>(Floor.SourceFaces);
        var slots=new HashSet<int>(Floor.SourceFaces.Select(i=>FieldLayout.Slot(Ground,i)));
        Final=new AreaSurface(g,i=>Jump==null?baseSet.Contains(i):
            (slots.Contains(FieldLayout.Slot(g,i)) || (g.Kind(i)==4 && (Number!=6 || Zone(g,i)==1))));
        if(!Dunes && Stage!=4 && (Number==9 || Number==4)){
            Upper=new AreaSurface(Ground,i=>{
                int j=FieldLayout.Slot(Ground,i);
                if(Number==9)return j==(Stage==15?4:2);
                return new[]{2,3,4,8,9,11,12,14,16,17,29,32,33}.Contains(j);
            });
        }
    }
    internal float FinalY(V p,float hint){
        if(Jump==null)return hint;
        V q=p;q.Y=hint;
        var hit=Final.At(q);
        Bin.Check(hit.Outside<=.05f || Floor.At(p).Outside>0,"Lost support on "+Name);
        return hit.Y;
    }
    bool TrySeat(GatherSite row,V point,AreaSurface surface,out float before,out float after){
        V w;
        int i=surface.Support(point,row.HalfHeight,out w);
        before=after=0;
        if(i<0)return false;
        Tri f=surface.Faces[i];
        before=f.Y(surface.Original,w);
        after=f.Y(surface.Points,w);
        if(surface==Floor)after=FinalY(point,after);
        return row.InRange(new V(point.X,before,point.Z),true);
    }
    static IEnumerable<V> Probes(GatherSite row){
        yield return row.Original;
        for(int j=1;j<=12;j++){
            float radius=(j/12f)*row.Radius*.985f;
            int count=j*8;
            for(int i=0;i<count;i++){
                double angle=2*Math.PI*i/count;
                yield return row.Original+new V((float)Math.Cos(angle)*radius,0,(float)Math.Sin(angle)*radius);
            }
        }
    }
    internal void Gather(){
        string file=AreaCatalog.Name(Stage,0)+"d";
        Items=FieldGathering.Decode(file,World.Shared.Raw(ItemSet)).Where(q=>q.Room==Number).ToArray();
        foreach(var row in Items){
            if(Stage==5){MountGather(row);continue;}
            foreach(var point in Probes(row)){
                float a,b;
                bool active=TrySeat(row,point,Floor,out a,out b);
                if(!active && (Upper==null || !TrySeat(row,point,Upper,out a,out b)))continue;
                row.Before=a;row.After=b;
                row.Basis=active?"Ground":"Upper shelf";
                if(!point.Equals(row.Original))row.Basis+=" edge";
                row.Position.Y+=RoundShift(b-a);
                float offset=Number==10?ValleyDelta(point):0;
                // F2 is the low ore, distinct from the Powderstone site.
                // Follow the original wall height, then inset the interaction
                // volume. The bed directly below the new center is checked too.
                bool mine=Code==1509 && row.Label=="F2";
                if(mine){
                    Bin.Check(active && point.Equals(row.Original) &&
                        (point-new V(5526.792f,8.158f,424.510f)).Length<.002f &&
                        row.Radius==200 && row.HalfHeight==94,"Unexpected east ore position");
                    offset=-36;
                }
                row.Position.X+=offset;
                V q=new V(point.X+offset,b,point.Z);
                Bin.Check(row.InRange(q,false) && Math.Abs((b-row.Position.Y)-(a-row.Original.Y))<.003,
                    "Item range lost at "+Name+" "+row.Label);
                if(mine){
                    var hit=Final.At(q);
                    q.Y=hit.Y;
                    Bin.Check(hit.Outside==0 && row.InRange(q,false),"East ore lost its ground witness");
                }
                Witnesses.Add(row,q);
                break;
            }
            Bin.Check(Witnesses.ContainsKey(row),"Unresolved gathering point "+Name+" "+row.Label+" at "+row.Original);
        }
    }
    internal void MergeSites(byte[] bytes){
        foreach(var site in Items){
            Bin.Check(V.Read(bytes,site.Offset-4).Equals(site.Original),"Overlapping IPS writes");
            if(site.Original.X!=site.Position.X){
                Bin.Check(Number==10 || (Code==1509 && site.Label=="F2" &&
                    site.Position.X==site.Original.X-36),"Unexpected horizontal item edit");
                Bin.Set(bytes,site.Offset-4,site.Position.X);
            }
            if(site.Original.Z!=site.Position.Z){
                Bin.Check(Stage==5 && Math.Abs(site.Position.Z-site.Original.Z)<1650,"Unexpected item depth change");
                Bin.Set(bytes,site.Offset+4,site.Position.Z);
            }
            if(site.Original.Y!=site.Position.Y)Bin.Set(bytes,site.Offset,site.Position.Y);
        }
    }
}
}
