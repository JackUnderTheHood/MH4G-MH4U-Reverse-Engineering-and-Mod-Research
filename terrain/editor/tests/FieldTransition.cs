using System;
using System.IO;
using System.Linq;

namespace Terrain {
    // The fixture can only live beside the host in a new project-local folder.
    static class FieldTransition {
        [STAThread]
        public static void Main() {
            string root=AppDomain.CurrentDomain.BaseDirectory;
            var src=Source.Default(Profile.All.Single(p=>p.Region=="JPN"));
            var overlay=Path.Combine(root,"fixture",src.Game.Title,"romfs");
            var plan=Output.MatchAreas(src,new AreaPlan{KeepSteppe=false},overlay);
            if(plan.BaseName()!="Steppe081" || Output.AreaPaths(src,plan).Length!=38)
                throw new InvalidDataException("Combined package recognition failed.");
            Console.WriteLine("PASS   Detected Steppe081 with 38 destination paths");
            string parent=Path.Combine(root,"JPN-Terrain-set-overlay-backup");
            if(!Directory.Exists(parent)){
                if(Output.BackupAreas(src,plan,overlay,root)!=parent)
                    throw new InvalidDataException("Unexpected backup folder.");
                Console.WriteLine("PASS   Built a backup through the desktop assembly");
            }
        }
    }
}
