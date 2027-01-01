using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
namespace Terrain {
    static class Restore {
        static byte[] Shell(Source source, int stage, byte[] input) {
            // Recreate the pre-encoding mesh. This preserves native planes, edge
            // flags and paired broad-phase boxes on faces that return to stock.
            var fit=new AreaFit(source,stage*100+4);
            var c=fit.World.Layers["w00-shell"];
            string member=c.Member.Leaf;
            var arc=new Arc(input);
            var target=arc.Find(Entry.SBC,member);
            Bin.Check(c.EncodeField(levelRoom:true,areaSet:true).SequenceEqual(arc.Raw(target)),"Predecessor mesh mismatch");
            var all=Enumerable.Range(0,c.Faces.Length).Where(i=>c.Kind(i)==128 && c.Material(i)==0).ToArray();
            var nodes=new HashSet<int>(all.SelectMany(i=>new[]{c.Faces[i].A,c.Faces[i].B,c.Faces[i].C}));
            var moved=nodes.Where(i=>!c.Points[i].Equals(c.Original[i])).OrderBy(i=>i).ToArray();
            Bin.Check(all.Length==93 && moved.SequenceEqual(new[]{353,355,359,361,377}),"Unrecognized underside");
            var touched=Enumerable.Range(0,c.Faces.Length).Where(i=>Enumerable.Range(0,3).Any(j=>moved.Contains(c.Faces[i][j]))).ToArray();
            Bin.Check(touched.Length==13 && touched.All(all.Contains),"Underface shares a modified support");
            foreach(int j in moved)c.Points[j]=c.Original[j];
            byte[] output=c.EncodeField(levelRoom:true,areaSet:true);
            var read=Collision.InspectField(output,c.Member);
            foreach(int i in all){
                int at=c.FaceAt+i*32;
                Bin.Check(output.Skip(at).Take(32).SequenceEqual(c.Bytes.Skip(at).Take(32)),"Underface metadata");
                int box=c.FaceBoxes[i];
                Bin.Check(output.Skip(box).Take(32).SequenceEqual(c.Bytes.Skip(box).Take(32)),"Underface AABB");
            }
            Bin.Check(read.Faces.SequenceEqual(c.Faces) && read.Points.SequenceEqual(c.Points),"Reopen mesh");
            return arc.WriteAreas(new Dictionary<Entry,byte[]>{{target,output}});
        }
        static byte[] Seams(byte[] raw,byte[] input,byte[] stage,string room,int expected) {
            var native=new Arc(raw);
            var change=new Arc(input);
            var ceiling=new Arc(stage);
            var knots=new HashSet<V>();
            foreach(var layer in new[]{"g00","g00-shell"}){
                var entry=ceiling.Find(Entry.SBC,room+"d-a-"+layer);
                var col=Collision.InspectField(ceiling.Raw(entry),entry);
                for(int i=0;i<col.Faces.Length;i++)
                    if(new[]{128,144,148,156}.Contains(col.Kind(i)) || new[]{39,40}.Contains(col.Material(i)))
                        for(int j=0;j<3;j++)knots.Add(col.Original[col.Faces[i][j]]);
            }
            var edits=new Dictionary<Entry,byte[]>();
            int count=0;
            foreach(var target in change.Entries.Where(e=>e.Type==Entry.MOD)){
                var entry=native.Entries.Single(e=>e.Id==target.Id);
                var a=native.Raw(entry);var b=change.Raw(target);
                if(a.SequenceEqual(b))continue;
                var model=new Model(a,entry);
                var after=new Model(b,target);
                Bin.Check(a.Length==b.Length && after.Offset.SequenceEqual(model.Offset),"Unrecognized MOD layout");
                int touched=0;
                for(int j=0;j<model.Original.Length;j++){
                    if(!knots.Contains(model.Original[j]))continue;
                    Bin.Check(after.Original[j].Equals(model.Original[j]),"Moved web contact");
                    int pos=model.Offset[j]+12;
                    if(a[pos]==b[pos] && a[pos+1]==b[pos+1] && a[pos+2]==b[pos+2])continue;
                    Array.Copy(a,pos,b,pos,3);
                    touched++;
                }
                if(touched!=0){edits.Add(target,b);count+=touched;}
            }
            Bin.Check(count==expected,"Unexpected normal count "+room+" "+count);
            return change.WriteAreas(edits);
        }
        static void Save(string folder,string key,byte[] d){
            using(var f=File.Open(Path.Combine(folder,key+".arc"),FileMode.CreateNew))f.Write(d,0,d.Length);
        }
        static byte[] Read(string root,string key){return File.ReadAllBytes(Path.Combine(root,key+".arc"));}
        [STAThread] static int Main(string[] args){
            try {
                foreach(var prof in Profile.All){
                    var s=Source.Default(prof);
                    var root=Path.Combine(args[0],prof.Region);
                    string old=Path.Combine(root,"stock"),pre=Path.Combine(root,"input"),output=Path.Combine(root,"output");
                    Directory.CreateDirectory(output);
                    foreach(int stage in new[]{2,15}){
                        string key="m"+stage.ToString("00");
                        Save(output,key,Shell(s,stage,Read(pre,key)));
                    }
                    foreach(string key in new[]{"m01a09","m02a04","m15a04"})
                        Save(output,key,Seams(Read(old,key),Read(pre,key),Read(old,key.Substring(0,3)),key,key=="m01a09"?17:key=="m02a04"?5:6));
                    Console.WriteLine(prof.Region+" web underside and seam checks passed");
                }
                return 0;
            }catch(Exception e){Console.Error.WriteLine(e.ToString());return 1;}
        }
    }
}
