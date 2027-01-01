using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;

namespace Terrain {
sealed partial class FieldPanel {
    int site=-1;
    float originalY;
    readonly Camera referenceCamera=new Camera();
    void DesignControls() {
        probe=null;
        var level=Layout.Level;bool flat=Preview.Flat;
        var toggle=Get<CheckBox>("LevelRoom");
        bool terraces=Project.IsTerrace;
        Get<Border>("DesignBlock").Visibility=Layout.Number==4 || Layout.Number==7 || terraces && FieldChoice.Bit(Choice.Area)!=0 && (Layout.Number!=9 || Project.HasClearing)?Visibility.Visible:Visibility.Collapsed;
        Get<StackPanel>("GradeBlock").Visibility=Get<StackPanel>("MarksBlock").Visibility=level==null?Visibility.Visible:Visibility.Collapsed;
        toggle.Content=Choice.OpenFord?"Open ford":terraces?LevelDesign.Title(Layout.Number):Layout.Number==7?"One flat floor":"Raise basin and 09";
        toggle.IsEnabled=Project.Revision!="0.5.0";
        Tick("LevelRoom",level!=null);
        Text("DesignHelp",!toggle.IsEnabled?"Use the 0.5.1 slope in Area 07 first.":
            (Layout.Number==7?"One floor at Y 8000. Move all three entrances with it.":"Fill the west channel to Y −200. Raise the 09 entrance to match.")+
            (level==null?(Choice.SyncItems?" Height sync stays active.":" This also enables gathering sync."):" Switch off to edit the original grade."));
        if(terraces){
            Text("DesignHelp",(Layout.Number==4?"Raised crossing and west channel. Two low edges.":Layout.Number==6?
                "Gentler trails from 05 and 08 to the pool.":Layout.Number==7?"Climb to 05 from the lower floor. Two short drops face the arena.":
                Layout.Number==9?"Level the clearing. Keep the original nest, pool, vine web, upper path and both drops from 05.":Project.HasRefit?"One short central step. The 07 ridge stays high.":"Low meadow and two short steps. The 07 ridge stays high.")+(level==null?" Enable to use this design.":" Turn off for local grading."));
        }
        Get<CheckBox>("RampLayer").Visibility=Choice.Trail && Layout.Number!=9?Visibility.Visible:Visibility.Collapsed;
        if(Choice.Trail){
            if(Choice.OpenFord)Text("DesignHelp","Permanent level river bed. Keep the stream, both low banks and the road to 02. No bridge.");
            else if(Choice.RaisedBridge)Text("DesignHelp","Original bridge clearance over a level bed. Level road to 02. Two low bank steps.");
            else if(Choice.BridgeAndShade)Text("DesignHelp",Layout.Number==4?
                "Two jump edges on the bridge, sloped ends and two low banks. R shows the alternate ground path.":
                (Layout.Number==7?"Two low steps and the climb to 05.":"One central step and the ridge to 07.")+
                " Textured view previews the adjusted ground shading. R shows the alternate path.");
            else Text("DesignHelp",Layout.Number==9?"Root seated below the web. Keep the nest, water and both drops from 05.":
                (Layout.Number==4?"Supported crossing and two curved banks.":Layout.Number==7?"Two curved steps. Keep the climb to 05.":
                 "One central step. Keep the ridge to 07.")+" Area 02 profile with a 100-unit rise. R shows the second ground path.");
        }
        Text("SelectionTitle",level!=null?"INSPECT SURFACE":"LOCAL TARGETS");
        Text("FloorTitle",Choice.Terraced?"GROUND   /   BEFORE → AFTER":flat?"SINGLE FLOOR":"NATIVE FLOOR   /   BEFORE → AFTER");
        Get<StackPanel>("Spans").Visibility=Choice.RaisedBridge?Visibility.Visible:Visibility.Collapsed;
        DetailButtons();
        var focus=Get<Button>("Hotspot");
        focus.Content=Choice.OpenFord?"View ford":Choice.Terraced?(Layout.Number==4?"View crossing":Layout.Number==6?"View pool trails":flat?"View north wall":Layout.Number==9?"View lower floor":"View meadow"):level==null?"Focus a changed slope":flat?"View former climb":"View raised basin";
        if(level!=null){
            focus.IsEnabled=true;
            int moved=Layout.Gates.Count(a=>a.Arrival && level.Moves(a.Peer));
            if(Choice.Terraced){
                if(Layout.Number==9)Text("Stats",String.Format("Clearing   Y {0:0}    ·    0°\n461 flat    ·    43 at rim\n296 nest faces held\n530 web faces held",level.Height));
                else Text("Stats",String.Format("≤10°    {0:0.0}% → {1:0.0}%\nMean    {2:0.0}° → {3:0.0}°\n{4}",
                    Stats.Before,Stats.After,Stats.MeanBefore,Stats.MeanAfter,
                    flat?"Shelf   +1260  /  toward 05":Layout.Number==4?(level.LevelRoad?"Bed and 02 road   Y −200":level.BridgeAndShade?"Deck   Y −100   /   2 jump edges":level.Trail?"Deck   Y −183 to −88":"Bridge  near Y −170"):
                    Layout.Number==8?"Floor   near Y 1030":"Pool    original waterline"));
                Get<TextBlock>("Sector").Visibility=Visibility.Collapsed;
            }else if(flat)Text("Stats",String.Format("Height     Y {0:0}\nSlope      0°\nTriangles  {1} connected\nArrivals   04  /  05  /  08",level.Height,level.Floor.Faces.Length));
            else {
                Text("Stats",String.Format("≤10°    {0:0.0}% → {1:0.0}%\nMean    {2:0.0}° → {3:0.0}°\n09      Y {4:0} → {5:0}\n02, 07 and 08 held",
                    Stats.Before,Stats.After,Stats.MeanBefore,Stats.MeanAfter,Layout.Gates.Single(a=>a.Arrival && a.Peer==9).Position.Y,level.Height));
                Get<TextBlock>("Sector").Visibility=Visibility.Collapsed;
            }
            Text("Status",Choice.Area+"   /   "+(Choice.Terraced?level.Name:flat?"One connected floor":"Raised basin")+"    ·    "+moved+
                (moved==1?" gate pair":" gate pairs")+" moved    ·    "+Layout.Gathering.Changed+" item positions moved    ·    Gameplay pending");
        }
        var g=Layout.Gathering;
        Get<StackPanel>("LegacySites").Visibility=Project.Revision=="0.5.1"?Visibility.Visible:Visibility.Collapsed;
        bool available=g!=null && g.Sites.Count>0;
        Get<StackPanel>("GatherPanel").Visibility=available?Visibility.Visible:Visibility.Collapsed;
        var review=Get<WrapPanel>("ReviewSites");review.Children.Clear();
        if(!available){site=-1;return;}
        foreach(var point in g.Sites.Where(q=>q.Review)){
            int id=g.Sites.IndexOf(point);
            var b=new Button{Content=point.Label+(point.Basis.StartsWith("K00")?"   K00":Layout.Number==4?(Choice.OpenFord?"   Ford":"   Bridge"):
                point.Basis.StartsWith("East")?"   East":"   Check"),ToolTip=point.Basis+"   /   Verify in game",
                Padding=new Thickness(6,3,6,3),Margin=new Thickness(0,0,4,3),Foreground=ColorOf(0xFFCE8B)};
            b.Click+=delegate{if(!Busy)ShowSite(id);};review.Children.Add(b);
        }
        Text("ItemSummary",String.Format("{0} of {1} heights adjusted. Rewards held. Click a dot or label for its height.",g.Changed,g.Sites.Count));
        SiteText();
    }
    void SiteText(){
        Text("RangeDetail","");
        if(Layout==null || Layout.Gathering==null || site<0){Text("SiteDetail","");return;}
        var s=Layout.Gathering.Sites[site];
        RangeText(s);
        Text("SiteDetail",String.Format("{0}    ·    Y {1:0.0} → {2:0.0}\n{3}   /   {4}",s.Label,s.Original.Y,s.Position.Y,s.Category,
            Layout.Number==4 && s.Label=="G2.3"?(Choice.Terraced?"Raised crossing":"Lower floor"):s.Basis)+(s.Review?"\nCheck this site in game.":""));
    }
    void ResetSite(){ClearActor();site=-1;probe=null;SiteText();}
    void FocusSite(int step) {
        if(Layout==null || Layout.Gathering==null)return;
        var points=Layout.Gathering.Sites;
        if(points.Count==0)return;
        // Visit the displaced sites first. Keep the native identifiers visible.
        var list=Enumerable.Range(0,points.Count).OrderByDescending(i=>points[i].Changed)
            .ThenBy(i=>i).ToList();
        int i0=site<0?(step>0?-1:0):list.IndexOf(site);
        ShowSite(list[(i0+step+list.Count)%list.Count]);
    }
    internal bool PickSite(Point at,bool before) {
        if(!On("ItemPins") || Layout==null || Layout.Gathering==null)return false;
        // A visible label remains usable when two anchors project to the same pixel.
        foreach(var marker in itemLabels)
            if(marker.Id>=0 && marker.Before==before && marker.Box.Contains(at)){
                ShowSite(marker.Id);return true;
            }
        int match=-1;double distance=12;
        var points=Layout.Gathering.Sites;
        for(int i=0;i<points.Count;i++){
            Point? q=ToScreen(before?points[i].Original:points[i].Position,before);
            if(!q.HasValue || q.Value.X<0 || q.Value.X>fieldHost.ActualWidth ||
                q.Value.Y<0 || q.Value.Y>fieldHost.ActualHeight || (q.Value-at).Length>=distance)continue;
            if(On("Split") && (q.Value.X<fieldHost.ActualWidth*fraction)!=before)continue;
            distance=(q.Value-at).Length;match=i;
        }
        if(match<0)return false;
        ShowSite(match);return true;
    }
    void ShowSite(int index) {
        ClearActor();Tick("ActorPins",false);
        site=index;probe=null;
        var s=Layout.Gathering.Sites[site];
        Tick("ItemPins",true);
        if(s.Basis.StartsWith("K00"))Tick("Local",true);
        face=fixedFace=-1;Selection(false);SiteText();
        if(On("Split"))fraction=.36;
        var p=s.Position;
        camera.Yaw=(float)Math.Atan2(p.X,-p.Z);
        bool bridge=Layout.Number==4 && s.Label=="G2.3";
        camera.Distance=bridge?(Choice.Terraced?980:440):1350;camera.Pitch=bridge?(Choice.Terraced?.62f:.22f):.54f;
        if(bridge)camera.Yaw=1.75f;
        if(Layout.Number==9 && Choice.Terraced){
            Tick("Cutaway",s.After<0);
            if(!s.Changed)Tick("Local",true);
        }
        camera.Pivot=p;originalY=s.Original.Y-p.Y;
        fieldHost.Focus();Paint();Get<TextBlock>("RangeDetail").UpdateLayout();Get<TextBlock>("RangeDetail").BringIntoView();
    }
    void LookAtDesign() {
        ResetSite();face=fixedFace=-1;Selection(false);
        if(Choice.Terraced){
            if(Layout.Number==7){camera.Yaw=.06f;originalY=-1280;Look(new V(100,8580,-4780),2400,.27f);}
            else if(Choice.RaisedBridge || Choice.OpenFord){
                var v=FieldDetail.For(4,Choice.RaisedBridge,Choice.OpenFord).First();
                Tick("Local",true);Tick("Cutaway",false);
                camera.Yaw=v.Yaw;originalY=v.ReferenceY;Look(v.Target,v.Distance,v.Pitch);
            }
            else if(Layout.Number==4){camera.Yaw=-.58f;originalY=-570;Look(new V(1050,-145,-925),2700,.63f);}
            else if(Layout.Number==6){camera.Yaw=-.72f;originalY=200;Look(new V(1450,100,900),5150,.95f);}
            else if(Layout.Number==9){
                var v=FieldDetail.For(9).Single(x=>x.Name=="Vines");
                Tick("Cutaway",false);
                camera.Yaw=v.Yaw;originalY=v.ReferenceY;Look(v.Target,v.Distance,v.Pitch);
            }
            else{camera.Yaw=-.30f;originalY=190;Look(new V(-460,1120,580),3100,.59f);}
        }else if(Preview.Flat){
            camera.Yaw=-.16f;originalY=5160-LevelFloor.Y;
            Look(new V(0,8110,-1660),2180,.35f);
        }else{
            camera.Yaw=.72f;originalY=-1140;
            Look(new V(-1620,-140,-1260),1060,.30f);
        }
    }
    void SyncReference(){
        bool focus=actor>=0 && On("Split");
        camera.CenterX=focus?(float)((fraction+1)*.5):.5f;
        referenceCamera.CenterX=focus?(float)(fraction*.5):.5f;
        if(!focus && originalY==0 && originalZ==0){OriginalView.Cam=camera;return;}
        referenceCamera.Yaw=camera.Yaw;referenceCamera.Pitch=camera.Pitch;
        referenceCamera.Distance=camera.Distance;
        referenceCamera.Pivot=camera.Pivot+new V(0,originalY,originalZ);
        OriginalView.Cam=referenceCamera;
    }
}
}
