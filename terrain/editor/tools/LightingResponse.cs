using System;
using System.Globalization;
using System.Linq;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using System.Windows;

namespace Terrain {
static partial class FieldSheets {
    static int Tone(int p){return ((p>>16)&255)+2*((p>>8)&255)+(p&255);}
    // Use the same 16 cameras as the release sheets, at full resolution.
    // Keep only the lower 1,200 x 288 centre for exposure measurements.
    public static int LightingResponse(string directory){
        try{
            Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
            new Application();
            var source=Source.Default(Profile.All[0]);
            string dest=Path.GetFullPath(directory);
            Output.Guard(source,dest);
            Bin.Check(!Directory.Exists(dest) && !File.Exists(dest),"Choose a new test directory");
            var project=FieldProject.Adaptive(4,6,7,8,9);
            var rows=new List<object>();
            var settings=new[]{LightOptions.Off,new LightOptions(true,0,0,65),
                new LightOptions(true,80,-4,65),new LightOptions(true,80,-2,65),
                LightOptions.Default,new LightOptions(true,80,2,65),new LightOptions(true,80,4,65),
                new LightOptions(true,80,0,0),new LightOptions(true,80,0,100),
                new LightOptions(true,40,0,65),new LightOptions(true,100,0,65),LightOptions.Default};
            foreach(var choice in project.Areas.Where(q=>q.Include)){
                var layout=FieldLayout.Open(source,choice);
                var light=layout.Lighting;
                var field=new FieldPreview(layout){TerrainOnly=false};
                var digest=light.Digest();
                var original=light.Colors.ToArray();
                int shadeChanges=0;
                foreach(var view in Shots(layout.Number)){
                    var records=new List<object>();
                    var renderer=new Renderer{Field=field,Cam=view.Item2,ShowGround=false,HideSelection=true};
                    float[] depth=null;
                    int[] first=null,normal=null,unshaded=null;
                    long previous=0;
                    for(int j=0;j<settings.Length;j++){
                        light.Options=settings[j];
                        renderer.Render(layout.World,1236,600);
                        var pixels=renderer.Pixels;
                        if(j==0){first=pixels.ToArray();depth=renderer.Depth.ToArray();}
                        else Bin.Check(depth.SequenceEqual(renderer.Depth),"Exposure changed depth");
                        if(j==1)Bin.Check(first.SequenceEqual(pixels),"Zero strength preview mismatch");
                        if(j==4)normal=pixels.ToArray();
                        if(j==7)unshaded=pixels.ToArray();
                        if(j==8)shadeChanges+=pixels.Where((v,i)=>v!=unshaded[i]).Count();
                        if(j==settings.Length-1)
                            Bin.Check(pixels.SequenceEqual(normal) && light.Digest()==digest &&
                                original.SequenceEqual(light.Colors),"Slider accumulation");
                        int dark=0,high=0,white=0,changed=0;
                        long sum=0;
                        for(int y=312;y<600;y++)for(int x=18;x<1218;x++){
                            int k=y*1236+x,l=Tone(pixels[k]);
                            sum+=l;
                            if(l<=15*4)dark++;
                            if(l>=235*4)high++;
                            if(l==255*4)white++;
                            if(pixels[k]!=first[k])changed++;
                        }
                        if(j>=3 && j<=6){
                            Bin.Check(sum>previous,"Exposure did not increase in "+choice.Area+" "+view.Item1);
                        }
                        previous=sum;
                        records.Add(new{control=settings[j].Pack(),changed=changed,mean=sum/(4.0*1200*288),
                                        nearBlack=dark,highlight=high,white=white});
                    }
                    rows.Add(new{area=choice.Area,camera=view.Item1,variants=records});
                }
                Console.WriteLine("{0}   {1} visible shadow differences across the room views",choice.Area,shadeChanges);
            }
            Bin.Check(rows.Count==16,"Incomplete view coverage");
            Directory.CreateDirectory(dest);
            string exe=typeof(FieldProject).Assembly.Location;
            File.WriteAllText(Path.Combine(dest,"controls.json"),Bin.Json(new{
                scope="Full resolution editor views. 345600 pixels in each lower crop. No gameplay comparison.",
                editorSha256=Bin.Hash(File.ReadAllBytes(exe)),views=rows}));
            Console.WriteLine("PASS   16 cameras, 12 settings per camera, constant depth and exact reset");
            return 0;
        }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
}
