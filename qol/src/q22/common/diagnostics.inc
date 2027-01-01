    unsigned gq=GuildListStatus();
    if(!gq)text("\nGQ   Open Guild Quests first");
    else for(unsigned i=0;i<2;++i,gq>>=16){
        text(i?"  Reg ":"\nGQ  Temp ");
        if(gq&0xff00){dec(gq&255);text("/");dec((gq>>8)&255);}
        else text("--");
    }