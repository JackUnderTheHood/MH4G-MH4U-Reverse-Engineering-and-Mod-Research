using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;

namespace Terrain {
sealed partial class FieldPanel {
    MonsterBook book;
    MonsterPoint[] routes;
    FieldLayout lastMonsterLayout;
    bool hasWall,updatingMonster;
    float originalZ;
    MonsterGroup[] groups=new MonsterGroup[0];
    int actor=-1;
    sealed class MonsterGroup {
        public MonsterPoint First;
        public string Label,Members;
        public override string ToString(){return Label;}
    }
    // English names from the regional text tables. Preserve the species
    // numbers for variants which share a display name.
    static string Species(int i){
        switch(i){
            case 1:return "Rathian"; case 2:return "Rathalos";case 3:return "Pink Rathian";
            case 4:return "Azure Rathalos";case 5:return "Gold Rathian";case 6:return "Silver Rathalos";
            case 7:return "Yian Kut-Ku";case 8:return "Blue Yian Kut-Ku";case 9:return "Gypceros";
            case 10:return "Purple Gypceros";case 11:case 121:return "Tigrex";case 12:return "Brute Tigrex";
            case 15:return "Great Jaggi";case 17:return "Congalala";case 18:return "Emerald Congalala";
            case 19:case 45:case 112:return "Rajang";case 20:return "Kecha Wacha";
            case 25:return "Seltas";case 26:return "Seltas Queen";case 28:case 97:return "Gore Magala";
            case 29:return "Shagaru Magala";case 42:case 43:case 113:return "Deviljho";
            case 50:return "Gargwa";case 52:return "Aptonoth";case 53:return "Popo";case 56:return "Jaggi";
            case 57:return "Jaggia";case 64:return "Kelbi";case 65:return "Felyne";
            case 66:return "Melynx";case 67:return "Altaroth";case 68:return "Bnahabra";
            case 73:return "Konchu";case 80:return "Molten Tigrex";case 81:return "Rock";
            case 88:case 122:return "Seregios";case 90:return "Ash Kecha Wacha";
            case 94:return "Desert Seltas";case 95:return "Desert Seltas Queen";case 103:return "Chameleos";
            default:return "EM "+i.ToString("000");
        }
    }
    void BindMonsters(){
        Bind("ActorPins",()=>{if(!On("ActorPins"))ClearActor();Paint();});
        Bind("NextActor",()=>CycleActor(1));Bind("PrevActor",()=>CycleActor(-1));
        Get<ComboBox>("ActorFilter").SelectionChanged+=delegate{
            if(!updatingMonster && !Busy){FilterActors();Paint();}
        };
        Get<ComboBox>("ActorList").SelectionChanged+=delegate{
            if(!updatingMonster && !Busy)InspectActor(Get<ComboBox>("ActorList").SelectedIndex);
        };
    }
    void ClearActor(){
        updatingMonster=true;
        Get<ComboBox>("ActorList").SelectedIndex=-1;
        updatingMonster=false;
        actor=-1;originalZ=0;
        Text("ActorDetail","");
    }
    void ActorControls(){
        var pane=Get<StackPanel>("ActorPanel");
        bool show=Choice.Clearance && Layout!=null && Layout.Level!=null;
        pane.Visibility=show?Visibility.Visible:Visibility.Collapsed;
        var tools=Get<StackPanel>("ActorTools");
        tools.Visibility=Visibility.Collapsed;
        ClearActor();
        groups=new MonsterGroup[0];
        if(!show)return;
        if(!Choice.Monsters){
            Text("ActorSummary","Heights are not linked. Enable Sync monster heights before export.");
            return;
        }
        try{
            if(book==null)book=new MonsterBook(Source);
            if(lastMonsterLayout!=Layout || hasWall!=Choice.Seltas){
                routes=book.Resolve(Layout,Choice.Seltas);
                var room=Source.Flights==null?null:
                    FlightRoom.Measure(Source,100+Layout.Number,Layout.World,Layout.Level.Physical,routes);
                Text("FlightY",room==null?FlightPreview.Missing:room.Caption);
                Get<TextBlock>("FlightY").ToolTip=room==null?FlightPreview.Missing:room.TransferTip;
                lastMonsterLayout=Layout;hasWall=Choice.Seltas;
            }
            int large=routes.Count(p=>!p.Record.Target && p.Record.Role!="Small");
            int small=routes.Count(p=>p.Record.Role=="Small");
            Text("ActorSummary",String.Format("{0} of {1} records moved\n{2} large   /   {3} small   /   {4} targets",
                routes.Count(p=>p.Changed),routes.Length,large,small,routes.Length-large-small));
            int review=routes.Count(p=>p.Review || p.ReviewGround);
            if(review>0)Text("ActorSummary",Get<TextBlock>("ActorSummary").Text+
                "\nReview floor heights   /   "+review);
            tools.Visibility=Visibility.Visible;
            updatingMonster=true;
            var filter=Get<ComboBox>("ActorFilter");
            filter.Items.Clear();
            filter.Items.Add("Boss and invader spawns");
            filter.Items.Add("Small actors and rocks");
            filter.Items.Add("Indexed area targets");
            if(Choice.Seltas)filter.Items.Add("Seltas wall targets");
            if(review>0)filter.Items.Add("Review floor heights");
            if(routes.Any(t=>t.Record.QuestRock))filter.Items.Add(RockFilter);
            filter.SelectedIndex=large>0?0:Choice.Seltas?3:1;
            updatingMonster=false;
            FilterActors();
        }catch(Exception e){
            updatingMonster=false;tools.Visibility=Visibility.Collapsed;
            Text("ActorSummary",e.Message);
        }
    }
    const string RockFilter="Quest rocks";
    void FilterActors(){
        ClearActor();
        var filter=Get<ComboBox>("ActorFilter");
        int mode=filter.SelectedIndex;
        bool rocks=Equals(filter.SelectedItem,RockFilter);
        bool review=mode==(Choice.Seltas?4:3);
        var selection=routes.Where(p=>rocks?p.Record.QuestRock:review?(p.Review || p.ReviewGround):mode==3?p.Record.Wall:mode==2?p.Record.Target:
            mode==1?p.Record.Role=="Small":!p.Record.Target && p.Record.Role!="Small");
        // Repeated rows in different quests share a marker. Different
        // target indices stay distinct even when their coordinates agree.
        groups=selection.GroupBy(p=>new{p.Record.Species,p.Record.Role,p.Record.Point,
            Slot=p.Record.Target?p.Record.Index:-1}).OrderBy(g=>Species(g.Key.Species),StringComparer.Ordinal)
            .ThenBy(g=>g.Key.Species).ThenBy(g=>g.Key.Slot).ThenBy(g=>g.Key.Role,StringComparer.Ordinal)
            .Select(g=>new MonsterGroup{First=g.First(),Members=String.Join(", ",g.Select(v=>v.Record.File.Leaf).Distinct()),
                Label=rocks?"Rock   /   "+g.First().Record.File.Leaf+"   /   Y "+g.Key.Point.Y.ToString("0.0"):Species(g.Key.Species)+(g.Key.Slot<0?"  /  "+g.Key.Role:"  /  "+g.Key.Species.ToString("000")+"."+g.Key.Slot)})
            .ToArray();
        updatingMonster=true;
        var list=Get<ComboBox>("ActorList");list.ItemsSource=groups;list.SelectedIndex=-1;
        updatingMonster=false;
        Get<Button>("NextActor").IsEnabled=Get<Button>("PrevActor").IsEnabled=list.IsEnabled=groups.Length>0;
        Text("ActorDetail",groups.Length==0?"No stock spawns of this type.":"Choose a point or use Next. Targets can exist without a quest spawn.");
    }
    void CycleActor(int step){
        if(groups.Length>0)InspectActor((groups.Length+(actor<0?(step>0?-1:0):actor)+step)%groups.Length);
    }
    void InspectActor(int index){
        if(index<0 || index>=groups.Length || Layout==null)return;
        ResetSite();Tick("ItemPins",false);Tick("ActorPins",true);
        var entry=groups[index];var p=entry.First;var r=p.Record;
        updatingMonster=true;actor=index;Get<ComboBox>("ActorList").SelectedIndex=index;updatingMonster=false;
        bool wall=r.Wall && Choice.Seltas;
        face=fixedFace=-1;Selection(false);
        string detail=String.Format("{0} / {1}    EM {2:000}   ·   {3}\nY   {4:0.0} → {5:0.0}\n{6}",
            index+1,groups.Length,r.Species,r.Target?"Target "+r.Index:r.Role,r.Point.Y,p.Result.Y,
            wall?"North wall   /   rest candidate":String.Format("Ground   {0:0.0} → {1:0.0}   {2}",p.OldY,p.NewY,p.Surface));
        detail+=String.Format("\nShell Y   {0} → {1}",p.OldShell.HasValue?p.OldShell.Value.ToString("0.0"):"—",
            p.NewShell.HasValue?p.NewShell.Value.ToString("0.0"):"—");
        if(r.QuestRock)detail+=String.Format("\nRock offset   {0:+0.00;-0.00;0} → {1:+0.00;-0.00;0}",r.Point.Y-p.OldY,p.Result.Y-p.NewY);
        if(p.Review)detail+=p.OldShell.HasValue && p.OldShell.Value>r.Point.Y+100?
            "\nShell above Y + 100 in both versions":"\nCheck this alternate floor";
        if(p.ReviewGround)detail+=p.OldY>r.Point.Y+100?
            "\nGround above Y + 100 in both versions":"\nCheck this primary floor";
        Text("ActorDetail",detail+"\n"+(entry.Members.Length<=30?entry.Members:entry.Members.Substring(0,26)+"…"));
        Get<TextBlock>("ActorDetail").ToolTip=detail+"\n"+p.Method+
            "\nShell Y is the nearest alternate floor. A surface above Y + 100 can be outside a downward query."+
            "\nA marker can be below a roof or part of a scripted route. Check in game.\n"+entry.Members;
        Tick("Local",true);
        if(Layout.Number==9 && Choice.Terraced)Tick("Cutaway",p.NewY<0 && p.Result.Y<0);
        if(On("Split"))fraction=.5;
        originalY=r.Point.Y-p.Result.Y;
        originalZ=r.Point.Z-p.Result.Z;
        camera.Yaw=wall?.08f:(float)Math.Atan2(p.Result.X,-p.Result.Z);
        float distance=wall?2000:r.Role=="Small"?1520:2550;
        Look(p.Result,Math.Max(distance,(p.Result.Y-p.NewY)*2.4f),wall?.20f:PlacementPitch(p));
        Get<TextBlock>("ActorDetail").BringIntoView();
    }
    float PlacementPitch(MonsterPoint point){
        return Layout.Number==4 && point.Record.Point.Y< -900?1.04f:.68f;
    }
    internal bool PickActor(Point p,bool before){
        if(!On("ActorPins"))return false;
        var best=itemLabels.FirstOrDefault(v=>v.Before==before && v.Id<=-2 && v.Box.Contains(p));
        if(best==null)best=itemLabels.Where(v=>v.Before==before && v.Id<=-2 && (v.Anchor-p).Length<10)
            .OrderBy(v=>(v.Anchor-p).Length).FirstOrDefault();
        if(best==null)return false;
        InspectActor(-2-best.Id);return true;
    }
    void ActorMarkers(List<Pin> pins,Rect region,bool before){
        if(!On("ActorPins") || groups.Length==0 || Layout!=lastMonsterLayout || !Choice.Monsters)return;
        var shown=new HashSet<V>();
        // The focused marker wins if multiple species share a location.
        for(int j=0;j<groups.Length;j++){
            int i=actor<0?j:(actor+j)%groups.Length;
            var p=groups[i].First;
            V v=before?p.Record.Point:p.Result;
            if(!shown.Add(v))continue;
            Point? at=ToScreen(v,before);
            if(!at.HasValue || !region.Contains(at.Value))continue;
            pins.Add(new Pin{Id=-2-i,Before=before,Name=Species(p.Record.Species)+
                (i==actor?"   Y "+v.Y.ToString("0"):""),Anchor=at.Value,Priority=i==actor?-1:4,
                Tint=i==actor?0xFFF2D2:p.Record.Target?0xC5A8FF:0xFFB079,
                DotOnly=i!=actor && (actor>=0 || groups.Length>16)});
        }
    }
}
}
