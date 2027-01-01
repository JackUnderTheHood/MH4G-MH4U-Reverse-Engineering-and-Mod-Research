using System;
using System.Collections.Generic;
using System.Linq;

namespace Terrain {
sealed partial class Collision {
    internal int StaticPart(){
        return Enumerable.Range(0,Parts).Single(j=>Bin.I(Bytes,140+j*72)==0);
    }
    internal int Role(Tri t){return Bin.I(Bytes,140+t.Part*72);}
    internal int Kind(int i){return SeawayRoom.Attribute(this,i);}
    internal int Material(int i){
        return Bytes[VertAt+16*Original.Length+32*FieldLayout.Slot(this,i)+4];
    }
    // Static SBC surfaces have two property references. The editor reads
    // face +18, but the native segment query also uses link +8. One link
    // can cover two faces and has room for exactly one property index.
    internal Collision WithSurfaceSlots(int[] slots, int expectedLinks){
        Bin.Check(Parts==1 && StaticPart()==0 && SteppeLayout && Changes==0 &&
            slots.Length==Faces.Length && Bin.I(Bytes,116)==0 && Bin.I(Bytes,120)==Links,
            "Expected a single static collision part before surface reassignment");
        int properties=Bin.H(Bytes,18),changed=0;
        var d=(byte[])Bytes.Clone();
        var covered=new bool[Faces.Length];
        for(int j=0;j<Links;j++){
            int at=FaceAt-10*Links+j*10;
            int a=Bin.H(Bytes,at),b=Bin.H(Bytes,at+2),old=Bin.H(Bytes,at+8);
            Bin.Check(a<slots.Length && !covered[a] && old==FieldLayout.Slot(this,a),
                "Invalid first face or surface on link "+j);
            covered[a]=true;
            if(b!=65535){
                Bin.Check(b<slots.Length && !covered[b] && old==FieldLayout.Slot(this,b) &&
                    slots[b]==slots[a],"Split or inconsistent surface on link "+j);
                covered[b]=true;
            }
            int target=slots[a];
            Bin.Check(target>=0 && target<properties,"Missing collision property");
            if(old==target)continue;
            FieldStreams.U16(d,at+8,target);
            FieldStreams.U16(d,FaceAt+32*a+18,target);
            if(b!=65535)FieldStreams.U16(d,FaceAt+32*b+18,target);
            changed++;
        }
        Bin.Check(covered.All(x=>x) && changed==expectedLinks,"Unexpected collision link coverage");
        return InspectField(d,Member);
    }
    // Retire complete native wall links. Lowering just the visible edge or
    // burying a vertical wall can leave a climb trigger on an empty floor.
    // Face and link IDs are local. The following parts share byte offsets
    // with this one, but have independent vertex, link and cell indices.
    internal Collision WithoutWalls(HashSet<int> discard){
        if(discard.Count==0)return this;
        Bin.Check(AreaCatalog.Layer(Member.Leaf) && (Member.Leaf.Contains("-a-w00") || Member.Leaf=="m05a03d-a-g00") &&
            SteppeLayout && FaceBoxes!=null && Changes==0,"Expected a checked source wall");
        return WithoutStaticLinks(discard,false);
    }
    // The pond helper strips overlap the ordinary walking surface. Only the
    // reviewed subset of this particular fitted room may take this path.
    internal Collision WithoutPondHelpers(){
        string hash=Bin.Hash(Bytes);
        Bin.Check(Member.Leaf=="m02a09d-a-g00" && Parts==1 && SteppeLayout && FaceBoxes!=null && Changes==0 &&
            (hash=="15217256ed7d1099a07dd56a1d29a7aa60312ff70f0bdaf646cdd6d04144ef96" ||
             hash=="542425e0a8867973972f61befaef102633d737d595f6b240f1d5598f5c4f8c61"),
            "Expected the regional fitted Sunken Hollow 09 floor");
        var discard=new HashSet<int>();
        for(int i=0;i<Faces.Length;i++)if(Kind(i)==122){
            int slot=FieldLayout.Slot(this,i);
            var hi=Faces[i].High(Original);
            if(slot==3 || slot==4 || (slot==5 && hi.X<1450) || (slot==6 && hi.Y<52.91f))discard.Add(i);
        }
        Bin.Check(discard.Count==189,"Sunken Hollow shoreline strip count");
        return WithoutStaticLinks(discard,true);
    }
    Collision WithoutStaticLinks(HashSet<int> discard,bool pond){
        int part=StaticPart(),rec=72+72*part;
        int start=Bin.I(Bytes,rec+52),count=Bin.I(Bytes,rec+56);
        int first=Bin.I(Bytes,rec+44),links=Bin.I(Bytes,rec+48);
        int at=72+72*Parts+first*10;
        int nf=0,nl=0;
        int[] ids=new int[count],remap=new int[links];
        for(int i=0;i<count;i++){
            ids[i]=discard.Contains(start+i)?-1:nf++;
            if(ids[i]<0)Bin.Check(pond?Kind(start+i)==122:AreaFit.CanRemoveWall(Member.Leaf,Kind(start+i)),"Unreviewed contact type");
        }
        for(int i=0;i<links;i++){
            int a=Bin.H(Bytes,at+10*i),b=Bin.H(Bytes,at+10*i+2);
            Bin.Check(b==65535 || (ids[a]<0)==(ids[b]<0),"Cannot split a paired wall link");
            remap[i]=ids[a]<0?-1:nl++;
        }
        Bin.Check(nf>0 && nl>0 && nf+discard.Count==count,"Wall edits cross a switch boundary");
        var keep=new HashSet<int>();
        var gone=new HashSet<int>();
        for(int i=0;i<count;i++)for(int j=0;j<3;j++)
            (ids[i]<0?gone:keep).Add(Faces[start+i][j]);
        int grid=Grid-40;
        for(int j=0;j<part;j++){
            int size=grid+46+8*Bin.H(Bytes,grid+40)*Bin.H(Bytes,grid+42);
            grid=size+4+2*Bin.I(Bytes,size)+28*Bin.I(Bytes,120+72*j);
        }
        int gridSize=Bin.H(Bytes,grid+40)*Bin.H(Bytes,grid+42);
        int table=grid+46,pool=table+gridSize*8+4,total=Bin.I(Bytes,pool-4),boxes=pool+total*2;
        int used=0;
        for(int i=0;i<total;i++)if(remap[Bin.H(Bytes,pool+2*i)]>=0)used++;
        int shrinkL=(links-nl)*10,shrinkF=(count-nf)*32,shrink=shrinkL+shrinkF;
        int shrinkP=(total-used)*2,shrinkB=(links-nl)*28;
        var d=new byte[Bytes.Length-shrink-shrinkP-shrinkB];
        Buffer.BlockCopy(Bytes,0,d,0,at);
        Buffer.BlockCopy(Bytes,at+10*links,d,at+10*nl,FaceAt+32*start-at-10*links);
        int end=FaceAt+32*(start+count);
        Buffer.BlockCopy(Bytes,end,d,end-shrink,table-end);
        int tail=boxes+28*links;
        Buffer.BlockCopy(Bytes,tail,d,tail-shrink-shrinkP-shrinkB,Bytes.Length-tail);
        Bin.Set(d,20,Links-links+nl);Bin.Set(d,24,Faces.Length-count+nf);
        for(int j=part;j<Parts;j++){
            int p=72+j*72+(j==part?48:44);
            Bin.Set(d,p,Bin.I(Bytes,p)-links+nl);
            Bin.Set(d,p+8,Bin.I(Bytes,p+8)-count+nf);
        }
        for(int i=0;i<links;i++)if(remap[i]>=0){
            int old=at+10*i,p=at+10*remap[i],box=boxes-shrink-shrinkP+28*remap[i];
            Buffer.BlockCopy(Bytes,old,d,p,10);
            for(int j=0;j<4;j+=2){
                int id=Bin.H(Bytes,old+j);
                if(id!=65535)FieldStreams.U16(d,p+j,ids[id]);
            }
            Buffer.BlockCopy(Bytes,boxes+28*i,d,box,28);
            Bin.Set(d,box+12,remap[i]);
        }
        for(int i=0;i<count;i++)if(ids[i]>=0){
            int loc=FaceAt-shrinkL+32*(start+ids[i]);
            Buffer.BlockCopy(Bytes,FaceAt+32*(start+i),d,loc,32);
            var t=Faces[start+i];
            for(int j=0;j<3;j++)if(gone.Contains(t[j]) && gone.Contains(t[(j+1)%3])){
                bool border=discard.Any(f=>Enumerable.Range(0,3).Any(k=>
                    Faces[f][k]==t[(j+1)%3] && Faces[f][(k+1)%3]==t[j]));
                if(pond || Member.Leaf.StartsWith("m05a03d-a-")){
                    // Three sheets meet at the former side terrace. A
                    // remaining pair needs its own dihedral classification.
                    int a=t[j],b=t[(j+1)%3];
                    var neighbors=Enumerable.Range(start,count).Where(f=>f!=start+i &&
                        Enumerable.Range(0,3).Any(k=>Faces[f][k]==a) &&
                        Enumerable.Range(0,3).Any(k=>Faces[f][k]==b)).ToArray();
                    if(!neighbors.Any(discard.Contains))continue;
                    var left=neighbors.Where(f=>!discard.Contains(f)).ToArray();
                    if(left.Length==0)d[loc+24+j]=0;
                    if(left.Length==1 && d[loc+24+j]>1){
                        var other=Faces[left[0]];
                        int opp=Enumerable.Range(0,3).Select(k=>other[k]).Single(n=>n!=a && n!=b);
                        d[loc+24+j]=Edge(start+i,j,opp,Original);
                    }
                }else if(border)d[loc+24+j]=0;
            }
        }
        Bin.Set(d,pool-shrink-4,used);
        int written=0;
        for(int j=0;j<gridSize;j++){
            int a=table+8*j,where=Bin.I(Bytes,a+4),before=written;
            for(int k=0;k<Bin.I(Bytes,a);k++){
                int id=remap[Bin.H(Bytes,pool+2*(where+k))];
                if(id>=0)FieldStreams.U16(d,pool-shrink+2*written++,id);
            }
            Bin.Set(d,a-shrink,written-before);Bin.Set(d,a-shrink+4,before);
        }
        Bin.Check(used==written,"Wall grid repack mismatch");
        var result=InspectField(d,Member);
        Bin.Check(result.Original.SequenceEqual(Original) &&
            result.Faces.SequenceEqual(Faces.Where((t,i)=>!discard.Contains(i))),"Wall strip read-back");
        return result;
    }
}
}
