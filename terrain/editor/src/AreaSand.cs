using System;

namespace Terrain {
sealed partial class AreaFit {
    // SAI is distinct from the SIS entry with the same leaf name. Retain
    // directions, speeds, center, section size, surface codes and animations.
    // Below 20 the native contact lookup returns before searching the table.
    internal const uint SandType=0x2a8800ee;
    internal static bool HasFlow(int code){return code==1705 || code==1805 || code==1807;}
    internal Entry FlowTable {get{return World.Shared.Find(SandType,Name+"d-info");}}
    internal byte[] StillSand(){
        Bin.Check(HasFlow(Code) && FlowTable!=null,"Missing sand interaction table for "+Name);
        return IdleKeys(Code,World.Shared.Raw(FlowTable));
    }
    internal static byte[] IdleKeys(int code,byte[] raw){
        int count=code==1807?7:9;
        string hash=code==1705?"c4fb2dc2e521899874e6989f406be3d25592a66ba16d89cf68800a3c427ec4ad":
            code==1805?"381f1edd8b7a607502ff76e2061e647df3df4014f3b4fd455b92655569e24742":
            "1c9ad70d94179d7433ca0e80d8e7a9908fb81176d4bdc4d511de296426af539d";
        Bin.Check(HasFlow(code) && raw.Length==12+26*count && Bin.Hash(raw)==hash &&
            Bin.I(raw,0)==0x494153 && Bin.I(raw,4)==7 && Bin.I(raw,8)==count,"Unrecognized SAI table");
        byte[] output=(byte[])raw.Clone();
        for(int i=0;i<count;i++){
            int p=12+26*i;
            Bin.Check(Bin.I(raw,p)==i+20 && Bin.H(raw,p+4)==(code==1807?8:9) &&
                Bin.F(raw,p+6)==2,"Unrecognized sand vector");
            output[p]=(byte)(1+i);
        }
        return output;
    }
}
}
