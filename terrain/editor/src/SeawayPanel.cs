using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Markup;
using Microsoft.Win32;

namespace Terrain {
sealed partial class Editor {
    void OpenSeaway(SeawayPlan plan){
        if(SourceData==null)Load(library.FirstAvailable(preferred));
        var panel=new SeawayPanel(this,plan);
        panel.Window.ShowDialog();
    }
}

sealed partial class SeawayPanel {
    public readonly Window Window;
    readonly Source source;
    readonly SourceLibrary library;
    readonly Dictionary<int,SeawayRoom> cache=new Dictionary<int,SeawayRoom>();
    internal SeawayPlan Plan;
    internal SeawayRoom Room;
    readonly int start;
    bool changing,working;
    string saved;
    readonly Stack<Tuple<SeawayPlan,int>> undo=new Stack<Tuple<SeawayPlan,int>>();
    readonly Stack<Tuple<SeawayPlan,int>> redo=new Stack<Tuple<SeawayPlan,int>>();
    string sliding;

    internal T Find<T>(string name) where T:class {return (T)Window.FindName(name);}
    void Label(string name,string value){var t=Find<TextBlock>(name);t.Text=value;t.ToolTip=value;}
    void Click(string name,Action action){
        Find<ButtonBase>(name).Click+=delegate {
            if(working || changing)return;
            try{action();}catch(Exception ex){Fail(ex);}
        };
    }
    bool On(string key){return Find<ToggleButton>(key).IsChecked==true;}
    void Check(string key,bool active){Find<ToggleButton>(key).IsChecked=active;}
    int Read(string key){return (int)Math.Round(Find<Slider>(key).Value);}
    void Fail(Exception e){
        Label("Status",e.Message);
        MessageBox.Show(Window,e.Message,"Frozen Seaway",MessageBoxButton.OK,MessageBoxImage.Warning);
    }

