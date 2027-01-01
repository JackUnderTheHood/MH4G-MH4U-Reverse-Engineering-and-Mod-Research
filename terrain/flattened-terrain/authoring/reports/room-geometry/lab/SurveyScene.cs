using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;

namespace Terrain {
    // Private preview data only. A scene is already in the coordinates of
    // its entry room. Materials and alpha rules come from the desktop editor.
    static class SurveyScene {
        static readonly List<byte[]> Maps = new List<byte[]>();
        static readonly Dictionary<Texture,int> Seen = new Dictionary<Texture,int>();
        static readonly Dictionary<string,int> Content = new Dictionary<string,int>();
        static readonly List<byte[]> Scenes = new List<byte[]>();

        static int Map(Texture t) {
            if(t==null)return -1;
            int code;
            if(Seen.TryGetValue(t,out code))return code;
            byte[] rgba=new byte[8+t.Width*t.Height*4];
            Buffer.BlockCopy(BitConverter.GetBytes(t.Width),0,rgba,0,4);
            Buffer.BlockCopy(BitConverter.GetBytes(t.Height),0,rgba,4,4);
            for(int i=0;i<t.Pixels.Length;i++){
                int rgb=t.Pixels[i],p=8+i*4;
                rgba[p]=(byte)(rgb>>16);
                rgba[p+1]=(byte)(rgb>>8);
                rgba[p+2]=(byte)rgb;
                rgba[p+3]=t.Cutout==null?(byte)255:t.Cutout[i];
            }
            string id;
            using(var hash=SHA256.Create())id=Convert.ToBase64String(hash.ComputeHash(rgba));
            if(!Content.TryGetValue(id,out code)) {
                code=Maps.Count;
                Content.Add(id,code);
                Maps.Add(rgba);
            }
            Seen.Add(t,code);
            return code;
        }

        static void Component(BinaryWriter writer,V p) {
            writer.Write(p.X);writer.Write(p.Y);writer.Write(p.Z);
        }

        static void ConvertRoom(string dir,int room,bool stock) {
            int[] labels;
            List<Model> scenes;
            List<SurfaceLayers> materials;
            TrailWitness.Open(dir,room,stock,out labels,out scenes,out materials);
            using(var stream=new MemoryStream())
            using(var writer=new BinaryWriter(stream)){
                long header=-1;
                int last=-1,overlay=-1,faces=0,draws=0;
                writer.Write(room);writer.Write(stock?1:0);writer.Write(0);
                for(int j=0;j<scenes.Count;j++) {
                    Model m=scenes[j];
                    var mix=materials[j];
                    int previousPart=-1;
                    for(int k=0;k<m.Faces.Length;k++) {
                        var tri=m.Faces[k];
                        var part=m.Groups[tri.Part];
                        SurfaceLayers.Detail d;
                        if(part.Texture==null || !mix.Include(k,m.Points,out d))continue;
                        int main=Map(part.Texture),detail=d==null?-1:Map(d.Map);
                        if(main!=last || detail!=overlay || previousPart!=tri.Part){
                            if(header>=0){
                                long at=stream.Position;
                                stream.Position=header;
                                writer.Write((int)((at-header-4)/36));
                                stream.Position=at;
                            }
                            last=main;overlay=detail;previousPart=tri.Part;
                            draws++;
                            writer.Write(main);writer.Write(detail);
                            writer.Write(labels[j]);writer.Write(tri.Part);
                            writer.Write(part.Name.StartsWith("XfB_",StringComparison.Ordinal)?1:0);
                            header=stream.Position;
                            writer.Write(0);
                        }
                        for(int u=0;u<3;u++) {
                            int id=tri[u],o=m.Offset[id];
                            Component(writer,m.Points[id]);
                            writer.Write(m.UV[id].X);writer.Write(m.UV[id].Y);
                            Component(writer,d==null?new V():(u==0?d.A:u==1?d.B:d.C));
                            for(int q=0;q<3;q++)writer.Write(part.Stride>=28?m.Bytes[o+24+q]:(byte)125);
                            writer.Write((byte)255);
                        }
                        faces++;
                    }
                }
                long end=stream.Position;
                stream.Position=header;
                writer.Write((int)((end-header-4)/36));
                stream.Position=8;
                writer.Write(draws);
                if(faces*108L+draws*24L+12!=end)throw new InvalidDataException("Mesh dimensions");
                Scenes.Add(stream.ToArray());
                Console.WriteLine("Area {0}, stock {1}, {2} faces in {3} batches",room,stock,faces,draws);
            }
        }

        public static int Main(string[] args){
            if(args.Length!=3)return 2;
            ConvertRoom(args[0],int.Parse(args[1]),false);
            using(var stream=File.Open(args[2],FileMode.CreateNew,FileAccess.Write))
            using(var writer=new BinaryWriter(stream)){
                writer.Write(0x354C5453);
                writer.Write(Maps.Count);
                foreach(var data in Maps)writer.Write(data);
                foreach(var item in Scenes)writer.Write(item);
            }
            Console.WriteLine("Shared preview textures {0}",Maps.Count);
            return 0;
        }
    }
}
