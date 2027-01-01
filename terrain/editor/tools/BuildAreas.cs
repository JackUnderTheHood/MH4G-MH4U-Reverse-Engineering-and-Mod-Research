using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;
using System.Windows;

namespace Terrain {
// Always call the shipping assembly. This host cannot write to an overlay.
sealed class BuildAreas : IProgress<string> {
    public void Report(string line){Console.WriteLine(DateTime.UtcNow.ToString("HH:mm:ss")+"   "+line);}
    [STAThread] static int Main(string[] args){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            new Application();
            Bin.Check((args.Length==2 || args.Length==3 && (args[1]=="proof" || args[1]=="compare")) && new[]{"all","draft","dunes","mount","proof","compare"}.Contains(args[1]),"Choose an output folder and mode");
            var source=Source.Default(Profile.All[0]);var library=new SourceLibrary();
            string root=Path.GetFullPath(args[0]);string mode=args[1];
            Output.Guard(source,root);
            Bin.Check(source.Verified && source.Game.Region=="JPN","Verified Japanese source required");
            Console.WriteLine("Desktop SHA256  "+Bin.Hash(File.ReadAllBytes(typeof(AreaPlan).Assembly.Location)));
            Bin.Check(!Directory.Exists(root) && !File.Exists(root),"Choose a fresh output folder");
            Directory.CreateDirectory(root);
            if(mode=="proof" || mode=="compare")AreaProof.Create(source,root,args.Length==3?args[2]:null,mode=="compare");
            else{
                var active=new AreaPlan();
                if(mode=="dunes")active.Select(17,18);
                var session=new Output.AreaSession(source,library,active,root,true,new BuildAreas());
                int[][] scopes={new[]{5},AreaCatalog.Stages,new[]{17,18},new[]{2,15},new[]{4}};
                foreach(var scope in scopes){
                    var plan=new AreaPlan();
                    plan.Select(scope);
                    if(mode=="dunes" && plan.SetName()!="Dunes")continue;
                    if((mode=="draft" || mode=="mount") && plan.SetName()!="Mount" && plan.SetName()!="Combined")continue;
                    foreach(bool prior in new[]{true,false}){
                        plan.KeepSteppe=prior;plan.KeepIce=prior && !scope.Contains(4) && !scope.Contains(5);
                        foreach(bool luma in new[]{false,true}){
                            if(mode=="draft" && luma)continue;
                            string path=session.Export(plan,luma,true);
                            var read=AreaPlan.Read(Path.Combine(path,"Terrain.mhset"));
                            Bin.Check(read.Digest()==plan.Digest() && Directory.GetFiles(path,"*.zip").Length==3,"Incomplete pack");
                            Console.WriteLine("Checked "+path);
                        }
                    }
                }
            }
            return 0;
        }catch(Exception e){Console.WriteLine(e.ToString());return 1;}
    }
}
}
