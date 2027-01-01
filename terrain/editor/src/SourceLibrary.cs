using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Terrain {
// Only the current session remembers custom roots. The portable project never
// serializes a user's paths, update images, meshes or game resources.
sealed class SourceLibrary {
    readonly Dictionary<Profile,Source> sources=new Dictionary<Profile,Source>();
    public void Remember(Source s) { sources[s.Game]=s; }
    public Source Known(Profile p) {
        Source s;
        return sources.TryGetValue(p,out s)?s:null;
    }
    public Source Resolve(Profile p) {
        var src=Known(p);
        if(src!=null)return src;
        foreach(var pair in sources.ToArray()) {
            string root=pair.Value.Root;
            if(File.Exists(Source.App(root,p,false)))
                return Source.Open(root,p,null);
            if(string.Equals(Path.GetFileName(root),pair.Key.Title,StringComparison.OrdinalIgnoreCase)) {
                string parent=Path.GetDirectoryName(root);
                if(parent!=null && Directory.Exists(Path.Combine(parent,p.Title)))
                    return Source.Open(parent,p,null);
            }
        }
        return Source.Default(p);
    }
    public Source FirstAvailable(Profile preferred) {
        var errors=new List<string>();
        foreach(var p in Profile.All.OrderBy(g=>g==preferred?0:1)) {
            try {return Resolve(p);}
            catch(Exception ex){errors.Add(p.Region+"  "+ex.Message);}
        }
        throw new InvalidDataException("Select a RomFS folder to start.\n"+string.Join("\n",errors));
    }
    public void Protect(string path) {
        foreach(var s in sources.Values)Output.Guard(s,path);
    }
    public SourceLibrary Copy() {
        var copy=new SourceLibrary();
        foreach(var s in sources.Values)copy.Remember(s);
        return copy;
    }
}
}
