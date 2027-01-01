using System;
using System.Linq;

namespace Terrain {
static partial class Tests {
    // Run the whole height slider, including disabled jump variants. The
    // wall target and both banks must track the chosen grade on re-export.
    static void TestHollowContacts(Source source){
        Resource resource;
        var arc=MonsterTables.Open(source,2,out resource);
        var cave=MonsterTables.Read(arc,2,2);
        var volcano=MonsterTables.Read(arc,2,15);
        var wall=cave.Where(r=>r.CaveWallTarget).ToArray();
        Require(wall.Length==3 && !volcano.Any(r=>r.CaveWallTarget),"wall slot selection");
        int cases=0;
        for(int trim=-100;trim<=100;trim+=25){
            foreach(int code in new[]{201,207,208,1508,1509,1702,1802}){
                foreach(bool step in code==201?new[]{true,false}:new[]{false}){
                    var a=new AreaFit(source,code,trim,step);
                    a.BakeCollision();a.BuildSupports();a.Gather();
                    if(code==208){
                        foreach(var r in wall){
                            var t=a.Place(r);
                            Require(t.Result.X==-512 && t.Result.Z==-3072 && t.NewShell.HasValue &&
                                !t.ReviewGround && !t.Review && Math.Abs(t.Result.Y-t.NewY)<2 &&
                                Math.Abs(t.Result.Y-t.NewShell.Value)<2,"wall seat at "+trim);
                            int ignoredCount;
                            var bytes=AreaTargets.Encode(arc.Raw(r.File),new[]{t},out ignoredCount);
                            Require(bytes.Length>=arc.Raw(r.File).Length,"wall-only export");
                        }
                    }else if(code==207 || code==1508 || code==1702 || code==1802){
                        var records=MonsterTables.Read(arc,2,code/100).Where(r=>r.Area==code%100 && (
                            code==207?(r.Species==20 || r.Species==90) && r.Index==8:
                            code==1508?(r.Species==40 || r.Species==41 || r.Species==115) && (r.Index==10 || r.Index==15):
                            (r.Species==107 || r.Species==108) && r.Index==6)).ToArray();
                        Require(records.Length==(code==1508?6:2),"secondary contact family");
                        foreach(var r in records){
                            var t=a.Place(r);
                            double desired=code==1508?99:0;
                            Require(t.NewShell.HasValue && Math.Abs(t.NewShell.Value-t.NewY-desired)<25 &&
                                t.Result.X==r.Point.X && t.Result.Z==r.Point.Z,"actor sheet "+code+" at "+trim+
                                " shell "+t.NewShell+" primary "+t.NewY);
                        }
                    }else{
                        if(code==1509){
                            var site=a.Items.Single(t=>t.Label=="F2");
                            Require(site.Original.X-site.Position.X==36 && site.Original.Z==site.Position.Z &&
                                site.InRange(a.Witnesses[site],false) &&
                                a.Items.Where(q=>q!=site).All(q=>q.Position.X==q.Original.X),"east ore isolation");
                        }
                        var records=code==201?cave.Where(t=>t.Area==1 && (t.Species==9 || t.Species==10) &&
                            (t.Index==0 || t.Index==2) || t.Area==1 && t.Species==20 && t.Index==5):volcano.Where(t=>t.Area==9 &&
                            ((t.Species==12 && t.Index==1) || (t.Species==42 && t.Index==6) ||
                             (t.Species==19 && t.Index==4) || (t.Species==14 && t.Index==6)));
                        Require(records.Count()==(code==201?5:4),"actor bank samples");
                        foreach(var r in records){
                            var t=a.Place(r);
                            Require(t.NewShell.HasValue && Math.Abs(t.NewShell.Value-t.NewY)<22 &&
                                t.Result.X==r.Point.X && t.Result.Z==r.Point.Z,"support at "+code+" trim "+trim);
                        }
                    }
                    cases++;
                }
            }
        }
        Require(cases==72,"height and jump coverage");
        Console.WriteLine("PASS   Field contact controls   "+cases+" grades and jump variants");
    }
}
}
