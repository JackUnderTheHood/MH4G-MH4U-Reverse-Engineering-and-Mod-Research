using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
// A source hash identifies the complete region-owned archive. The common
// geometry hash separately identifies the indices used by a portable edit.
sealed partial class AreaRules {
    static readonly Dictionary<string,AreaRules> all=new Dictionary<string,AreaRules>();
    public string Id,Geometry;
    string jpn,west;
    public int Focus,FaceCount,Declared;
    public int[] Sites,Materials,FixedModel,FixedShell;
    public bool Reference {get{return Id=="m01a01";}}
    public float MaxChange {get{return Reference?55:120;}}
    public float CameraRange {get{return Reference?150:float.PositiveInfinity;}}
    public string VisualHash(Profile p){return p.Region=="JPN"?jpn:west;}
    public bool Allowed(int vertex){return Array.BinarySearch(Sites,vertex)>=0;}
    public static AreaRules Get(string id) {AreaRules r;return id!=null && all.TryGetValue(id,out r)?r:null;}
    public static IEnumerable<AreaRules> Combat {get{return all.Values.Where(r=>!r.Reference).OrderBy(r=>r.Id);}}
    static AreaRules() {
        Add("m01a01",Scene.Anchor,7610,7610,CommonGeometry.Expected,Profile.All[0].Area,Profile.All[1].Area,
            new[]{0,11,12,13},PatchSites.Vertices);
        AddSteppe();
    }
    static void Add(string id,int focus,int count,int declared,string geometry,string japanese,string western,int[] materials,int[] vertices,
                    int[] fixedModel=null,int[] fixedShell=null) {
        Bin.Check(vertices.Distinct().OrderBy(k=>k).SequenceEqual(vertices) && vertices.Contains(focus),"Site list for "+id);
        all.Add(id,new AreaRules{Id=id,Focus=focus,FaceCount=count,Declared=declared,Geometry=geometry,
            jpn=japanese,west=western,Materials=materials,Sites=vertices,FixedModel=fixedModel,FixedShell=fixedShell});
    }
}
}
