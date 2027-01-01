    case 0xa3f22c:
        if(sync(c,true)){
            unsigned n=0;
            if(prepare(c,n))styles(c);
            r[0]=15;
        }
        break;
    case 0x5880d4: {
        // Native set grid. Entries 10,12,...,24 hold the number. The adjacent
        // name is independent and must retain its anchor and full character count.
        if(r[6]>=8 || r[8]>=15 || !r[5])break;
        const unsigned line=r[6];
        auto* grid=reinterpret_cast<Byte*>(r[5]);
        auto* node=At<Byte*>(grid,0x48+8*(10+2*line));
        if(!node)break;
        auto* text=At<Byte*>(node,8);
        if(!text || !At<Byte*>(text,0))break;
        struct Number { Byte* owner;float natural,compact; };
        static Number widths[8]{};
        auto& state=widths[line];
        auto& advance=At<float>(text,8);
        if(!(advance>0.f && advance<=32.f))break;
        if(state.owner!=text || (advance!=state.compact && advance!=state.natural))
            state={text,advance,advance*0.625f};
        // 3 x 0.625 = 1.875 native digits. Restore the exact original width
        // even on the mixed 97-104 page and when returning to the first page.
        advance=r[0]>=99 && r[0]<120 ? state.compact:state.natural;
        break;
    }
    case 0x588240: if(r[8]<15)r[2]+=r[8]/5*5;break;
    case 0x5882e0: r[8]%=5;break;
    case 0xa5d5a0: {
        auto* s=reinterpret_cast<Byte*>(r[4]);
        if(s[1]==1 && s[5]==15 && r[0]<5)r[0]+=5*(s[4]/5);
        break;
    }
    case 0xc003fc: case 0xc033ac:
        if(id>=40 && r[1]==body){
            auto* b=gearRow(c,id);
            r[0]=site==0xc003fc?Word(b):Word(b && At<Half>(b,0)!=0xffff);return 1;
        }
        break;
    case 0xc04a84:case 0xc01f20:{
        unsigned dest=site==0xc04a84?5:4;
        Word diff=r[dest]-Word(c+list);
        if(diff>=40*rowSize && diff<=255*rowSize && !(diff%rowSize)){
            static Byte discard[rowSize] __attribute__((aligned(4)));
            Byte* row=gearRow(c,diff/rowSize);
            r[dest]=Word(row?row:discard);
        }
        break;
    }
    case 0xc033d8:
        if(r[1]==body && (id>=40 || r[3]>=40)){
            auto* a=gearRow(c,id);auto* b=gearRow(c,r[3]);
            if(a && b && a!=b){
                Byte tmp[rowSize];
                __builtin_memcpy(tmp,a,rowSize);__builtin_memcpy(a,b,rowSize);__builtin_memcpy(b,tmp,rowSize);
            }
            return 1;
        }
        break;
    case 0xc07aa0:
        if(r[1]==body && id!=r[3] && id<1500 && r[3]<1500 && sync(c)){
            for(auto& row:data.rows)for(unsigned k=0;k<14;k+=2){
                Half& ref=At<Half>(row,k);
                if(ref==id)ref=r[3];else if(ref==r[3])ref=id;
            }
        }
        break;
    case 0xc09288:
        if(r[7]==body && r[6]<1500 && sync(c))
            for(unsigned i=0;i<extra;++i)if(includes(data.rows[i],r[6])) clear(i);
        break;
    case 0xc093d8:case 0xc07b8c:
        if(r[1]==body && sync(c)){
            for(auto& row:data.rows)
                if(site==0xc07b8c?At<Half>(row,0)!=0xffff:(id<1500 && includes(row,id))){r[0]=1;return 1;}
        }
        break;
    case 0xc0a76c:
        if(!r[4] && r[6]==body && r[5]<1500 && sync(c))
            for(auto& row:data.rows)if(At<Half>(row,0)==r[5])__builtin_memset(row+42,0,6);
        break;
    case 0xc01698:
        // r[14] is SP+0. The native loop index is at SP+0x50.
        // The regional generator verifies the prologue and both slots.
        if(checkExtraOnly && r[0]==0 && r[38]==body && linked(c))r[34]=r[0]=40;
        if(r[0]>=40 && r[0]<120 && r[38]==body && linked(c))r[11]=Word(data.rows)-body-40*rowSize;
        break;
    case 0xc01e20:
        // The native loop owns the first 40. Check only when crossing
        // the boundary. Never read either bank once per individual row.
        if(r[38]!=body || r[0]<40)return 0;
        if(r[0]>40)return linked(c);
        pendingCheck=false;
        if(sync(c,true))return 1;
        if(!initialized && session==c)pendingCheck=true;
        return 0;
    // The first two checks run on throwaway snapshots. Only a real equip commits.
