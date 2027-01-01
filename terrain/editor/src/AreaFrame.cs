using System;
using System.Linq;

namespace Terrain {
sealed partial class AreaPanel {
    // Frame the edited sheet, not a backdrop or a second floor that happens
    // to be near the centre of the stage bounding box.
    internal static void FieldCamera(AreaPreview room,Camera c,out V old,out V edited){
        AreaFit a=room.Fit;
        float x=a.Reference.X,z=a.Reference.Z;
        c.Pitch=.74f;c.Distance=4250;c.Yaw=-.27f;
        if(a.Dunes){
            switch(a.Number){
                case 2:x=450;z=1100;c.Distance=6900;c.Yaw=.7f;c.Pitch=.94f;break;
                case 3:x=-120;z=-200;c.Distance=3530;c.Yaw=.09f;break;
                case 4:x=175;z=446;c.Distance=5260;c.Yaw=.64f;break;
                case 5:x=-650;z=-650;c.Distance=6180;c.Yaw=-.93f;c.Pitch=.88f;break;
                case 7:x=-370;z=2310;c.Distance=6100;c.Pitch=1.04f;break;
                case 10:x=-80;z=570;c.Distance=7080;c.Yaw=.21f;c.Pitch=1.05f;break;
            }
        }else if(a.Stage==5){
            x=a.Number==3?950:40;z=a.Number==3?-1700:-120;
            c.Yaw=a.Number==3?.18f:.08f;c.Pitch=a.Number==3?.95f:.86f;
            c.Distance=a.Number==3?7900:6200;
        }else if(a.Stage==4){
            x=a.Number==3?210:1050;z=a.Number==3?1650:1840;
            c.Distance=a.Number==3?5680:3180;c.Yaw=a.Number==3?.09f:-.38f;c.Pitch=a.Number==3?.81f:.55f;
        }else switch(a.Number){
            case 1:x=1200;z=560;c.Distance=2330;c.Yaw=.489f;c.Pitch=.489f;break;
            case 2:x=1340;z=100;c.Distance=3370;c.Yaw=-2.31f;break;
            case 3:x=-1450;z=380;c.Distance=1120;c.Yaw=.733f;c.Pitch=.297f;break;
            case 4:x=1560;z=-2390;c.Distance=1360;c.Yaw=2.72f;c.Pitch=.36f;break;
            case 5:x=0;z=-310;c.Distance=3580;c.Yaw=-.41f;break;
            case 6:x=-365;z=-695;c.Distance=1880;c.Pitch=.36f;c.Yaw=1.29f;break;
            case 7:x=35;z=105;c.Distance=4870;c.Yaw=.33f;break;
            case 8:x=-1760;z=-650;c.Distance=1950;c.Yaw=-1.065f;c.Pitch=.454f;break;
            case 9:x=140;z=-1240;c.Distance=3570;c.Yaw=-.68f;c.Pitch=.61f;break;
        }
        var p=new V(x,a.Datum,z);
        old=new V(x,a.Floor.At(p).Y,z);edited=new V(x,a.Final.At(p).Y,z);
        c.Pivot=edited;
    }

    static bool Blocked(Scene scene,Camera c,V p){
        c.Pivot=p;c.Set(120,100);
        var view=new Renderer{Cam=c};V hit;int vertex;
        foreach(Model model in new[]{scene.Surface}.Concat(scene.AreaPieces??new Model[0])){
            int i=view.Pick(model,60,50,out hit,out vertex);
            if(i>=0 && (hit-c.Eye).Length<c.Distance-145)return true;
        }
        return false;
    }
    static void FaceTarget(AreaPreview room,Camera c,V p){
        // Check the centre ray on the actual preview mesh. Try alternate
        // azimuths before reducing distance under a ceiling.
        float start=c.Yaw,distance=c.Distance;
        foreach(float scale in new[]{1f,.63f,.37f})foreach(int turn in new[]{0,1,-1,2,-2,3,-3,4}){
            c.Distance=distance*scale;
            c.Yaw=start+turn*(float)(Math.PI/4);
            if(!Blocked(room.After,c,p))return;
        }
        c.Yaw=start;c.Distance=distance;
    }
}
}
