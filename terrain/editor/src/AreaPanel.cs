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
    void OpenAreas(AreaPlan plan){
        if(SourceData==null)Load(library.FirstAvailable(preferred));
        var panel=new AreaPanel(this,plan);
        panel.Window.ShowDialog();
    }
}
sealed partial class AreaPanel {
    internal readonly Window Window;
    readonly Source source;
    readonly SourceLibrary library;
    readonly Dictionary<int,ToggleButton> tiles=new Dictionary<int,ToggleButton>();
    readonly Dictionary<int,CheckBox> markers=new Dictionary<int,CheckBox>();
    readonly Dictionary<int,CheckBox> groups=new Dictionary<int,CheckBox>();
    internal AreaPlan Plan;
    internal AreaPreview Current;
    readonly FlightPreview transferPreview=new FlightPreview();
    internal string FlightText;
    MonsterPoint[] questRocks=new MonsterPoint[0];
    internal int Code;
    readonly Stack<Tuple<AreaPlan,int>> undo=new Stack<Tuple<AreaPlan,int>>();
    readonly Stack<Tuple<AreaPlan,int>> redo=new Stack<Tuple<AreaPlan,int>>();
    bool busy,syncing;
    internal bool Working {get{return busy;}}
    string saved;
    AreaChoice Choice {get{return Plan.Choice(Code);}}
    internal static int Id(string name){
        if(name==null || name.Length!=6 || name[0]!='m' || name[3]!='a')return 0;
        int stage,n;
        if(!int.TryParse(name.Substring(1,2),out stage) || !int.TryParse(name.Substring(4,2),out n))return 0;
        int code=stage*100+n;
        return AreaCatalog.Codes.Contains(code)?code:0;
    }
    internal T Find<T>(string key) where T:class{return (T)Window.FindName(key);}
    void Label(string key,string value){var t=Find<TextBlock>(key);t.Text=value;t.ToolTip=value;}
    void Visible(string key,bool show){Find<FrameworkElement>(key).Visibility=show?Visibility.Visible:Visibility.Collapsed;}
    void Click(string key,Action action){Bind(Find<ButtonBase>(key),action);}
    void Bind(ButtonBase b,Action action){
        b.Click+=delegate{
            if(busy || syncing)return;
            try{action();}catch(Exception ex){Fail(ex);}
        };
    }
    bool On(string key){return Find<ToggleButton>(key).IsChecked==true;}
    void Check(string key,bool active){Find<ToggleButton>(key).IsChecked=active;}
    int Read(string key){return (int)Math.Round(Find<Slider>(key).Value);}
    void Fail(Exception e){
        Label("Status",e.Message);
        if(!Window.IsLoaded)throw new InvalidOperationException(e.Message,e);
        MessageBox.Show(Window,e.Message,"Terrain sets",MessageBoxButton.OK,MessageBoxImage.Warning);
    }
    void Busy(bool value,string status){
        busy=value;
        Find<Grid>("Work").IsEnabled=!value;
        Find<Button>("Open").IsEnabled=Find<Button>("Save").IsEnabled=!value;
        if(value)StopFlight();
        Summary();Label("Status",status);
    }
    internal AreaPanel(Editor owner,AreaPlan existing=null){
        source=owner.SourceData;library=owner.FieldSources();library.Remember(source);
        int initial=owner.World==null?0:Id(owner.World.Area.Id);
        Plan=existing==null?new AreaPlan():existing.Copy();
        if(existing==null){
            Plan.Select(initial==0 || initial>=1700?new[]{17,18}:initial/100==5?new[]{5}:initial/100==4?new[]{4}:new[]{15,2});
        }
        saved=Plan.Digest();
        Code=initial!=0 && Plan.Choice(initial).Include?initial:Plan.Selected().DefaultIfEmpty(1702).First();
        using(var stream=typeof(AreaPanel).Assembly.GetManifestResourceStream("Areas.xaml"))Window=(Window)XamlReader.Load(stream);
        Window.Resources=owner.Window.Resources;
        if(owner.Window.IsVisible)Window.Owner=owner.Window;
        Window.Width=Math.Min(Window.Width,SystemParameters.WorkArea.Width-12);
        Window.Height=Math.Min(Window.Height,SystemParameters.WorkArea.Height-28);
        Label("Title",source.Label);
        MakeList();BindView();BindAdjustments();
        Click("Mount",()=>Preset(5));Click("Seaway",()=>Preset(4));
        Click("All",()=>Preset(AreaCatalog.Stages));Click("Clear",()=>Preset());
        Click("Dunes",()=>Preset(17,18));Click("Hollows",()=>Preset(15,2));
        Click("Undo",()=>History(false));Click("Redo",()=>History(true));
        Click("Save",()=>Save());Click("Open",Open);Click("Export",Export);
        Click("Snapshot",Backup);Click("Match",Match);
        Click("Include",()=>Include(Code,On("Include")));
        Click("Regions",Summary);Click("Luma",Summary);
        Click("Companion",()=>BaseChoice(On("Companion"),Plan.KeepIce));
        Click("Ice",()=>BaseChoice(Plan.KeepSteppe,On("Ice")));
        Window.Closing+=(o,e)=>{if(busy || !Confirm())e.Cancel=true;};
        Window.Loaded+=delegate{Select(Code);};
        Label("Overlap","Check the intended overlay before switching sets.");Controls();
    }
    void MakeList(){
        var list=Find<StackPanel>("List");
        foreach(int s in new[]{5,17,18,4,15,2}){
            var all=new CheckBox{Content=AreaCatalog.Stage(s),Margin=new Thickness(2,13,0,4),FontWeight=FontWeights.SemiBold,
                ToolTip="Include or exclude this whole map"};
            groups.Add(s,all);list.Children.Add(all);
            Bind(all,()=>{
                var next=Plan.Copy();
                bool active=!next.Rooms.Where(r=>r.Code/100==s).All(r=>r.Include);
                foreach(var c in next.Rooms.Where(r=>r.Code/100==s))c.Include=active;
                if(active && s==4)next.KeepIce=false;
                Change(next,Code);
            });
            var row=new UniformGrid{Columns=3};
            list.Children.Add(row);
            foreach(int n in AreaCatalog.Rooms(s)){
                int id=100*s+n;
                string title=AreaCatalog.Stage(s)+"  "+n.ToString("00");
                var cell=new DockPanel{Margin=new Thickness(0,2,4,2)};
                var tick=new CheckBox{Margin=new Thickness(2,0,0,0),Width=19,ToolTip="Export "+title};
                var button=new ToggleButton{Content=n.ToString("00"),Padding=new Thickness(2,2,2,2),MinHeight=28,
                    ToolTip="Preview "+title};
                markers.Add(id,tick);tiles.Add(id,button);
                Bind(tick,()=>Include(id,tick.IsChecked==true));Bind(button,()=>Select(id));
                cell.Children.Add(tick);cell.Children.Add(button);row.Children.Add(cell);
            }
        }
    }
    void Include(int id,bool active){
        var next=Plan.Copy();next.Choice(id).Include=active;
        if(active && id/100==4)next.KeepIce=false;
        Change(next,Code);
    }
    internal void Preset(params int[] stages){
        var next=Plan.Copy();next.Select(stages);
        Change(next,next.Choice(Code).Include?Code:next.Selected().DefaultIfEmpty(Code).First());
    }
    void BaseChoice(bool steppe,bool ice){
        var next=Plan.Copy();next.KeepSteppe=steppe;next.KeepIce=ice;
        Change(next,Code);
    }
    void Summary(){
        int count=Plan.Selected().Length;
        string target=On("Luma")?"Luma3DS":"Azahar";
        Label("Count",count+" / "+AreaCatalog.Codes.Length);
        Label("Base",Plan.BaseName());
        Window.Title="Terrain sets   •   "+source.Game.Region+"   •   "+FlightExport.Revision+(Plan.Migrated?"   •   Updated from 0.10.x":"")+(Plan.Digest()!=saved?"   *":"");
        Find<Button>("Undo").IsEnabled=!busy && undo.Count>0;
        Find<Button>("Redo").IsEnabled=!busy && redo.Count>0;
        var b=Find<Button>("Export");
        b.IsEnabled=!busy && count>0 && Current!=null;
        b.Content="Export "+(On("Regions")?"3 regions":source.Game.Region)+"   /   "+target+"…";
    }
    void Controls(){
        syncing=true;
        try{
            foreach(var c in Plan.Rooms){
                markers[c.Code].IsChecked=c.Include;
                tiles[c.Code].IsChecked=c.Code==Code;
            }
            foreach(var group in groups){
                int k=AreaCatalog.Rooms(group.Key).Count(n=>Plan.Choice(group.Key*100+n).Include);
                group.Value.IsChecked=k>0;
                group.Value.Content=AreaCatalog.Stage(group.Key)+"   "+k+"/"+AreaCatalog.Rooms(group.Key).Length;
            }
            Check("Companion",Plan.KeepSteppe);Check("Ice",Plan.KeepIce);
            Find<CheckBox>("Ice").IsEnabled=!Plan.Selected().Any(k=>k/100==4);
            Check("Include",Choice.Include);
            AdjustmentState();
            Summary();
        }finally{syncing=false;}
    }
    // Publish a change only after the room can be rebuilt. A failed edit
    // must leave the last working scene, history and saved recipe intact.
    internal void Select(int code,bool preserve=false){Change(Plan,code,0,preserve);}
    internal void History(bool forward){
        var stack=forward?redo:undo;
        if(busy || stack.Count==0)return;
        var entry=stack.Peek();Change(entry.Item1,entry.Item2,forward?2:1);
    }
    async void Change(AreaPlan next,int code,int direction=0,bool preserve=false){
        if(busy)return;
        bool wait=false;
        try{
            var c=next.Choice(code);
            bool changed=Plan.Digest()!=next.Digest();
            bool switched=code!=Code;
            var preview=Current;
            var requested=c.Copy();requested.Include=true;
            bool rebuild=Current==null || Current.Key!=Bin.Json(requested.Fields());
            if(rebuild){
                wait=true;Busy(true,"Preparing "+AreaCatalog.Stage(code/100)+"   /   "+(code%100).ToString("00")+"…");
                string caption=null;
                preview=await Task.Run(()=>{
                    var nextRoom=new AreaPreview(source,requested);
                    var a=nextRoom.Fit;
                    caption=transferPreview.Inspect(source,a.Code,a.World,a.Physical,a.Place);
                    return nextRoom;
                });
                FlightText=caption;
                questRocks=transferPreview.QuestRocks;
            }
            if(direction==3){
                undo.Clear();redo.Clear();saved=next.Digest();
            }else if(direction!=0){
                (direction==2?redo:undo).Pop();
                (direction==2?undo:redo).Push(Tuple.Create(Plan,code));
            }else if(changed){
                undo.Push(Tuple.Create(Plan,Code));redo.Clear();
            }
            if(changed || direction==3)Label("Overlap","Check the intended overlay before switching sets.");
            Plan=next;Current=preview;Code=code;
            if(changed && rebuild || direction==3)Check("Original",false);
            if(switched || direction==3)DayReference=false;
            Controls();
            if(switched || direction==3 || !initialized){
                ClearFocus();
                if(!preserve)Frame(false);
                initialized=true;
            }else if(rebuild)Refocus();
            string message=Choice.Include?"Previewing the exported geometry. Double-click the floor to inspect its height.":
                "Preview only. Tick this room to include it in the export.";
            if(wait)Busy(false,message);else Label("Status",message);
            if(rebuild || switched || direction==3){
                tiles[Code].BringIntoView();host.Focus();Paint();
            }
        }catch(Exception e){
            if(wait)Busy(false,e.Message);Controls();Fail(e);
        }
    }
    bool Confirm(){
        if(saved==Plan.Digest())return true;
        var result=MessageBox.Show(Window,"Save this terrain set?","Unsaved changes",MessageBoxButton.YesNoCancel);
        return result==MessageBoxResult.No || result==MessageBoxResult.Yes && Save();
    }
    void Open(){
        var d=new OpenFileDialog{Filter="Terrain set|*.mhset"};
        if(d.ShowDialog(Window)!=true)return;
        var next=AreaPlan.Read(d.FileName);
        if(!Confirm())return;
        Change(next,next.Selected().DefaultIfEmpty(1702).First(),3);
    }
    bool Save(){
        try{
            var d=new SaveFileDialog{Filter="Terrain set|*.mhset",FileName="Terrain.mhset",DefaultExt=".mhset"};
            if(d.ShowDialog(Window)!=true)return false;
            library.Protect(d.FileName);Plan.Save(source,d.FileName);
            Plan.Migrated=false;saved=Plan.Digest();Summary();Label("Status","Saved   "+d.FileName);
            return true;
        }catch(Exception e){Fail(e);return false;}
    }
    string Folder(string caption,bool create){
        using(var d=new System.Windows.Forms.FolderBrowserDialog{Description=caption,ShowNewFolderButton=create}){
            return d.ShowDialog()==System.Windows.Forms.DialogResult.OK?d.SelectedPath:null;
        }
    }
    async void Export(){
        if(busy || Current==null || Plan.Selected().Length==0)return;
        var path=Folder("Choose a staging parent outside the game. A new folder will be created.",true);
        if(path==null)return;
        var plan=Plan.Copy();bool luma=On("Luma"),all=On("Regions");
        Busy(true,"Checking regional inputs…");
        var progress=new Progress<string>(s=>{if(busy)Label("Status",s);});
        try{
            var folder=await Task.Run(()=>new Output.AreaSession(source,library,plan,path,all,progress).Export(plan,luma));
            Busy(false,"Verified   "+folder);
            MessageBox.Show(Window,"Reopened the staged archives and ZIP. Nothing was installed.\n\n"+folder+
                "\n\nUse one matching map pack. Back up all overlapping files first."+FlightExport.Notice(folder),"Terrain sets");
        }catch(Exception ex){Busy(false,ex.Message);Fail(ex);}
    }
}
}
