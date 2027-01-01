using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;
using System.Windows;

namespace Terrain {
// Export one selected, saved design from private originals using the desktop's
// normal export methods. This host has no installation entry point.
sealed class PlanExport : IProgress<string> {
    public void Report(string message) { Console.WriteLine(message); }
    [STAThread] static int Main(string[] args) {
        try {
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            new Application();
            Bin.Check(args.Length==4,"Usage: TerrainEditor.Tests.exe PLAN OUTPUT JPN|USA|EUR|all Azahar|Luma3DS|both");
            var all=args[2]=="all";
            var profile=Profile.All.FirstOrDefault(p=>p.Region==args[2] || all);
            Bin.Check(profile!=null,"Choose one region or all.");
            Bin.Check(new[]{"Azahar","Luma3DS","both"}.Contains(args[3]),"Choose Azahar, Luma3DS or both.");
            var source=Source.Default(profile);
            var library=new SourceLibrary();
            library.Remember(source);
            string dest=Path.GetFullPath(args[1]);
            Bin.Check(!Directory.Exists(dest) && !File.Exists(dest),"Choose a fresh private output folder.");
            foreach(var p in all?Profile.All:new[]{profile}) {
                var selected=library.Resolve(p);
                Bin.Check(selected.Verified,"Confirm original update for "+p.Region);
                library.Remember(selected);
            }
            library.Protect(dest);
            string ext=Path.GetExtension(args[0]);
            Bin.Check(new[]{".terrain",".mhfield",".mhice",".mhset"}.Contains(ext),"Unsupported project type.");
            var log=new PlanExport();
            foreach(bool luma in new[]{false,true}.Where(v=>args[3]=="both" || v==(args[3]=="Luma3DS"))) {
                string path;
                if(ext==".mhfield") {
                    path=Output.Fields(source,library,FieldProject.Read(args[0]),dest,all,luma,log);
                } else if(ext==".mhice") {
                    path=Output.Seaway(source,library,SeawayPlan.Read(args[0]),dest,luma,all,log);
                } else if(ext==".mhset") {
                    var plan=AreaPlan.Read(args[0]);
                    path=new Output.AreaSession(source,library,plan,dest,all,log).Export(plan,luma,true);
                } else {
                    var scene=Project.Read(args[0]).Open(source);
                    path=all?Output.AllRegions(scene,library,dest,luma,log):Output.Patch(scene,dest,luma);
                }
                Console.WriteLine("Reopened and staged "+path);
            }
            return 0;
        } catch(Exception e) { Console.Error.WriteLine(e);return 1; }
    }
}
}