    public SeawayPanel(Editor owner,SeawayPlan existing=null) {
        source=owner.SourceData;library=owner.FieldSources();library.Remember(source);
        Plan=existing==null?new SeawayPlan():existing.Copy();saved=Plan.Digest();
        start=Plan.Grade[0]==0 || (owner.World!=null && owner.World.Area.Id=="m04a09" && Plan.Grade[1]>0)?9:3;
        using(var s=typeof(SeawayPanel).Assembly.GetManifestResourceStream("Seaway.xaml"))Window=(Window)XamlReader.Load(s);
        Window.Resources=owner.Window.Resources;
        if(owner.Window.IsVisible)Window.Owner=owner.Window;
        Window.Width=Math.Min(Window.Width,SystemParameters.WorkArea.Width-12);
        Window.Height=Math.Min(Window.Height,SystemParameters.WorkArea.Height-28);
        Label("Title",source.Label);
        Click("Area3",()=>Select(3));Click("Area9",()=>Select(9));
        Click("Undo",()=>History(false));Click("Redo",()=>History(true));
        Click("Open",Open);Click("Save",()=>Save());Click("Export",Export);
        Click("Match",MatchOverlay);Click("Snapshot",BackUpOverlay);
        Click("Revert",()=>Grade(0));Click("Level",()=>Grade(100));
        Click("Auto",()=>Modify(null));Click("Companion",()=>Modify("Companion"));
        Click("Luma",Summary);Click("Regions",Summary);
        foreach(string key in new[]{"Grade","Power","Exposure","Shade"}){
            var slider=Find<Slider>(key);
            slider.ValueChanged+=delegate{if(!working && !changing && Room!=null)Modify(key);};
            slider.LostMouseCapture+=delegate{sliding=null;};
        }
        BindView();
        Window.Closing+=(o,e)=>{EndLevelDrag(true);if(working || !Confirm())e.Cancel=true;};
        Window.Loaded+=delegate{Select(start);};
    }
    void Busy(bool value,string message){
        working=value;
        Find<Grid>("Work").IsEnabled=!value;
        foreach(string name in new[]{"Open","Save","Undo","Redo"})Find<Button>(name).IsEnabled=!value;
        if(value)StopFlight();else Summary();
        Label("Status",message);
    }
    async void Select(int number,int from=0,bool entering=true){
        if(working)return;
        Busy(true,"Reading original archives and fitting Area 0"+number+"…");
        try{
            SeawayRoom next;
            if(!cache.TryGetValue(number,out next)){
                var current=Plan.Copy();
                next=await Task.Run(()=>{
                    var r=new SeawayRoom(source,number);
                    current.Apply(r);
                    r.Model.Lighting.Digest();
                    return r;
                });
                cache[number]=next;
            }
            Show(next);
            if(from!=0)Approach(from,!entering);
            Busy(false,"Use the route list to inspect each approach. B compares the original floor. No files are installed.");
        }catch(Exception e){
            Busy(false,e.Message);
            if(Room!=null)Controls();
            Fail(e);
        }
    }
    internal void Show(SeawayRoom next){
        route=null;cache[next.Number]=next;Room=next;
        View.GradeMask=new bool[next.Ground.Faces.Length];
        foreach(int i in next.SupportFaces)View.GradeMask[i]=true;
        Sync();Controls();Routes();ResetCamera(false);
    }
    void Sync(){
        if(Room.Percent!=Plan.Amount(Room.Number))Room.SetGrade(Plan.Amount(Room.Number));
        Room.Model.Lighting.Options=Plan.Lighting(Room.Number);
    }
    readonly FlightPreview transferPreview=new FlightPreview();
    void Controls(){
        changing=true;
        try{
            int n=Room.Number;
            Check("Area3",n==3);Check("Area9",n==9);Check("Companion",Plan.KeepSteppe);
            var light=Plan.Lighting(n);
            Check("Auto",light.Enabled);Find<Slider>("Grade").Value=Plan.Amount(n);
            Find<Slider>("Power").Value=light.Strength;Find<Slider>("Exposure").Value=light.Exposure;
            Find<Slider>("Shade").Value=light.Shade;
            Label("Datum","Y   "+Room.Datum.ToString("N2"));
            Label("Reference","Area 0"+n+"    /    Entry from 0"+Room.Anchor);
            Label("FlightY",Room.Percent==0?"Excluded from this export":
                transferPreview.Inspect(source,400+n,Room.World,Room.World.Layers,Room.Place));
            Label("TerrainInfo",(n==3?"Four native ledges  ·  Two drops":"Curved ledge  ·  Two approaches")+
                "\n"+Room.Items.Length+" sites  ·  Five collision layers\nScenery and placements linked");
            Summary();
        }finally{changing=false;}
    }
    void Summary(){
        Find<Button>("Undo").IsEnabled=!working && undo.Count>0;
        Find<Button>("Redo").IsEnabled=!working && redo.Count>0;
        var active=SeawayPlan.Numbers.Where(n=>Plan.Amount(n)>0).ToArray();
        Find<Button>("Export").IsEnabled=!working && active.Length>0 && source.Verified;
        Find<Button>("Export").Content="Export "+(On("Luma")?"Luma3DS":"Azahar")+"…";
        Label("Amounts","03    "+Plan.Grade[0]+"%       /       09    "+Plan.Grade[1]+"%");
        Label("Selection",!source.Verified?"Verify the original update first":active.Length==0?"No areas selected":
            String.Join(" + ",active.Select(i=>"0"+i))+"     ·     "+(On("Regions")?"3 regions":source.Game.Region));
        Label("Scope",Plan.KeepSteppe?"For the five-room Actors + Seltas build. Keep its map files installed.":
            "For stock quest and enemy archives. Other placement patches conflict.");
        Window.Title="Frozen Seaway   •   Terrain Editor 0.9.0"+(Plan.Digest()!=saved?"   *":"");
        if(Room==null)return;
        Label("Amount",Room.Percent+"%");
        var lighting=Room.Model.Lighting;var l=lighting.Options;
        Label("PowerValue",l.Strength+"%");Label("ShadeValue",l.Shade+"%");
        Label("ExposureValue",l.Exposure.ToString("+0;-0;0"));
        Find<StackPanel>("LightControls").IsEnabled=l.Enabled;
        Label("LightingInfo",!l.Enabled?"Original vertex colours":Room.Percent==0?"Original floor and colours":
            lighting.Changed.ToString("N0")+" adjusted vertices");
        UpdateRoute();
    }
    void Grade(int n){
        Find<Slider>("Grade").Value=n;
        Check("Original",false);Paint();
    }
    void Modify(string key){
        if(Room==null)return;
        var next=Plan.Copy();
        next.Configure(Room.Number,Read("Grade"),new LightOptions(On("Auto"),Read("Power"),Read("Exposure"),Read("Shade")));
        next.KeepSteppe=On("Companion");
        if(next.Digest()==Plan.Digest())return;
        if(held==null && (key==null || key!=sliding))undo.Push(Tuple.Create(Plan,Room.Number));
        sliding=key!=null && key!="Companion" && Find<Slider>(key).IsMouseCaptureWithin?key:null;
        if(held==null)redo.Clear();
        Plan=next;
        Sync();Check("Original",false);
        if(key!="Grade" && key!="Companion"){Check("LightBase",false);Check("Slope",false);}
        Summary();Paint();
        Label("Status",Room.Percent==0?"Area 0"+Room.Number+" restored and omitted from the next patch.":
            "Changes are in this plan. Save to keep a copy or export a fresh set of patches.");
    }
    internal void History(bool forward){
        if(working || Room==null)return;
        var from=forward?redo:undo;
        if(from.Count==0)return;
        var before=from.Pop();
        (forward?undo:redo).Push(Tuple.Create(Plan,before.Item2));
        Plan=before.Item1;sliding=null;Check("Original",false);Check("LightBase",false);
        if(Room.Number!=before.Item2)Show(cache[before.Item2]);
        else {Sync();Controls();Paint();}
    }
    bool Confirm(){
        if(Plan.Digest()==saved)return true;
        var option=MessageBox.Show(Window,"Save the current Seaway plan?","Unsaved changes",MessageBoxButton.YesNoCancel);
        return option==MessageBoxResult.No || (option==MessageBoxResult.Yes && Save());
    }
    void Open(){
        var picker=new OpenFileDialog{Filter="Frozen Seaway plan|*.mhice"};
        if(picker.ShowDialog(Window)!=true)return;
        var next=SeawayPlan.Read(picker.FileName);
        if(!Confirm())return;
        undo.Clear();redo.Clear();Plan=next;saved=Plan.Digest();
        Select(next.Grade[0]>0?3:9);
    }
    bool Save(){
        try{
            var picker=new SaveFileDialog{Filter="Frozen Seaway plan|*.mhice",FileName="Seaway.mhice",DefaultExt=".mhice"};
            if(picker.ShowDialog(Window)!=true)return false;
            library.Protect(picker.FileName);Plan.Save(source,picker.FileName);
            saved=Plan.Digest();Summary();Label("Status","Saved   "+picker.FileName);return true;
        }catch(Exception e){Fail(e);return false;}
    }
    async void Export(){
        string parent;
        using(var d=new System.Windows.Forms.FolderBrowserDialog{Description="Select a staging parent outside the game. A new folder will be created."}){
            if(d.ShowDialog()!=System.Windows.Forms.DialogResult.OK)return;
            parent=d.SelectedPath;
        }
        var plan=Plan.Copy();bool luma=On("Luma"),all=On("Regions");
        Busy(true,"Checking regional inputs…");
        var progress=new Progress<string>(message=>{if(working)Label("Status",message);});
        try{
            string path=await Task.Run(()=>Output.Seaway(source,library,plan,parent,luma,all,progress));
            Busy(false,"Verified   "+path);
            MessageBox.Show(Window,"Checked the archives and ZIP contents. No files were installed.\n\n"+path+
                "\n\nUse one matching map ZIP. Back up any overlapping map and actor archives first."+FlightExport.Notice(path),"Frozen Seaway");
        }catch(Exception e){Busy(false,e.Message);Fail(e);}
    }
}
}
