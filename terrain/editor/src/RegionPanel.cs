using System;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using Microsoft.Win32;

namespace Terrain {
sealed partial class Editor {
    bool SourcePanelOpen {get{return UI<Grid>("SourceDialog").Visibility==Visibility.Visible;}}
    bool ExportPanelOpen {get{return UI<Grid>("ExportDialog").Visibility==Visibility.Visible;}}
    void Panel(string name,bool show) {
        UI<Grid>(name).Visibility=show?Visibility.Visible:Visibility.Collapsed;
        UI<Grid>("Workspace").IsHitTestVisible=!show;
        UI<Border>("Header").IsHitTestVisible=!show;
        UI<Border>("Footer").IsHitTestVisible=!show;
        if(!show)viewport.Focus();
    }
    void SwitchRegion(Profile p) {
        if(SourceData!=null && SourceData.Game==p)return;
        preferred=p;
        try {
            ActivateSource(library.Resolve(p));
        } catch(Exception ex) {
            Text("Status",ex.Message);
            ShowSources();
            Text("SourceState",p.Region+"   Choose the matching RomFS and update. Your current edit is unchanged.");
        }
    }
    void ActivateSource(Source s) {
        if(World==null || !World.Writable) {
            Load(s);return;
        }
        var next=Project.Switch(World,s);
        World=next;
        SourceData=s;
        preferred=s.Game;
        library.Remember(s);
        UpdateGame();
        Text("ArcInfo",next.Area.Shared.Key+"\n"+next.Area.Visual.Key);
        ListMaps();
        Refresh("Previewing "+s.Label+"   ·   Same project, brush, camera and undo history.");
    }
    void ShowSources() {
        if(busy)return;
        if(painting)EndDrag(true);
        Panel("SourceDialog",true);
        Button("CloseSources").Focus();
        PopulateSources();
    }
    void HideSources() {
        Panel("SourceDialog",false);
        if(SourceData==null) {
            var first=Profile.All.Select(p=>library.Known(p)).FirstOrDefault(s=>s!=null);
            if(first!=null)Load(first);
        }
        viewport.Focus();
    }
    internal void ShowExport(string path,bool all,bool luma) {
        string platform=luma?"Luma3DS":"Azahar";
        var games=all?Profile.All:new[]{World.Source.Game};
        string[] lines=games.Select(p=>p.Region+"   v"+p.Version+"   "+p.Title+"    "+
            (all?p.Region+"-"+World.Area.Id+"-"+platform:Path.GetFileName(path))+".zip").ToArray();
        Text("ExportTitle",platform+"   /   "+(all?"Three regional ZIPs ready":"Regional ZIP ready"));
        Text("ExportSummary",World.Area.Id+"    ·    "+World.Ground.Changes+" ground, "+World.Shell.Changes+
            " shell and "+World.Surface.Changes+" model vertices changed    ·    "+(all?"One shared project":"Two archives"));
        Text("ExportFiles",string.Join("\n",lines));
        UI<TextBox>("ExportPath").Text=all?path:Path.GetDirectoryName(path);
        Panel("ExportDialog",true);
        Button("CloseExport").Focus();
    }
    void HideExport() {Panel("ExportDialog",false);}
    void LocateSource(Profile p) {
        string dir=Folder("Choose the original "+p.Label+" RomFS, data folder or title root for "+p.Title+".");
        if(dir==null)return;
        var s=Source.Open(dir,p,null);
        Bin.Check(Source.Identify(dir,p)==p,"This folder identifies a different title");
        Bin.Check(HasPair(s),"The selected folder lacks the original "+p.Label+" "+ActiveId+" archive pair.");
        if(SourceData!=null && SourceData.Game==p)ActivateSource(s);
        else library.Remember(s);
        PopulateSources();
    }
    void LocateCode(Source s) {
        var dialog=new OpenFileDialog{Title="Choose decompressed update code for "+s.Game.Label+" v"+s.Game.Version};
        if(dialog.ShowDialog(Window)!=true)return;
        s.SelectCode(dialog.FileName);
        PopulateSources();UpdateGame();
    }
    string ActiveId {get{return World!=null && World.Writable?World.Area.Id:"m01a01";}}
    bool HasPair(Source s) {
        var a=s.Areas.FirstOrDefault(x=>x.Id==ActiveId);
        if(a==null || a.Shared==null || a.Visual==null)return false;
        string prefix=s.Game.Region=="JPN"?"data/":"loc/data/";
        return a.Shared.Key==prefix+"m01.arc" && a.Visual.Key==prefix+ActiveId+".arc" &&
            Bin.Hash(a.Shared.Read())==s.Game.Main && Bin.Hash(a.Visual.Read())==AreaRules.Get(ActiveId).VisualHash(s.Game);
    }
    void PopulateSources() {
        var panel=UI<StackPanel>("SourceCards");
        panel.Children.Clear();
        int readyCount=0;
        foreach(var profile in Profile.All) {
            var p=profile;
            Source s=null;
            string message;
            bool ok=false;
            try {
                s=library.Resolve(p);
                library.Remember(s);
                if(!HasPair(s))message="Original pair missing";
                else if(!s.Verified)message="Choose update code";
                else {ok=true;readyCount++;message="Archives + update verified";}
            } catch(Exception ex) {
                message=s==null?"Choose RomFS":"Cannot read pair";
                if(s!=null)message+="  ·  "+ex.Message;
            }
            var row=new DockPanel();
            var folder=new Button{Content="RomFS…",MinWidth=82,Margin=new Thickness(0,0,5,0),VerticalAlignment=VerticalAlignment.Center};
            folder.Click+=delegate{Run(()=>LocateSource(p));};
            var image=new Button{Content="Code…",IsEnabled=s!=null,MinWidth=72,VerticalAlignment=VerticalAlignment.Center};
            image.Click+=delegate{Run(()=>LocateCode(s));};
            DockPanel.SetDock(image,Dock.Right);row.Children.Add(image);
            DockPanel.SetDock(folder,Dock.Right);row.Children.Add(folder);
            var description=new StackPanel{Margin=new Thickness(0,0,10,0)};
            description.Children.Add(new TextBlock{Text=p.Label+"  v"+p.Version+"     "+p.Title,FontWeight=FontWeights.SemiBold,FontSize=14});
            string path=s!=null?s.Root:"No source selected";
            description.Children.Add(new TextBlock{Text=path,ToolTip=path,TextTrimming=TextTrimming.CharacterEllipsis,
                FontSize=12,Foreground=ColorOf("#A6B4C6"),Margin=new Thickness(0,4,0,5)});
            description.Children.Add(new TextBlock{Text=message,TextTrimming=TextTrimming.CharacterEllipsis,ToolTip=s==null?message:s.Evidence+"\n"+s.UpdateHash,
                Foreground=ColorOf(ok?"#7DE7C4":"#FFC674"),FontSize=12,FontWeight=FontWeights.SemiBold});
            row.Children.Add(description);
            panel.Children.Add(new Border{Child=row,Background=ColorOf("#121922"),CornerRadius=new CornerRadius(7),
                Margin=new Thickness(0,5,0,5),Padding=new Thickness(16,11,16,11)});
        }
        Text("SourceState",readyCount+" / 3 sources verified. Export rechecks the inputs and terrain geometry.");
    }
    async void Build(bool all) {
        if(busy || painting)return;
        try {
            if(!Validate(false))return;
            bool luma=On("Luma");
            string folder=Folder(all?
                "Choose a staging parent. One new folder will contain separate JPN, USA and EUR ZIPs.":
                "Choose a staging parent outside the installed game. A new folder and ZIP will be created.");
            if(folder==null)return;
            library.Protect(folder);
            var w=World;
            var sources=library.Copy();
            var progress=new Progress<string>(message=>{if(busy)Text("Status",message);});
            busy=true;Window.IsEnabled=false;
            Text("Status","Reading original archives and checking the project…");
            string result=await Task.Run(()=>all?Output.AllRegions(w,sources,folder,luma,progress):Output.Patch(w,folder,luma));
            Text("Status","Staged   "+result);
            Window.IsEnabled=true;busy=false;
            ShowExport(result,all,luma);
        } catch(Exception ex) {
            Window.IsEnabled=true;busy=false;Error(ex);
        } finally {busy=false;Window.IsEnabled=true;}
    }
}
}
