using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;
using System.Windows;

namespace Terrain {
// Use the exact desktop export path. The host cannot write to an overlay.
sealed class BuildSeaway : IProgress<string> {
    public void Report(string line){Console.WriteLine(line);}
    [STAThread] static int Main(string[] args){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            new Application();
            Bin.Check(args.Length==2 && new[]{"all","draft","art"}.Contains(args[1]),"Choose an output folder and mode");
            var source=Source.Default(Profile.All[0]);var library=new SourceLibrary();
            string root=Path.GetFullPath(args[0]);
            Output.Guard(source,root);
            Bin.Check(source.Verified && source.Game.Region=="JPN","Verified Japanese source required");
            Console.WriteLine("Desktop SHA256  "+Bin.Hash(File.ReadAllBytes(typeof(SeawayPlan).Assembly.Location)));
            if(args[1]!="art"){
                Bin.Check(!Directory.Exists(root) && !File.Exists(root),"Choose a fresh output folder");
                Directory.CreateDirectory(root);
                foreach(bool target in new[]{false,true})foreach(bool prior in new[]{true,false}){
                    if(args[1]=="draft" && (target || !prior))continue;
                    var plan=new SeawayPlan{KeepSteppe=prior};
                    string path=Output.Seaway(source,library,plan,root,target,true,new BuildSeaway());
                    RequirePlan(path,plan);
                    Console.WriteLine("Checked "+path);
                }
            }
            if(args[1]!="draft")SeawaySheets.Create(source,root);
            return 0;
        }catch(Exception e){Console.WriteLine(e);return 1;}
    }
    static void RequirePlan(string path,SeawayPlan original){
        var plan=SeawayPlan.Read(Path.Combine(path,"Seaway.mhice"));
        Bin.Check(plan.Digest()==original.Digest() && Directory.GetFiles(path,"*.zip").Length==3,"Incomplete regional export");
    }
}
}
