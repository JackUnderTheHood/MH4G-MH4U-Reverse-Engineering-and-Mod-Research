"""Compare the structural table with per-region ARM11 calls on bounded metadata only."""

import argparse
from collections import Counter
import json
from pathlib import Path

import sound_probes as s
import sound_members as meta
from native_index import require
from replay_native import h16, u32
from verify_ports import images

RESULT = meta.TABLE.with_name("sound-selection.tsv")


class Check:
    def __init__(self,client):
        self.m = client
        self.draw = 0
        self.checked = set()
        self.totals = Counter()
        self.m.put(s.LAST+128,u32(s.LAST))
        self.m.put(s.BANK+100,u32(1)+u32(s.GROUPS)+u32(0)+u32(s.SAMPLES))
        self.calls = []
        self.ops = {self.m.r["bridge"]:self.callback, self.m.r[19985]:lambda *_:self.draw}

    def callback(self,m,p,ref,*args):
        require(ref==s.ARG and p>=s.SAMPLES and (p-s.SAMPLES)%84==0,"Invalid selection")
        self.calls.append((p-s.SAMPLES)//84)
        return 1

    def visit(self,groups,key,selector,velocity,hits):
        c = self.totals
        matched = next(g for g in groups if g[0]==key)
        c["covered_requests"] += 1
        if (matched,selector,velocity) in self.checked:
            c["same_conditions"] += 1
            return
        self.checked.add((matched,selector,velocity))
        k,_,count,weight,skip,items = matched
        c["unique_conditions"] += 1
        c["weighted_conditions"] += int(weight!=0)
        require(k==key and count==len(items) and count<=1023,"Invalid group")
        m = self.m
        m.put(s.BANK+108,u32(count))
        m.put(s.GROUPS,u32(k+(count<<17)+(skip<<31))+u32(s.SAMPLES)+u32(weight))
        choices = {0}
        for i,(_,mask,w,chain,lo,hi,a,b,left,right) in enumerate(items):
            raw = bytearray(84)
            raw[10],raw[12],raw[19] = mask,w,chain
            raw[21:23],raw[32:34] = bytes([lo,hi]),bytes([a,b])
            raw[70:74] = h16(left)+h16(right)
            require(not chain and not mask&1,"Paired sample needs a separate oracle")
            if w:
                require(left<=right<weight,"Invalid interval")
                choices.update((left,right))
            m.put(s.SAMPLES+84*i,raw)
        for draw in sorted(choices):
            self.calls.clear()
            self.draw = draw
            expected = [i for i in hits if not items[i][2] or items[i][-2]<=draw<=items[i][-1]]
            n = m.call(23269,s.BANK,m.r["bridge"],s.ARG,k,stack=(selector,min(127,velocity)),stubs=self.ops)
            require(self.calls==expected and n==len(expected),"Selection mismatch")
            c["selector_calls"] += 1
            c["callbacks"] += n
            c["empty"] += n==0

    def table(self,data):
        ids = [row[0] for row in meta.request_rows(data)]
        n = max(ids,default=0)+1
        require(n<=65535 and len(ids)==len(set(ids)) and len(ids)<=512,"Unmeasured request domain")
        m = self.m
        m.budget = 300000
        m.put(s.REQUEST+104,u32(len(ids))+u32(s.DATA))
        m.put(s.REQUEST+132,bytes(6))
        m.put(s.DATA,b"".join(h16(k)+bytes(90) for k in ids))
        ok = m.call(5446,s.REQUEST,stubs=s.install(m),allow=((s.REQUEST+132,6),(s.INDEX,2*n)))
        expected = bytearray(b"\xff"*(2*n))
        for i,k in enumerate(ids):
            expected[2*k:2*k+2] = h16(i)
        require(ok and m.get(s.REQUEST+136,2)==h16(n) and m.get(s.INDEX,2*n)==expected,"Request index")
        m.budget = 15000
        for i,k in enumerate(ids):
            require(m.call(23452,s.REQUEST,k)==s.DATA+92*i,"Indexed request")
        require(not m.call(23452,s.REQUEST,n),"Unbounded ID")
        self.totals["directories"] += 1
        self.totals["mapped"] += len(ids)
        self.totals["out_of_range"] += 1


def survey(stock,titles):
    lookups = s.lookup(stock)
    runs,report = {},{}
    for reg,r in lookups.items():
        game = meta.stock(titles,reg)
        test = Check(s.Sound(stock[reg],reg,r))
        report[reg] = meta.analyze(game,test.visit)
        for _,_,_,data in meta.members(game,(meta.REQUEST,)):
            test.table(data)
        c = test.totals
        require(c["mapped"]==report[reg]["request_rows"] and
                c["directories"]==report[reg]["tables"] and c["covered_requests"]==report[reg]["mode_1"]
                and c["selector_calls"]==test.m.summary[23269],"Incomplete checks")
        runs[reg] = c
    require(meta.render(report)==meta.TABLE.read_text(encoding="utf8"),"Different source metadata")
    return runs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--titles",type=Path,required=True)
    args = p.parse_args()
    totals = survey(images(args.config),args.titles)
    require(meta.render(totals)==RESULT.read_text(encoding="utf8"),"Different selection population")
    print(json.dumps(totals,sort_keys=True))


if __name__=="__main__":
    main()
