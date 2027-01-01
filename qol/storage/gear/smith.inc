    // Recalculate the stock recycling action mask in logical display order.
    // This routine reads exactly one page and stores four words of flags.
    case 0xa83b34: {
        if(!Gear::activeGrid(c,r[8]+0x554) || r[7]>=30 || r[6]!=body)break;
        alignas(4) static Gear::Cell view[100];
        const unsigned first=100*r[7];
        for(unsigned i=0;i<100;++i)view[i]=*Gear::at(c,Gear::bank.map[first+i]);
        r[6]=Word(view)-0x173eu-28*first;
        r[0]=30;
        break;
    }
    // The original last-copy check enumerates physical records. Include
    // matching reserve copies before the stock loop counts resident ones.
    case 0x9e34dc: {
        if(!Gear::activeGrid(c,r[10]+0x554) || r[0]!=Gear::bank.limit ||
           r[6]!=body || r[9] || !r[11] || r[8]<body+0x173eu ||
           r[8]>=body+0x173eu+28*r[0])break;
        const auto key=At<Half>(reinterpret_cast<Byte*>(r[8]),0x18);
        using Test=Word (*)(Word, Gear::Cell*);
        for(unsigned i=Gear::bank.limit;i<Gear::size;++i){
            auto* q=Gear::at(c,i);
            if(!q->bytes[0] || At<Half>(q->bytes,0x18)!=key)continue;
            if(reinterpret_cast<Test>(RELIC_CHECK)(*reinterpret_cast<Word*>(r[11]),q)){
                r[9]=1;
                break;
            }
        }
        break;
    }
    case 0x9cca24:Talismans::build(c,r);break;
    case 0x9cca44:
        if(Talismans::frame && Talismans::frame==Word(r+14))
            r[6]=Word(&Talismans::target)-0x560;
        break;
    case 0x9cce3c:Talismans::endBuild(r);break;
    case 0xa48140:Talismans::navigate(c,r);break;
    case 0xa8a9ec:{
        if(!Talismans::active(c,r[0]))break;
        unsigned i=r[1];
        if(i>=Talismans::visible()){r[0]=0;return 1;}
        unsigned logical=Talismans::ranked[Talismans::offset+i]>>16;
        if(logical>=3000){r[0]=0;return 1;}
        // Grid mirrors consume a visible position. Price, protected-slot
        // checks and actual sales require physical IDs.
        if(r[13]==FROM_a84b00 || r[13]==FROM_a879a0)r[0]=logical;
        else r[0]=Gear::projectIndex(c,logical);
        return 1;
    }
    // The forge has two independent constructors. Its secondary grid (mode 6)
    // mirrors one selected physical slot and must not take the primary cursor.
    case 0x996ba8:case 0x99ded0: {
        Gear::cursor=nullptr;
        if(r[2]==0xbc5f && r[0]*100==Gear::countOf(c) && sync(c,true) &&
           Gear::enable(c,true) && Gear::protect(c,nullptr)>=16){
            Gear::cursor=reinterpret_cast<Byte*>(r[4]+r[2]-3);
            r[0]=30;
        }
        break;
    }
    case 0x9a7260:case 0x9ce5a8:case 0x9c1c14:case 0x9ef6c8:
    case 0x9dc27c:case 0x9dc5cc:case 0x9dc688:case 0x9cf198:
    case 0xa0c148:case 0x9e3ac8:case 0xa047e4:case 0xa22db4:case 0xa4becc: {
        // The original sign extension has run. Only translate the last
        // computed index, before it reaches a slot field or a record address.
        Word g;
        unsigned dst=0;
        switch(site) {
            case 0x9a7260u:case 0x9ce5a8u:g=r[6];break;
            case 0x9c1c14u:g=r[5];break;
            case 0x9ef6c8u:g=r[8];break;
            case 0x9dc27cu:g=r[4];dst=1;break;
            case 0x9dc5ccu:case 0x9dc688u:g=r[0];dst=1;break;
            case 0x9cf198u:g=r[7];dst=5;break;
            case 0xa0c148u:g=r[8];dst=1;break;
            case 0xa22db4u:g=r[0];dst=2;break;
            case 0xa4beccu:g=r[5]+0x554;dst=4;break;
            default:g=r[4]+0x554;break;
        }
        if(Gear::activeGrid(c,g) && r[dst]<3000)r[dst]=Gear::projectIndex(c,r[dst]);
        break;
    }
    // The shop and smithy share an auxiliary grid, separate from the
    // forge selection. A purchase supplies a physical slot as cell + page.
    case 0xa5d284: {
        if(!Gear::mirror || !Gear::activeGrid(c,r[5]+0xfa1c) ||
           r[6]>=100 || r[7]>=15)break;
        const unsigned p=r[6]+100*r[7];
        if(p<Gear::bank.limit){
            const unsigned l=Gear::reverse[p];
            r[6]=l%100;
            r[7]=l/100;
        }
        break;
    }
    case 0xa831ac:{
        if((r[13]==FROM_99b1f4 || r[13]==FROM_9c1ce0 || r[13]==FROM_9dc34c || r[13]==FROM_a0c100)
            && Gear::activeGrid(c,r[0]+0xbc5c)){
            auto* g=Gear::cursor;
            unsigned idx=100*g[2]+10*At<Half>(g,0x12)+At<Half>(g,0x10);
            if(idx<3000){
                unsigned p=Gear::projectIndex(c,idx);
                if(p<Gear::bank.limit){
                    unsigned visible=Gear::mirror && Gear::activeGrid(c,r[0]+0xfa1c)?idx:p;
                    r[1]=visible%100;r[2]=visible/100;
                }
            }
        }
        break;
    }
    // Material checks and the stock subtraction loop all call the same
    // capacity function. Redirect the base register together with the
    // extent, only from the verified character scans. The original pouch
    // remains in place. Other callers receive the unchanged native capacity.
    case 0xc02cec: {
        if(r[0]!=Word(c) || r[1]!=body+0xf000)break;
        const Word lr=r[13];
        unsigned reg=0;Word addr=0;
        if(lr==FROM_c06dc8 || lr==FROM_c06e80 || lr==FROM_c0954c){
            reg=4;addr=0x15e;
        }else if(lr==FROM_a42310){
            reg=5;addr=0x15e;
        }else if(lr==FROM_c0a324)reg=4;
        else if(lr==FROM_c0a61c)reg=8;
        else if(lr==FROM_c00d38 && live)reg=3;
        if(!reg || r[reg]!=body+addr || (!live && !outside(c)))break;
        r[reg]=Word(arena)+addr;
        r[0]=3000;
        return 1;
    }
    case 0xc00cec: {
        // Native forging removes stacks in reverse order and only then
        // falls back to the pouch. Re-enter once with a transaction view.
        if(live || r[0]!=Word(c) || r[1]!=body || !r[2] || r[2]==0x790 ||
           int(r[3])>=0 || !outside(c))break;
        using Take=Word (*)(Byte*,Byte*,Word,Word);
        jewelMode=4;
        r[0]=reinterpret_cast<Take>(TAKE_MATERIAL)(c,c+base,r[2],r[3]);
        flush(c);
        jewelMode=0;
        return 1;
    }
    case 0xc05670:
        if(itemSpan(c,r[0],r[2],r[3],live)){r[2]=Word(cells);r[3]=3000;}
        break;
