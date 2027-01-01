using System;
using System.Linq;
using System.IO;
using System.Text;
using System.Windows;
using Forms=System.Windows.Forms;

namespace Terrain {
static partial class Output {
    static string PriorActorHash(Source source,int index) {
        return index==2?"cdd94e448a9b0db6f67d8e94d512149895404ae069925071d7d054a3c98fcbc5":
            PriorActors[source.Game.Region=="JPN"?0:1,index];
    }
    // Ordered map payload hashes from the 0.8.1 and 0.8.2 five-room exports.
    // Actor file names alone cannot distinguish a partial installation.
    static readonly string[,] SteppeMaps={
        {"2476b4ce0f13fb006a1f282a75e5fb5d1f411c1a4c4398960858ff15f6a0e26d","4f5a8be2a10f44708096c52cb8284f423b5894dc6d85dd5062e1d57562ccef38"},
        {"02c2d2b650e5ab70f6772c1414b53973489964f0ee8305103051a393ae249033","185cacbd995f4b8ef95a5f34bb813f810f26e70016a95fd770fead2123afb801"}
    };
    static readonly string[,] SteppeBank={
        {"a6fd999bdca4305a06b4b13ec49a58b2ccba2f21419267766b1d66699f69b042",
         "4a330a3b1082b09f166ff89dda137a19d8fabd2ebe26ca9431bbbe9b49f98f9b"},
        {"2d012717123c6fe5c83646f0497e8d92de03f19d66e9f81c60a8966c310f0a3e",
         "dbf50f79bc22a3b4e42324b9f6199d156e27830e60ef560d411d46fe881cfe67"}};
    // The 0.8.3 stage needs five new quest heights. Neither older
    // placement recipe may take ownership of a public ford install.
    static bool FordStage(string sha){
        return sha=="1cb15493176adc666a3c9fda202f71e5b27b10a86d91795a264e0cb42d4b1ac1" ||
               sha=="6623e2e7f3fd2a8dced3caa6a1644f22187c492673ff7d7d6533456060096c62";
    }
    const string FordWarning="Steppe 0.8.3 ford detected. Keep the matching quest files. Steppe081 would put five small monsters back at bridge height. Use the matched ford bundle.";
    static bool KnownSteppe(int row,string bundle){
        return bundle==SteppeMaps[row,0] || bundle==SteppeMaps[row,1] ||
            bundle==SteppeBank[row,0] || bundle==SteppeBank[row,1];
    }
    static string[] SeawayFiles(Source s,string overlay){
        var dir=new DirectoryInfo(overlay);
        Bin.Check(dir.Exists && dir.Parent!=null && dir.Name.Equals("romfs",StringComparison.OrdinalIgnoreCase) &&
            dir.Parent.Name.Equals(s.Game.Title,StringComparison.OrdinalIgnoreCase),
            "Select the romfs folder under "+s.Game.Title+" for "+s.Game.Region+".");
        return new[]{"m04","m04a03","m04a09","quest00","quest01"}.Select(id=>s.StagePrefix+id+".arc")
            .Concat(new[]{"data/em_data.arc"}).ToArray();
    }
    static string ReadOverlay(string parent,string key){
        string path=Path.Combine(parent,key);
        Bin.Check(ResolvePath(path).StartsWith(ResolvePath(parent).TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase),
            "Unexpected path outside the selected overlay.");
        Bin.Check(!Directory.Exists(path),"A directory occupies "+key);
        if(!File.Exists(path))return null;
        long length=new FileInfo(path).Length;
        Bin.Check(length>0 && length<64*1024*1024,"Unrecognized file size for "+key);
        return Bin.Hash(Bin.Read(path,0,length));
    }
    public static bool? MatchSeaway(Source source,string overlay,out string message){
        var targets=SeawayFiles(source,overlay);
        var current=targets.Select(k=>ReadOverlay(overlay,k)).ToArray();
        var names=new[]{"m01","m01a04","m01a06","m01a07","m01a08","m01a09"};
        var existing=names.Select(n=>ReadOverlay(overlay,source.StagePrefix+n+".arc")).ToArray();
        if(FordStage(existing[0])){message=FordWarning;return null;}
        if(current.Take(3).Any(k=>k!=null)){
            message="Frozen Seaway files already exist. Check each file and restore the previous set before switching packs.";
            return null;
        }
        int compatible=0,stock=0;
        for(int i=0;i<3;i++){
            string hash=current[i+3];
            if(hash==PriorActorHash(source,i))compatible++;
            else if(hash==null)stock++;
            else{
                Resource file;
                if(MonsterTables.Open(source,i,out file).Sha==hash)stock++;
            }
        }
        if(stock==3 && existing.All(k=>k==null)){
            message="Stock placements selected. The three actor paths are absent or match the original game.";
            return false;
        }
        int row=source.Game.Region=="JPN"?0:1;
        string bundle=Bin.Hash(Encoding.ASCII.GetBytes(String.Join("\n",existing)));
        if(compatible==3 && KnownSteppe(row,bundle)){
            message="Steppe081 selected. All six Steppe map files and all three actor archives match the reviewed five-room build.";
            return true;
        }
        message="Unknown or mixed overlay. The plan is unchanged. Do not overwrite custom maps, quests or enemy data.";
        return null;
    }
    public static string BackupSeaway(Source source,string overlay,string parent){
        var paths=SeawayFiles(source,overlay);
        foreach(string key in paths)ReadOverlay(overlay,key);
        return BackupFiles(source,"Seaway",paths,overlay,parent);
    }
}

sealed partial class SeawayPanel {
    string ChooseOverlay(){
        using(var dialog=new Forms.FolderBrowserDialog{ShowNewFolderButton=false,
            Description="Select the read-only overlay folder "+source.Game.Title+"\\romfs for "+source.Game.Region+"."}){
            return dialog.ShowDialog()==Forms.DialogResult.OK?dialog.SelectedPath:null;
        }
    }
    void MatchOverlay(){
        string overlay=ChooseOverlay();
        if(overlay==null)return;
        string message;
        bool? mode=Output.MatchSeaway(source,overlay,out message);
        if(mode.HasValue && Plan.KeepSteppe!=mode.Value){
            Check("Companion",mode.Value);Modify("Companion");
        }
        Label("Status",message);
        MessageBox.Show(Window,message+"\n\n"+source.Game.Region+" only. No files were changed. Back up the six target paths before installation.",
            "Overlay check",MessageBoxButton.OK,mode.HasValue?MessageBoxImage.Information:MessageBoxImage.Warning);
    }
    void BackUpOverlay(){
        string overlay=ChooseOverlay();
        if(overlay==null)return;
        using(var dialog=new Forms.FolderBrowserDialog{Description="Choose a separate backup folder outside the game."}){
            if(dialog.ShowDialog()!=Forms.DialogResult.OK)return;
            library.Protect(dialog.SelectedPath);
            string folder=Output.BackupSeaway(source,overlay,dialog.SelectedPath);
            Label("Status","Verified backup   /   "+folder);
            MessageBox.Show(Window,"Recorded all six paths and verified the copied files.\n\n"+folder,"Frozen Seaway backup");
        }
    }
}
}
