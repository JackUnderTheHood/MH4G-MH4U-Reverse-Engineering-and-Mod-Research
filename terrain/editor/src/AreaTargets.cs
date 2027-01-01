using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// Paired Hollows or Dunes can use one area directory, or two distinct
// directories with the same position array. Coordinates outside the
// selection are implicit requests for the original value.
static class AreaTargets {
    sealed class Row {
        public int Stage,Area,Header,Entry,Count,First;
        public int Key {get{return Stage*100+Area;}}
    }
    static List<Row> Rows(byte[] d){
        var list=new List<Row>();
        if(Bin.I(d,0x48)==0)return list;
        for(int p=Bin.I(d,0x48);p<d.Length;p+=8){
            if(d[p]==255)return list;
            int i=Bin.I(d,p+4);
            if(i==0)continue;
            for(;i+16<=d.Length && d[i]!=255;i+=16){
                var r=new Row{Stage=d[p],Area=d[i],Header=p,Entry=i,Count=d[i+1],First=Bin.I(d,i+4)};
                Bin.Check(r.Count==0 || (r.First>=0xa0 && r.First+12*r.Count<=d.Length),"Invalid EMD coordinates");
                list.Add(r);
            }
            Bin.Check(i<d.Length && d[i]==255,"Invalid EMD room terminator");
        }
        throw new System.IO.InvalidDataException("Invalid EMD stage terminator");
    }
    static int Clone(ref byte[] data,int start,int count){
        int pos=data.Length;
        Bin.Check(pos%4==0 && count%4==0 && count>0 && start>=0xa0 && start+count<=pos,"Invalid EMD span");
        Array.Resize(ref data,pos+count);Buffer.BlockCopy(data,start,data,pos,count);
        return pos;
    }
    internal static byte[] Encode(byte[] original,IEnumerable<MonsterPoint> selected,out int relocated){
        var edits=selected.Where(p=>p.Changed).ToDictionary(p=>(100*p.Record.Stage+p.Record.Area)*256+p.Record.Index);
        var d=(byte[])original.Clone();
        var source=Rows(original);
        var targets=new Dictionary<int,V>();
        var relocate=new HashSet<int>();
        foreach(var row in source)for(int k=0;k<row.Count;k++){
            int key=row.Key*256+k,offset=row.First+12*k;
            MonsterPoint edit;
            V before=V.Read(original,offset);
            targets.Add(key,before);
            if(!edits.TryGetValue(key,out edit))continue;
            var r=edit.Record;
            Bin.Check(r.Target && r.Offset==offset && before.Equals(r.Point) &&
                r.StageRecord==row.Header && r.AreaRecord==row.Entry,"Unexpected EMD reference");
            targets[key]=edit.Result;
        }
        Bin.Check(edits.Keys.All(targets.ContainsKey),"Unknown EMD slot");
        foreach(var alias in source.Where(r=>r.Count>0).GroupBy(r=>r.First).Where(g=>g.Count()>1)){
            if(!alias.Any(r=>Enumerable.Range(0,r.Count).Any(k=>edits.ContainsKey(r.Key*256+k))))continue;
            var pair=alias.OrderBy(r=>r.Stage).ToArray();
            var a=pair[0];var b=pair[1];
            Bin.Check(pair.Length==2 && ((a.Stage==2 && b.Stage==15) || (a.Stage==17 && b.Stage==18)) && a.Area==b.Area && a.Count==b.Count,
                "Unrecognized map sharing in EMD");
            if(!Enumerable.Range(0,a.Count).Any(k=>!targets[a.Key*256+k].Equals(targets[b.Key*256+k])))continue;
            relocate.Add(Enumerable.Range(0,b.Count).Any(k=>edits.ContainsKey(b.Key*256+k))?b.Key:a.Key);
        }
        foreach(var world in source.Where(r=>relocate.Contains(r.Key)).GroupBy(r=>r.Header)){
            int first=Bin.I(original,world.Key+4);
            int at=source.Where(r=>r.Header==world.Key).Max(r=>r.Entry)+16;
            Bin.Check(original[at]==255 && Bin.I(original,at+4)==0 && Bin.I(original,at+12)==0,
                "Unexpected EMD end marker");
            int dest=first;
            if(source.Any(r=>r.Header!=world.Key && r.Entry==first)){
                dest=Clone(ref d,first,at+16-first);Bin.Set(d,world.Key+4,dest);
            }
            foreach(var row in world){
                int privateData=Clone(ref d,row.First,row.Count*12);
                Bin.Set(d,dest+row.Entry-first+4,privateData);
            }
        }
        var result=Rows(d);
        Bin.Check(result.Count==source.Count,"EMD directory count changed");
        foreach(var row in result)for(int k=0;k<row.Count;k++){
            MonsterPoint edit;
            if(!edits.TryGetValue(row.Key*256+k,out edit))continue;
            int at=row.First+12*k;
            var e=edit.Record;
            if(e.Stage==5)AreaFit.WriteMountDepth(d,at,edit);
            if(edit.Method=="Follow shelf"){
                Bin.Check((e.Stage==17 || e.Stage==18) && e.Area==10 && edit.Result.Y==e.Point.Y &&
                    Math.Abs(edit.Result.X-e.Point.X)<1650,"Unexpected shelf position");
                Bin.Set(d,at,edit.Result.X);
            }
            if(e.CaveWallTarget){
                Bin.Check(edit.Method=="Follow wall foot" && e.Point.Equals(new V(-512,2618,-3080)) &&
                    edit.Result.X==e.Point.X && edit.Result.Z==e.Point.Z+8 && edit.NewShell.HasValue &&
                    edit.Result.Y==Math.Max(edit.NewY,edit.NewShell.Value),"Unexpected wall foot shift");
                Bin.Set(d,at+8,edit.Result.Z);
            }
            if(edit.Method=="Wall translation"){
                Bin.Check(e.Stage==1 && e.Wall && (e.Point+Output.RestShift).Equals(edit.Result),"Unexpected wall shift");
                Bin.Set(d,at+8,edit.Result.Z);
            }
            Bin.Set(d,at+4,edit.Result.Y);
        }
        foreach(var row in result)for(int k=0;k<row.Count;k++)
            Bin.Check(V.Read(d,row.First+k*12).Equals(targets[row.Key*256+k]),"EMD edit spilled into another map");
        relocated=relocate.Count;
        return d;
    }
}
}
