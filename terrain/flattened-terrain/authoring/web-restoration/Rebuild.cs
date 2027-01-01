using System;
using System.IO;
using System.Linq;
namespace Terrain {
    static class Rebuild {
        [STAThread] static int Main(string[] args) {
            try {
                var plan=AreaPlan.Read("exports/Areas-v0.12.2/Combined/Azahar-Steppe081/Terrain.mhset");
                if(!plan.KeepSteppe || plan.KeepIce || plan.Selected().Length!=32 || plan.Digest()!="f3ca8927ce6f66909268211e5349013c50120c9d818c8b3edfa541aa735bcce5")
                    throw new InvalidDataException("Unexpected predecessor recipe.");
                plan.Choice(205).Include=false;
                plan.Choice(1505).Include=false;
                if(plan.Selected().Length!=30)throw new InvalidDataException("Room count.");
                if(Directory.Exists(args[0]))throw new InvalidDataException("Use a fresh staging directory.");
                var source=Source.Default(Profile.All[0]);
                var session=new Output.AreaSession(source,new SourceLibrary(),plan,args[0],true);
                Console.WriteLine(session.Export(plan,false));
                return 0;
            } catch(Exception e) {Console.Error.WriteLine(e.ToString());return 1;}
        }
    }
}
