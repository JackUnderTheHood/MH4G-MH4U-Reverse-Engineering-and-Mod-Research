using System;
using System.IO;
using System.Linq;
using System.Windows;

namespace Terrain {
static partial class Output {
    // Ordered checksums of the three 0.9.0 map files followed by the three
    // actor archives. Partial matches are not safe companion baselines.
    static readonly string[,] IceFiles={
        {"cdaa7fac01fe37808b82b11e402d99c71471a77bf231ff99aebd07be10f7e291",
         "f5f7c3a971031a84d4eac46247ccf74d16312e1cae43cbbb7a5e4320ed3ba0f9"},
        {"d27cd4ad2b7fc75135b1504737fc9fa903c63e6e784ea27b33da34083023a302",
         "ef655ecc9dfe2f8178c7e7142090b80884ff52cd528f37df49872ce968343e31"}};
    // Only accept an entire known package, including all three actor
    // archives. These digests use the ordinal order of relative RomFS paths.
    static readonly string[,] Combined100={
        {"793275663a10871a419fd3769512216e169d1493b47db0e4528f9ce1e4554b8a",
         "98d0f07286d8cfd8e42089f04d03adbfc486787dc560db74f94df8bf4a665af1"},
        {"364229f2d8e6c38751ba60567ce53b6ab83146e25f85274104f2e647c0693e1a",
         "6dcb2a7c7b30950c0c817ddf921dcfc84922b81e36e8341a65ca531aacae4071"}};
    static readonly string[,] Combined101={
        {"991b4a46506b23f3fc0b28d386595da55456e22e07e508cca08aeb313485cce4",
         "9ca54d63712404f9e16e9c94d8285e6cd991cf2c7e4950628f89ec7094a02ae7"},
        {"52103532208fade65a9d4d118eacbf0d3840a5d0a940f6e1d64f260cb43b6781",
         "362b8e1a78e53e3c7cc7051acf4dcca5519c69b5f42a4f387779e1ff333376af"}};
    static readonly string[,] Combined102={
        {"5a5000f1ecdbbf7d9be5441aa6a9f506778706dccf40a1b6ed6ff4e26d792b08",
         "0c3b49951a4dbfbad2def6398cad5dec2e46ddd9bf067c8114f6fac34c15c180"},
        {"35efc20ec17678b86e4095f3fac4f82c607cb2c3d286a772b80deae436bca367",
         "853fce0e86eb7027fb893bd038f2a4fc7456fc8c3756ce07f9d65aca91cb4c41"}};
    static readonly string[,] Combined103={
        {"f0ba0e23bdca6d1ee4731399d4b126449f113c195c9f2be6fcb916777eee3ea6",
         "a66e6386aea17e96b039b6afb841a1fb062a9a007f112ecbfeec8e169754ba82"},
        {"72dc86798bb4b890b96565aa84ee6b56914f20d750450ef8594b986f56409896",
         "f9cedefa64334eb2b19a59c8cc7fe279dc5a989dec869c0cbbb288e0df42e8bb"}};
    static readonly string[,] Combined110={
        {"384d7facb46e5437f87b59cb41d8ccf2fe765a9299e13fc2e4f42aae0ca3ef55",
         "5e85dbd141e760b5fd2c10572728ea89cbd9b55e98ef10ccf8f369535b8eb14f"},
        {"04868bb438723fa8e8b2f15692b19482b086c11c143b754e8911cbf110a49bde",
         "884a47d4576b7fed44aff26c684ffd43e594202d0f2654f666deb953e528c68f"}};
    static readonly string[,] Mount110={
        {"30c180161a9bfef2b443a835c077d209b2cc7f37183c615e49b2715375daa77d",
         "ad9f82885ec17e3cc03c38c03c313839133c0d009e4ccd4e7df19eccfde1db37"},
        {"b601c00a6b908a78b89168c28873312103e3e96889fa66b6ced31b7657e4cc9f",
         "9e5930e0a68c0f985af9a23bd24bf8ad963bd2d658a7d32b15bf4226d36241ff"}};
    static readonly string[,] Mount111={
        {"5c82027b03c373f10d9ab2bfb2358818d120d21c01259537a89d459970ab02f2",
         "4838a6a378d6280465ed439b5e8d1d6421d49f21582bb77ce443a7e0fc4b71d8"},
        {"5e4534ed19415d2ca91d97c44e2fcacc0f4abc85cea9c1cbcf21b38e8911f6ad",
         "e51a2838abdd11c38c58db3a4b27ac269f9a62e5eead36897ab9cf753eca21b3"}};
    static readonly string[,] Combined111={
        {"3716c042f5caf3c046c003ed3d346cec4df1d11671415e1c547073a9cbe02058",
         "5938e002e20f3267662a6882bbeada6720d2ff9c6963a3d2c4d3837ad3e9fd0f"},
        {"7c336cbd0558471292eefec603526f38dc88f26d69bbb68ab8b64867864a9fbb",
         "1ba8c3aeeec4a1d25ed9591ab1d2d35c5eb9113d3a63f7fa2d10d1630892f126"}};
    static readonly string[,] Mount121={
        {"93c36fef95e9eb2afe58afdafcd534fc12315999edaa09c85af46b7c32d55cde",
         "45b3d2309f8eb0d5591f9bfff77d2be313d3fd24543a0c839914652b5ae728aa"},
        {"ebce1b933bb53fbead727677b0a50a49e160a5bf5eb57d6b56aee0d3d0bef766",
         "87b37c4337501d25c94d65ad0a97dee0fa713c5cfed5d7ac02f8602206b8353b"}};
    static readonly string[,] Combined121={
        {"10935f1cc6cf5e79326ab4e483903adfe42b76575ec645834f95c791d0ff54f7",
         "67d53903080a83ede549af7d95254c196a5c329e8bf3400645c2fc580e861195"},
        {"67e83cb30cec875626d277314c14ac73b2aec308a0ab1bfc9104c3a21e9fcce3",
         "d0a6c6f56a695ffa84e4d29a5dc3fc3da58a9262373785f3ecd5277ddfaaa712"}};
    static readonly string[,] Mount122={
        {"b69e8005441b79cf7347645a01adf205873b081da0c4a18fdf1357a3417a195b",
         "1313a6683a244a70212f16f74e79fb7c6383c81fb80cace88716bfec38b95356"},
        {"f13dc5230b5bdace6b072525fb22d0ab89a995e246f1a26c82e5821ffabed4af",
         "78e7aa4b4efd1a91f3992004d0fc5cf0c093f8e393a6d88f28249328e13adce6"}};
    static readonly string[,] Combined122={
        {"b45cd0581682468665e910864f72be76c519454df27048747e1d8744b0879c06",
         "96064e7f6a1bcb59e33bc9ecbfa9bcc9624db7da6db3971799d1642daff124a1"},
        {"a20cf963fb225fc793e58d8abeaf41d7b27851c8fd8c183220d7a9dc7b1ce26e",
         "0a82b9fe06e853abbbde470fc0d3ab39de50bff5bcf17bf7d8f6a2d61c05676c"}};
    internal static string[] AreaPaths(Source s,AreaPlan plan){
        plan.Validate();
        var codes=plan.Selected();
        Bin.Check(codes.Length>0,"Choose the rooms to back up");
        var light=LightOptions.Read(plan.Choice(1506).Light);
        var maps=codes.Where(k=>k!=1506 || light.Enabled && light.Strength>0)
            .SelectMany(k=>k==1506?new[]{k}:new[]{k/100*100,k}).Distinct()
            .Select(k=>s.StagePrefix+AreaCatalog.Name(k/100,k%100)+".arc").ToArray();
        Bin.Check(maps.Length>0,"Enable lighting for Volcanic 06 or select another room.");
        if(codes.Length==1 && codes[0]==1506)return maps;
        return maps.Concat(new[]{"data/em_data.arc",s.StagePrefix+"quest00.arc",s.StagePrefix+"quest01.arc"}).ToArray();
    }
    internal static string BackupAreas(Source s,AreaPlan plan,string overlay,string parent){
        SeawayFiles(s,overlay);
        var paths=AreaPaths(s,plan);
        foreach(string key in paths)ReadOverlay(overlay,key);
        return BackupFiles(s,"Terrain-set",paths,overlay,parent);
    }
    internal static AreaPlan MatchAreas(Source s,AreaPlan settings,string overlay){
        SeawayFiles(s,overlay);
        var plan=settings.Copy();
        int row=s.Game.Region=="JPN"?0:1;
        Func<string,string> map=key=>ReadOverlay(overlay,s.StagePrefix+key+".arc");
        bool combined=map("m15")!=null;
        var required=new AreaPlan();
        bool mount=map("m05")!=null;
        required.Choice(503).Include=required.Choice(505).Include=mount;
        required.Choice(1506).Include=combined && map("m15a06")!=null;
        if(mount && !combined)required.Select(5);
        var paths=AreaPaths(s,required);
        foreach(int stage in AreaCatalog.Stages){
            for(int n=0;n<=11;n++){
                string key=AreaCatalog.Name(stage,n);
                if((combined || mount) && paths.Contains(s.StagePrefix+key+".arc"))continue;
                if(!combined && !mount && stage==4 && (n==0 || n==3 || n==9))continue;
                Bin.Check(map(key)==null,"Found "+key+".arc. Check existing maps and actor files before switching sets.");
            }
        }
        var old=new[]{"m01","m01a04","m01a06","m01a07","m01a08","m01a09"}.Select(map).ToArray();
        Bin.Check(!FordStage(old[0]),FordWarning);
        string bundle=HashList(old);
        plan.KeepSteppe=KnownSteppe(row,bundle);
        Bin.Check(plan.KeepSteppe || old.All(f=>f==null),"Mixed or unknown Steppe overlay");
        if(combined || mount){
            int column=plan.KeepSteppe?1:0;
            string digest=HashList(paths.OrderBy(k=>k,StringComparer.Ordinal).Select(k=>ReadOverlay(overlay,k)));
            Bin.Check(mount ? digest==(combined?Combined122:Mount122)[row,column] ||
                digest==(combined?Combined121:Mount121)[row,column] ||
                digest==(combined?Combined111:Mount111)[row,column] ||
                digest==(combined?Combined110:Mount110)[row,column] :
                required.Choice(1506).Include?
                digest==Combined101[row,column] || digest==Combined102[row,column] ||
                digest==Combined103[row,column]:digest==Combined100[row,column],
                "Unknown or incomplete terrain set. Check the map and placement archives together.");
            plan.KeepIce=false;
            Bin.Check(!paths.Except(AreaPaths(s,plan)).Any(),
                "Include every room in the current overlay to carry its placements into the new set.");
            plan.Validate();
            return plan;
        }
        string[] ice=new[]{"m04","m04a03","m04a09"}.Select(map).ToArray();
        string[] actors={ReadOverlay(overlay,"data/em_data.arc"),map("quest00"),map("quest01")};
        if(ice.All(f=>f==null)){
            string note;
            var match=MatchSeaway(s,overlay,out note);
            Bin.Check(match.HasValue && match.Value==plan.KeepSteppe,note);
            plan.KeepIce=false;
        }else{
            Bin.Check(HashList(ice.Concat(actors))==IceFiles[row,plan.KeepSteppe?1:0],
                "Unknown Seaway installation or mixed actor archives. Restore a consistent set before installing.");
            int n=plan.Selected().Count(c=>c/100==4);
            Bin.Check(n!=1,"The overlay contains both 0.9.0 rooms. Rebuild both or keep both in place.");
            plan.KeepIce=n==0;
        }
        plan.Validate();
        return plan;
    }
}
sealed partial class AreaPanel {
    void Match(){
        string path=Folder("Select the read-only "+source.Game.Title+@"\romfs overlay.",false);
        if(path==null)return;
        try{
            var settings=Output.MatchAreas(source,Plan,path);
            Change(settings,Code);
            string text=source.Game.Region+"   /   "+settings.BaseName()+" selected. Back up the overlay first. "+
                FlightExport.CheckOverlay(source.Game,path);
            Label("Overlap",text);Label("Status",text);
        }catch(Exception){
            Label("Overlap","Unknown or mixed overlay. Check conflicts before installing.");
            throw;
        }
    }
    void Backup(){
        string path=Folder("Select the "+source.Game.Title+@"\romfs overlay to read.",false);
        if(path==null)return;
        string parent=Folder("Choose a separate backup folder outside the game.",true);
        if(parent==null)return;
        library.Protect(parent);
        string result=Output.BackupAreas(source,Plan,path,parent);
        Label("Status","Backup   "+result);
        MessageBox.Show(Window,"Checked RomFS files and recorded missing paths. This backup excludes code patches.\n\n"+
            result+"\n\n"+FlightExport.CheckOverlay(source.Game,path),"Terrain set backup");
    }
}
}
