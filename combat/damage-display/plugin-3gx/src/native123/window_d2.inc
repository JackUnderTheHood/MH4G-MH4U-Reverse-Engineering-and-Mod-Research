// At BE11D0 the command builder (+9C) and the last dispatched node (+A0)
// can differ. D62134 changes only the former. D63928 publishes the latter.
// A final IRQ can leave +12 set after clearing +11. Never append to the
// active node in this state: D63BC8..D63BEC could dispatch immediately.
struct BuilderHeader {u32 table,ordinal,capacity,prev,list,size,cursor;};
struct PeerWindow {
    u32 flags,selected,active,driver,clock;
    PeerWindow(u32 f,u32 s,u32 a,u32 d,u32 c):flags(f),selected(s),active(a),driver(d),clock(c) {}
    u32 reason=0,actual=0,expected=0;
    u32 peerTable=0,peerCount=0,peerHandle=0,peerBase=0,peerBytes=0;
    bool Reject(u32 code,u32 value=0,u32 wanted=0) {
        reason=code;actual=value;expected=wanted;
        return false;
    }
    __attribute__((noinline,noclone)) bool CheckPeer(u32 busy,u32 handles) {
        if (active==selected) return !(flags&0x10000) || Reject(8,flags);
        // A different active pointer must be the other registered bank. The
        // registry walk in RoomClear validates both pointers before writing.
        if ((flags!=0x10001 && flags!=1) || !R(active,0x44)) return Reject(9,active);
        if (*reinterpret_cast<const volatile u8*>(busy)) return Reject(10);
        const u32 handle=Word(active),a=Word(handles),b=Word(handles+4);
        if (!a || !b || a==b || !((Word(selected)==a && handle==b) ||
                                   (Word(selected)==b && handle==a))) return Reject(11,handle);
        const u32 table=Word(active+24),built=Word(active+32);
        if (!built || built>48 || built>Word(active+28) || Word(active+44)!=0x300 ||
            !R(table,28*built)) return Reject(12,built);
        const u32 sent=Word(active+36),ack=Word(active+40);
        if (sent!=built || ack!=built) return Reject(13,sent,ack);
        const u32 end=table+28*(built-1);
        if (Word(end)!=3 || Word(end+16)!=0x019000f0 ||
            Word(end+4)<0x1f000000 || Word(end+4)>=0x1f600000 ||
            Word(end+8)<0x1f000000 || Word(end+8)>=0x1f600000)
            return Reject(14,Word(end),Word(end+16));
        const u32 base=Word(active+4),bytes=Word(active+8);
        if (!base || !bytes || bytes>UINT32_MAX-base) return Reject(15,base,bytes);
        if (peerTable && (table!=peerTable || built!=peerCount || handle!=peerHandle ||
                          base!=peerBase || bytes!=peerBytes)) return Reject(16);
        peerTable=table;peerCount=built;peerHandle=handle;peerBase=base;peerBytes=bytes;
        return true;
    }

    __attribute__((noinline,noclone)) bool Header(u32 busy,u32 handles,u32 cursorAddress,BuilderHeader& out) {
    const u32 node=selected;
    if (!R(node,0x44)) {Reject(19,node);return false;}
    if (!CheckPeer(busy,handles)) return false;
    const u32 sent=Word(node+36),ack=Word(node+40);
    if (sent || ack) {Reject(20,sent,ack);return false;}
    const u32 hook=Word(node+52),mode=*reinterpret_cast<const volatile u8*>(node+0x3d);
    if (hook || mode) {Reject(21,hook,mode);return false;}
    const u32 table=Word(node+24),ordinal=Word(node+32),capacity=Word(node+28);
    if (!ordinal || ordinal>=48 || ordinal>=capacity || !R(table,28*ordinal)) {
        Reject(22,ordinal,capacity);return false;
    }
    const u32 prev=table+(ordinal-1)*28,list=Word(prev+4),size=Word(prev+8),cursor=Word(cursorAddress);
    if (Word(prev)!=1 || Word(prev+12)) {Reject(23,Word(prev),Word(prev+12));return false;}
    if (size>512*1024 || size<238*4 || (size&7) || !Linear(list,size)) {
        Reject(24,list,size);return false;
    }
    out={table,ordinal,capacity,prev,list,size,cursor};
    return true;
    }
};
struct UpperWindow : PeerWindow {
    D1::Pass& pass;
    explicit UpperWindow(D1::Pass& p)
        :PeerWindow{Word(Context+0x10),Word(Context+0x9c),Word(Context+0xa0),Word(0x01037c38),0},pass(p) {
        clock=poseDriver && driver==poseDriver ? Word(driver+0x6b90) : ~0u;
    }
    ~UpperWindow() {
        if (pass.id) D1::Log(14,pass.id,pass.stamp,flags,selected,active,driver,clock,
                             warmed,reason,actual,expected);
    }
    bool Pose() {
        const u32 pending=NativePosePending.exchange(false),current=epoch.load();
        if (!pending) return Reject(1);
        if (!pose.count) return Reject(2);
        if (pose.epoch!=current) return Reject(3,pose.epoch,current);
        if (!poseDriver || driver!=poseDriver) return Reject(4,driver,poseDriver);
        if (clock!=poseStamp) return Reject(5,clock,poseStamp);
        if (!warmed) return Reject(6);
        if ((flags&0xffffff00) && flags!=0x00010001) return Reject(7,flags);
        return true;
    }
    bool Stable(u32 start,u32 end,u32 table,u32 count) {
        if (Word(0x01037c38)!=driver || Word(driver+0x6b90)!=clock ||
            Word(Context+0x10)!=flags || Word(Context+0x9c)!=selected ||
            Word(Context+0xa0)!=active || Word(selected+52) ||
            *reinterpret_cast<const volatile u8*>(selected+0x3d)) return Reject(17);
        if (!CheckPeer(Context+0x18,driver+0x8a64)) return false;
        if (peerTable) {
            if (start>=end || count>48 || table>UINT32_MAX-count*28) return Reject(18);
            const auto apart=[&](u32 a,u32 b) {
                return (a>=end || b<=start) && (a>=table+count*28 || b<=table);
            };
            if (!apart(peerBase,peerBase+peerBytes) || !apart(peerTable,peerTable+peerCount*28))
                return Reject(18,peerBase,peerTable);
        }
        return true;
    }
};
