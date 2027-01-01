using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using Microsoft.Win32;

namespace Terrain {
sealed partial class Editor {
    void OpenFields() {OpenFields(null);}
    void OpenFields(FieldProject existing) {
        if(SourceData==null)Load(library.FirstAvailable(preferred));
        var panel=new FieldPanel(this,existing);
        panel.Window.ShowDialog();
    }
    internal SourceLibrary FieldSources(){return library.Copy();}
}
sealed partial class FieldPanel {
    public readonly Window Window;
    public readonly Source Source;
    readonly SourceLibrary sources;
    readonly Dictionary<string,FieldLayout> cache=new Dictionary<string,FieldLayout>();
    public FieldProject Project;
    public FieldChoice Choice;
    public FieldLayout Layout;
    public FieldPreview Preview;
    public FieldStats Stats;
    public bool Busy;
    bool changing,dragStrength;
    int face=-1;
    string saved;
    sealed class HistoryItem {
        public FieldProject Plan;
        public string Focus;
    }
    readonly Stack<HistoryItem> undo=new Stack<HistoryItem>(),redo=new Stack<HistoryItem>();
    public T Get<T>(string id) where T:class{return (T)Window.FindName(id);}
    void Text(string id,string value){var block=Get<TextBlock>(id);block.Text=value;block.ToolTip=value;}
    void Bind(string id,Action action){Get<ButtonBase>(id).Click+=delegate{if(!Busy)Try(action);};}
    bool On(string id){return Get<ToggleButton>(id).IsChecked==true;}
    void Tick(string id,bool value){Get<ToggleButton>(id).IsChecked=value;}
    void Try(Action fn) {try{fn();}catch(Exception e){Fail(e);}}
    void Fail(Exception e){
        Text("Status",e.Message);
        MessageBox.Show(Window,e.Message,"Field layout",MessageBoxButton.OK,MessageBoxImage.Warning);
    }
    public FieldPanel(Editor editor,FieldProject existing=null) {
        Source=editor.SourceData;sources=editor.FieldSources();sources.Remember(Source);
        using(var s=typeof(FieldPanel).Assembly.GetManifestResourceStream("Fields.xaml"))Window=(Window)XamlReader.Load(s);
        Window.Resources=editor.Window.Resources;
        if(editor.Window.IsVisible)Window.Owner=editor.Window;
        Window.Width=Math.Min(Window.Width,SystemParameters.WorkArea.Width-12);
        Window.Height=Math.Min(Window.Height,SystemParameters.WorkArea.Height-28);
        Text("Game",Source.Game.Label+"   v"+Source.Game.Version);
        Project=existing??FieldProject.Adaptive(4,6,7,8,9);Project.Validate();saved=Project.Digest();
        Choice=Project.Areas.FirstOrDefault(a=>a.Include)??Project.Areas[0];
        BindMonsters();
        Bind("NewPlan",()=>{if(Confirm())Use(FieldProject.Adaptive(4,6,7,8,9));});
        Bind("OpenPlan",Open);
        Bind("SavePlan",()=>Save());
        Bind("Export",Export);Bind("FieldBackup",Backup);
        Bind("Undo",()=>History(false));Bind("Redo",()=>History(true));
        Bind("Only",()=>SelectAll(0));Bind("All",()=>SelectAll(1));Bind("Pair",()=>SelectAll(2));
        Bind("Regions",PackNote);Bind("Luma",PackNote);
        Bind("Terraces",()=>{
            if(Layout==null || !Choice.SyncItems)return;
            Record();Project.UseTerraces(On("Terraces"));
            Tick("Original",false);LoadArea(true);
        });
        Bind("UpgradeTerraces",()=>{
            if(Busy || !Project.IsTerrace || Project.Revision==FieldProject.Current)return;
            Record();Project.UpgradeTerraces();LoadArea(false);
        });
        Bind("Monsters",()=>{
            Record();Project.SyncMonsters(On("Monsters"));
            if(Layout!=null && Layout.ShapeKey!=Choice.ShapeKey())LoadArea(false);
            else {ActorControls();Buttons();Paint();}
        });
        Bind("Rest",()=>{
            Record();Project.LevelMask=On("Rest")?Project.LevelMask|16:Project.LevelMask&~16;
            Project.Validate();ActorControls();Buttons();Paint();
        });
        Bind("Outward",Gates);
        Bind("LevelRoom",()=>{
            if(Layout==null || Project.Revision=="0.5.0")return;
            Record();Project.ChooseLevel(Choice,On("LevelRoom"));
            Tick("Original",false);LoadArea(true);
        });
        Bind("SyncItems",()=>{
            if(Layout==null || Project.Revision!="0.5.1")return;
            Record();Project.SyncGathering();Tick("ItemPins",true);Apply();
        });
        Bind("ItemPins",()=>{if(!On("ItemPins"))ResetSite();Paint();});
        Bind("NextSite",()=>FocusSite(1));Bind("PrevSite",()=>FocusSite(-1));
        Bind("Approach",()=>{if(Choice.LevelRoom)return;Record();Choice.Route=On("Approach");Tick("Original",false);Apply();Rows();});
        Bind("Upgrade",()=>{
            if(!Choice.InitialApproach)return;
            Record();Project.Revision="0.5.1";Project.Validate();
            Tick("Original",false);LoadArea(false);
        });
        Bind("Level",()=>Mark("Level"));Bind("Protect",()=>Mark("Protect"));
        Bind("ClearMarks",()=>{if(Choice.Marks.Count==0)return;Record();Choice.Marks.Clear();LoadArea(false);});
        var intensity=Get<Slider>("Strength");
        intensity.PreviewMouseLeftButtonDown+=delegate{dragStrength=true;};
        intensity.PreviewMouseLeftButtonUp+=delegate{dragStrength=false;previousDrag=false;};
        intensity.LostMouseCapture+=delegate{dragStrength=false;previousDrag=false;};
        intensity.ValueChanged+=delegate{
            if(changing || Busy || Layout==null || Choice.LevelRoom)return;
            int level=(int)Math.Round(intensity.Value);
            if(Choice.Strength==level)return;
            if(!previousDrag || !dragStrength)Record();
            previousDrag=dragStrength;Choice.Strength=level;Tick("Original",false);Apply();
        };
        Get<Slider>("Radius").ValueChanged+=delegate{Radius();Overlay();};Radius();
        BindLighting();BindView();
        Window.Closing+=(s,e)=>{if(Busy || !Confirm())e.Cancel=true;};
        Window.Closed+=delegate{fly.Stop();};
        Window.Loaded+=delegate{LoadArea(true);};
    }
    bool previousDrag;
    void Radius(){Text("WidthLabel",Get<Slider>("Radius").Value.ToString("0"));}
    HistoryItem Snapshot(){return new HistoryItem{Plan=Project.Copy(),Focus=Choice.Area};}
    void Record() {
        // Snapshot before applying the click. Refreshing controls here
        // would replace newly toggled values with the previous plan.
        undo.Push(Snapshot());redo.Clear();
        Get<Button>("Undo").IsEnabled=true;
        Get<Button>("Redo").IsEnabled=false;
    }
    void History(bool forward) {
        if(Busy)return;
        var from=forward?redo:undo;var to=forward?undo:redo;
        if(from.Count==0)return;
        var item=from.Pop();to.Push(Snapshot());
        string old=Choice.Area;bool level=Choice.LevelRoom;
        Project=item.Plan;Choice=Project.Areas.Single(a=>a.Area==item.Focus);
        if(Layout!=null && Layout.ShapeKey==Choice.ShapeKey()){Rows();Gates();Apply();}else LoadArea(old!=Choice.Area || Choice.LevelRoom!=level);
    }
    void Buttons(){
        Get<Button>("Undo").IsEnabled=undo.Count>0;Get<Button>("Redo").IsEnabled=redo.Count>0;
        var selected=Project.Areas.Where(q=>q.Include).ToArray();
        Tick("Terraces",Project.IsTerrace);
        Get<CheckBox>("Terraces").IsEnabled=Choice.SyncItems && !Busy;
        var upgrade=Get<Button>("UpgradeTerraces");
        upgrade.Visibility=Project.IsTerrace && Project.Revision!=FieldProject.Current?Visibility.Visible:Visibility.Collapsed;
        upgrade.IsEnabled=!Busy;
        var adjust=Get<CheckBox>("Monsters");
        adjust.Visibility=Project.IsTerrace?Visibility.Visible:Visibility.Collapsed;
        adjust.IsEnabled=!Busy && selected.Any(a=>a.Terraced);
        Tick("Monsters",selected.Any(a=>a.Monsters));
        var rest=Get<CheckBox>("Rest");
        rest.Visibility=Project.IsTerrace?Visibility.Visible:Visibility.Collapsed;
        rest.IsEnabled=!Busy && selected.Any(a=>a.Terraced && a.Area=="m01a07");
        Tick("Rest",selected.Any(a=>a.Seltas));
        var blank=selected.FirstOrDefault(q=>!q.LevelRoom && q.Strength==0 && !q.Route);
        var export=Get<Button>("Export");
        Get<Button>("FieldBackup").IsEnabled=selected.Length>0 && Layout!=null && !Busy;
        export.IsEnabled=selected.Length>0 && blank==null && !Busy;
        export.ToolTip=blank!=null?"Raise grading above 0% or uncheck "+blank.Area+".":"Verify and stage the selected areas together.";
        Get<Button>("ClearMarks").IsEnabled=!Choice.LevelRoom && Choice.Marks.Count>0;
        Get<Button>("ClearMarks").Content="Clear targets  ("+Choice.Marks.Count+")";
        Get<Button>("Level").IsEnabled=Get<Button>("Protect").IsEnabled=!Choice.LevelRoom && face>=0 && Layout!=null;
        Window.Title="Terrain Editor "+FlightExport.Revision+"   •   Field layout   •   Geometry "+Project.Revision+(saved==Project.Digest()?"":"   •   Unsaved");
        PackNote();
    }
    void PackNote(){
        var blank=Project.Areas.FirstOrDefault(a=>a.Include && !a.LevelRoom && a.Strength==0 && !a.Route);
        Text("PackLabel",blank!=null?"Uncheck "+blank.Area+" or raise grading above 0%.":Project.Areas.Count(a=>a.Include)+" selected    /    "+(On("Regions")?"3 regions":Source.Game.Region)+"    /    "+(On("Luma")?"Luma3DS":"Azahar")+(Project.Areas.Any(a=>a.Include && a.Monsters)?"\nem_data.arc + quest00/01.arc":
            Project.Areas.Any(a=>a.Include && a.Seltas)?"\nIncludes em_data.arc\nSpawn heights unchanged":
            Project.Areas.Any(a=>a.Include && a.Terraced)?"\nSpawn heights unchanged":""));
    }
    void SelectAll(int mode) {
        Record();
        foreach(var a in Project.Areas)a.Include=mode==0?a==Choice:mode==1 || a.Area=="m01a04" || a.Area=="m01a07";
        Rows();
    }
    void Rows() {
        var panel=Get<StackPanel>("AreaRows");panel.Children.Clear();
        foreach(var row in Project.Areas) {
            FieldChoice a=row;
            var box=new DockPanel{Margin=new Thickness(0,0,0,6)};
            var check=new CheckBox{IsChecked=a.Include,ToolTip="Include "+a.Area+" in the patch",VerticalAlignment=VerticalAlignment.Center};
            check.Click+=delegate {if(!Busy){Record();a.Include=check.IsChecked==true;Buttons();}};
            var button=new Button{Content="Area "+a.Area.Substring(4)+(a.Terraced?"    "+(a.Area=="m01a04"?(a.OpenFord?"Ford":"Bridge"):a.Area=="m01a06"?"Pool":a.Area=="m01a07"?"Shelf":a.Area=="m01a09"?"Nest":"Meadow"):a.LevelRoom?(a.Area=="m01a04"?"    Basin":"    Flat"):a.WithRoute?"    ↗":""),Tag=a.Area,MinHeight=36,
                ToolTip="Open "+a.Area+(a.LevelRoom?" with the level design":a.WithRoute?" with the permanent approach":"")};
            if(a==Choice){button.Background=ColorOf(0x1B4B43);button.Foreground=ColorOf(0x92F2CE);}
            button.Click+=delegate {if(!Busy && (a!=Choice || Layout==null)){Choice=a;LoadArea(true);}};
            DockPanel.SetDock(check,Dock.Left);box.Children.Add(check);box.Children.Add(button);panel.Children.Add(box);
        }
        Buttons();
    }
    void SetBusy(bool state,string message) {
        Busy=state;Text("Progress",message);
        Get<Border>("Loading").Visibility=state?Visibility.Visible:Visibility.Collapsed;
        if(state){fly.Stop();keys.Clear();}
        Buttons();
    }
    public async void LoadArea(bool reset) {
        if(Busy)return;
        fieldHost.Focus();
        SetBusy(true,"Preparing "+Choice.Area+"    ·    Solving the terrain and collision layers…");
        try {
            var choice=Choice.Copy();FieldLayout previous;
            cache.TryGetValue(choice.Area,out previous);
            if(previous!=null && (previous.Level!=null)!=choice.LevelRoom)
                cache.TryGetValue(choice.Area+(choice.LevelRoom?"-preset":"-editable"),out previous);
            var loaded=await Task.Run(()=>{
                if(previous!=null && previous.ShapeKey==choice.ShapeKey())return previous;
                var fresh=FieldLayout.Open(Source,choice);
                // Finish the first exposure estimate away from the UI thread.
                if(fresh.Lighting!=null)fresh.Lighting.Digest();
                return fresh;
            });
            ShowLayout(loaded,reset);
        }catch(Exception ex){
            Layout=null;Preview=null;Stats=null;face=fixedFace=-1;ShowLight();
            Get<Image>("After").Source=Get<Image>("Before").Source=null;
            Get<Canvas>("Overlay").Children.Clear();
            Text("Caption","Area unavailable");Text("Readout","Undo a target or check the source.");
            Get<WrapPanel>("Gates").Children.Clear();Rows();Fail(ex);
        }finally{SetBusy(false,"");}
    }
    public void ShowLayout(FieldLayout loaded,bool reset) {
        Layout=loaded;Layout.Set(Choice);cache[Choice.Area]=loaded;Preview=new FieldPreview(Layout);
        Tick("EastUp",true);Tick("WestUp",true);
        if(FieldChoice.Bit(Choice.Area)!=0)cache[Choice.Area+(Choice.LevelRoom?"-preset":"-editable")]=loaded;
        fixedFace=-1;site=-1;
        if(reset){face=-1;Tick("Original",false);Frame(false);}
        Rows();Gates();Apply();
        fieldHost.Focus();
    }
    void Apply(){
        if(Layout==null)return;
        Layout.Set(Choice);
        changing=true;
        Get<Slider>("Strength").Value=Choice.Strength;
        Tick("Approach",Choice.WithRoute);
        Get<CheckBox>("Approach").Content=Choice.InitialApproach?"One main climb (0.5.0)":"One main climb";
        Get<Button>("Upgrade").Visibility=Choice.InitialApproach?Visibility.Visible:Visibility.Collapsed;
        Get<Border>("RouteBlock").Visibility=Layout.Number==7?Visibility.Visible:Visibility.Collapsed;
        Get<CheckBox>("Local").IsEnabled=Preview.Local.Pieces.Count>0;
        Get<CheckBox>("Trace").IsEnabled=Choice.WithRoute;
        changing=false;
        Text("Intensity",Choice.Strength+"%");
        Text("MarkHelp",Choice.WithRoute?"The new slope is fixed. Uncheck One main climb to inspect the ground beneath it.":"Choose Level or Protect on a native face. Locked entrances keep their height.");
        Stats=FieldStats.Measure(Layout);
        Text("Stats",String.Format("≤10°     {0,5:0.0}% → {1,5:0.0}%\nMean     {2,5:0.0}° → {3,5:0.0}°\nMoved ≥10    {4,5} vertices\nEntrances    {5,5} anchored",
            Stats.Before,Stats.After,Stats.MeanBefore,Stats.MeanAfter,Stats.OverTen,Stats.Landings));
        Get<TextBlock>("Sector").Visibility=Stats.South==null?Visibility.Collapsed:Visibility.Visible;
        if(Stats.South!=null)Text("Sector",String.Format("South floor   ·   ≤10°\n{0:0.0}% → {1:0.0}%    ·    {2:0.00}× connected",Stats.South.Before,Stats.South.After,
            Stats.South.ConnectedAfter/Stats.South.ConnectedBefore));
        Get<Button>("Hotspot").IsEnabled=Stats.Focus>=0 && Stats.Changed>0;
        Text("Status",Choice.Area+"   /   "+Stats.Changed+" native faces changed   ·   "+
            (Choice.WithRoute?"280 additional approach faces   ·   ":"")+"SIS landings held   ·   Export verifies the archives");
        ShowLight();DesignControls();ActorControls();
        Selection(false);Buttons();Paint();
    }
    void Mark(string kind) {
        if(face<0 || Layout==null || Choice.LevelRoom)return;
        int level=0;
        if(kind=="Level")Bin.Check(int.TryParse(Get<TextBox>("HeightBox").Text,out level) && level>=-5000 && level<=10000,
            "Enter a whole target height from -5000 to 10000.");
        Bin.Check(Choice.Marks.Count<128,"Clear some local targets before adding more.");
        Record();Choice.Marks.Add(new FieldMark{Face=face,Radius=(int)Get<Slider>("Radius").Value,Kind=kind,Height=level});
        Tick("Original",false);LoadArea(false);
    }
    void Use(FieldProject project) {
        Project=project;saved=project.Digest();undo.Clear();redo.Clear();
        Choice=Project.Areas.FirstOrDefault(a=>a.Include)??Project.Areas[0];
        LoadArea(true);
    }
    bool Confirm() {
        if(Project.Digest()==saved)return true;
        var result=MessageBox.Show(Window,"Save the field layout first?","Unsaved field layout",MessageBoxButton.YesNoCancel);
        return result==MessageBoxResult.No || (result==MessageBoxResult.Yes && Save());
    }
    void Open() {
        var dialog=new OpenFileDialog{Filter="Field layout (*.mhfield)|*.mhfield"};
        if(dialog.ShowDialog(Window)!=true)return;
        var p=FieldProject.Read(dialog.FileName);
        if(Confirm())Use(p);
    }
    bool Save() {
        try{
            var dialog=new SaveFileDialog{Filter="Field layout (*.mhfield)|*.mhfield",FileName="Steppe.mhfield"};
            if(dialog.ShowDialog(Window)!=true)return false;
            sources.Protect(dialog.FileName);Project.Save(Source,dialog.FileName);saved=Project.Digest();Buttons();
            Text("Status","Saved "+dialog.FileName);return true;
        }catch(Exception ex){Fail(ex);return false;}
    }
    void Backup() {
        if(Layout==null)return;
        string[] ids=Project.Areas.Where(a=>a.Include).Select(q=>q.Area).OrderBy(t=>t).ToArray();
        string romfs,parent;
        using(var dialog=new System.Windows.Forms.FolderBrowserDialog{ShowNewFolderButton=false,
                Description="Select the "+Source.Game.Region+" overlay romfs folder for "+Source.Game.Title+". Read only."}){
            if(dialog.ShowDialog()!=System.Windows.Forms.DialogResult.OK)return;
            romfs=dialog.SelectedPath;
        }
        var dir=new DirectoryInfo(romfs);
        if(dir.Parent!=null && dir.Parent.Name.Length==16 && dir.Parent.Name.All(c=>Uri.IsHexDigit(c)))
            Bin.Check(String.Equals(dir.Parent.Name,Source.Game.Title,StringComparison.OrdinalIgnoreCase),"Backup title does not match the active region.");
        Bin.Check(String.Equals(dir.Name,"romfs",StringComparison.OrdinalIgnoreCase),"Choose the overlay romfs folder itself.");
        using(var dialog=new System.Windows.Forms.FolderBrowserDialog{Description="Save the backup outside the game. The editor records absent files too."}){
            if(dialog.ShowDialog()!=System.Windows.Forms.DialogResult.OK)return;
            parent=dialog.SelectedPath;
        }
        sources.Protect(parent);
        bool enemy=Project.Areas.Any(a=>a.Include && a.Seltas);
        bool actors=Project.Areas.Any(a=>a.Include && a.Monsters);
        string report=Output.FieldConflict(Layout.World,romfs,ids,enemy,actors);
        string folder=Output.Backup(Layout.World,romfs,parent,ids,enemy,actors);
        Text("Status","Backup verified    ·    "+folder);
        MessageBox.Show(Window,"Saved the shared ARC and checked area paths for "+Source.Game.Region+".\n\n"+folder+"\n\n"+report,
            "Field backup",MessageBoxButton.OK,MessageBoxImage.Information);
    }
    async void Export(){
        try {
            string parent;
            using(var dialog=new System.Windows.Forms.FolderBrowserDialog{Description="Select a staging parent outside the game. This creates new folders and ZIPs."}){
                if(dialog.ShowDialog()!=System.Windows.Forms.DialogResult.OK)return;
                parent=dialog.SelectedPath;
            }
            var p=Project.Copy();bool all=On("Regions"),luma=On("Luma");
            var progress=new Progress<string>(v=>{if(Busy)Text("Progress",v);});
            SetBusy(true,"Checking source revisions…");
            var work=new Dictionary<string,FieldLayout>(cache);
            string result=await Task.Run(()=>Output.Fields(Source,sources,p,parent,all,luma,progress,work));
            foreach(var pair in work)if(pair.Key!=Choice.Area)cache[pair.Key]=pair.Value;
            Text("Status","Export verified    ·    "+result);
            MessageBox.Show(Window,"Read-back passed. No files were installed.\n\n"+result+"\n\nUse one map ZIP per title. All Steppe patches share m01.arc."+FlightExport.Notice(result),
                "Field layout",MessageBoxButton.OK,MessageBoxImage.Information);
        }catch(Exception ex){Fail(ex);}finally{SetBusy(false,"");}
    }
}
}
