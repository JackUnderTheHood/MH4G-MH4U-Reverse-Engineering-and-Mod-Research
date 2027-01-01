using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;

namespace Terrain {
// The export sheets and the editor share the same eye positions. The
// reference offset is a viewing aid for the original multi-level scene.
sealed class FieldDetail {
    public readonly int Room;
    public readonly string Name,Caption;
    public readonly V Eye;
    public readonly float Yaw,Pitch,Distance,ReferenceY;
    FieldDetail(int room,string name,string caption,float x,float y,float z,float yaw,float pitch,float distance,float shift){
        Room=room;Name=name;Caption=caption;Eye=new V(x,y,z);
        Yaw=yaw;Pitch=pitch;Distance=distance;ReferenceY=shift;
    }
    public V Target {
        get {
            float c=(float)Math.Cos(Pitch);
            return Eye+new V((float)Math.Sin(Yaw)*c,-(float)Math.Sin(Pitch),-(float)Math.Cos(Yaw)*c)*Distance;
        }
    }
    public Camera View(){
        return new Camera{Pivot=Target,Yaw=Yaw,Pitch=Pitch,Distance=Distance};
    }
    internal static readonly FieldDetail Reference=new FieldDetail(2,"Native bank","Reference ledge",260,280,170,2.7f,.18f,1080,0);
    static readonly FieldDetail[] views = {
        new FieldDetail(4,"Bridge","East slab and the walkable crossing",2250,75,-2030,-2.678f,.37f,685,0),
        new FieldDetail(4,"Deck","Both bridge sections from the west",-450,400,750,.91f,.30f,2050,0),
        new FieldDetail(4,"North lip","Jump edge facing the north side",-456,136,-1336,2.465f,.225f,940,-635),
        new FieldDetail(4,"South lip","Jump edge facing the south side",1725,137,868,-.821f,.225f,920,-370),
        new FieldDetail(4,"East step","The eastern bank",2100,81,-1660,1.17f,.18f,906,118),
        new FieldDetail(4,"West step","The western bank",-940,79,-1360,-3.04f,.18f,937,-1368),
        new FieldDetail(7,"East cliff","Rock above the eastern approach",780,8150,-1520,1.51f,-.205f,1560,-3510),
        new FieldDetail(7,"08 passage","The route to Area 08",70,8230,680,1.18f,-.10f,2190,-5057),
        new FieldDetail(7,"West cliff","The west wall near the gathering sites",-760,8190,305,-1.90f,-.143f,1360,-5080),
        new FieldDetail(7,"West step","Short west ledge",-1330,8280,-1220,-.16f,.18f,1060,-3550),
        new FieldDetail(7,"Court","Ground below the northern climb",50,9160,810,-.08f,.38f,3180,-3220),
        new FieldDetail(7,"South floor","Shadows on the raised southern ground",-180,8930,490,3.10f,.285f,3280,-4910),
        new FieldDetail(7,"East step","Short east ledge",755,8280,2350,3.04f,.18f,1060,-4920),
        new FieldDetail(8,"High wall","The wall below the ridge to Area 07",400,1250,280,-.721f,-.14f,2240,235),
        new FieldDetail(8,"West flat","The former tier toward Area 04",-395,1500,-140,-2.215f,.18f,2110,752),
        new FieldDetail(8,"Run-up","One low step in the central clearing",920,1420,1050,-.98f,.265f,1110,145),
        new FieldDetail(8,"Lower field","Light across the former tiers",1850,2180,1970,-.768f,.386f,3160,432),
        new FieldDetail(8,"Jump face","The central take-off",-40,1310,-625,3.1f,.18f,1000,785),
        new FieldDetail(9,"Root","Lower vine beside the nest",235,-60,680,-.5f,.07f,1717,167),
        new FieldDetail(9,"Foot","The opposite side at ground level",-930,-142,-1105,2.60f,.265f,615,146),
        new FieldDetail(9,"Clearing","The open field between the pillar and the nest",2240,61,-1350,-1.306f,.152f,2150,497),
        new FieldDetail(9,"Nest","The original nest, lip and water",510,112,-1375,-.946f,.264f,1710,81),
        new FieldDetail(9,"Pillar","The stone pillar above the lower floor",-570,24,224,.82f,-.14f,1230,382),
        new FieldDetail(9,"Vines","The climb below the upper path to Area 04",-570,-72,-467,-3.03f,-.17f,2180,168),
        new FieldDetail(9,"Rim","The approach to the nest from the east",1540,98,-2490,-1.35f,.244f,2180,279)
    };
    static readonly FieldDetail[] crossing={
        new FieldDetail(4,"Spans","West ramp and east rock from above",3050,2080,1450,-.715f,.554f,3490,-853),
        new FieldDetail(4,"Side","Both spans above the river bed",-518,792,-2705,2.45f,.215f,2435,-958),
        new FieldDetail(4,"East end","The high rock and the east panel",2997,1040,-2150,-2.235f,.255f,1390,-790),
        new FieldDetail(4,"West ramp","The western approach",-532,253,897,.82f,.146f,1336,-493),
        new FieldDetail(4,"Channel","The path underneath the spans",1955,42,-158,-.821f,.07f,1450,-837),
        new FieldDetail(4,"02 road","The raised approach facing Area 02",-2380,160,675,-1.862f,.147f,2200,-426),
        new FieldDetail(4,"02 bank","Fallen tree and roots beside the path to Area 02",-115,75,-350,-2.24f,-.075f,1000,0),
        new FieldDetail(4,"02 gate","Looking back from the Area 02 passage",-4950,95,1450,1.28f,.15f,1310,-1017),
        new FieldDetail(4,"East rock","The former point in the eastern soil",3890,68,-1040,.149f,.26f,740,-289),
        new FieldDetail(4,"North path","The soil facing the 09 passage",257,85,-2330,.115f,.235f,975,-1354),
        new FieldDetail(4,"02 landing","The return marker and the mouth of the passage",-3650,95,752,-2.13f,.18f,1235,-667)
    };
    static readonly FieldDetail[] ford={
        new FieldDetail(4,"Ford","Open crossing above the permanent bed",3050,2080,1450,-.715f,.64f,3490,-853),
        new FieldDetail(4,"Stream","The shallow channel seen from upstream",600,122,-1130,1.98f,.22f,1410,-842),
        new FieldDetail(4,"East bank","The former eastern support from ground level",2997,104,-2150,-2.235f,.18f,1390,-790),
        new FieldDetail(4,"West bank","The former western ramp from ground level",-532,100,897,.82f,.146f,1336,-493)
    };
    public static FieldDetail[] For(int n,bool raisedBridge=false,bool openFord=false){
        var room=views.Where(v=>v.Room==n);
        if(n==4 && openFord)return ford.Concat(crossing.Skip(5)).Concat(room.Where(v=>v.Name=="East step" || v.Name=="West step")).ToArray();
        if(n==4 && raisedBridge)return crossing.Concat(room.Where(v=>v.Name=="East step" || v.Name=="West step")).ToArray();
        return room.ToArray();
    }
}

sealed partial class FieldPanel {
    void DetailButtons(){
        var panel=Get<WrapPanel>("Details");
        panel.Children.Clear();
        panel.Visibility=Choice.Refined?Visibility.Visible:Visibility.Collapsed;
        if(!Choice.Refined)return;
        foreach(var view in FieldDetail.For(Layout.Number,Choice.RaisedBridge,Choice.OpenFord)){
            var button=new Button{Content=view.Name,ToolTip=view.Caption,Padding=new Thickness(7,4,7,4),
                Foreground=ColorOf(0x91E6CE),Margin=new Thickness(0,0,4,4)};
            button.Click+=delegate{
                if(Busy || Layout==null || Layout.Number!=view.Room || !Choice.Refined)return;
                ResetSite();face=fixedFace=-1;Selection(false);
                Tick("Original",false);Tick("Cutaway",false);
                if(Choice.RaisedBridge || Choice.OpenFord)Tick("Local",true);
                camera.Yaw=view.Yaw;originalY=view.ReferenceY;
                Look(view.Target,view.Distance,view.Pitch);
            };
            panel.Children.Add(button);
        }
    }
}
}
