"""Connect controlled stock transforms to the GP helpers in six exact builds, on the CPU."""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from itertools import product
from pathlib import Path

from linked_model import Guest, HEAP, profiles, require, u32
from pose_probes import Owner,P,O,T,REQ,FULL,pack,floats,near,axes,rotation,lookup
from verify_ports import images

PLAYER,OWNER,A,Q,V = (HEAP+i*0x1000 for i in range(1,6))
PARENT,REF,ID,OBJECT,CAMERA,OUT,BUILDER,STAGE,LOCAL,FACING = (V+i*512 for i in range(1,11))
IDENTITY = axes((0,0,0),(0,1,2))
HALF = floats(u32(0x40490FDC))[0]
SOURCE = (3,2,0,1,4)


def plus(p,q):
    return tuple(a+b for a,b in zip(p,q,strict=True))


def scale(v,k):
    return tuple(a*k for a in v)


def point(mat,xyz):
    return (*mat[:12],*xyz,1)


class Pose(Guest):
    def __init__(self,pin,blob,stock):
        super().__init__(pin,blob)
        self.stock = stock
        self.inputs = self.find(lambda n:"GpNativeParentV8276InputsE" in n)
        self.make = self.find(lambda n:"GpNativeParentV8274MakeE" in n)
        self.compose = self.find(lambda n:"GpNativeRoleV8227ComposeE" in n)
        self.place = self.find(lambda n:"GpNativePositionV8255PlaceE" in n)

    def mount(self,angles,order,t):
        m = self.stock
        m.put(P+56,u32(order))
        m.put(REQ,pack(*angles))
        m.call(14245,P,REQ)
        mat = rotation(floats(m.get(P+80,16)))
        actor = point(mat,(7,-3,5))
        m.put(P+176,pack(*actor))
        m.put(P+4,u32(1))
        m.call(24185,T,P)
        self.put(PLAYER,pack(*actor))
        self.put(A,m.get(T,16))
        require(self.run(self.inputs,PLAYER,A,V,V+16)==1,"Parent input")
        euler,anchor = floats(self.get(V,12)),floats(self.get(V+16,12))
        expected = plus(actor[12:15],scale(plus(mat[4:7],mat[8:11]),100))
        require(near(euler,(angles[0],angles[1]+HALF,angles[2])) and near(anchor,expected,0.0001),
                "World anchor and Y addition")
        m.clear()
        m.call(22251,O)
        m.put(O+48,u32(P)+u32(FULL)+u32(4))
        m.put(REQ,pack(0,euler[1],0))
        m.call(14245,O,REQ)
        self.put(Q,m.get(O+80,16))
        require(self.run(self.make,PARENT,1,OWNER,PLAYER,stack=(Q,V+16))==1,"Linked parent")
        m.put(O+64,pack(*anchor))
        m.put(O+96,pack(1,1,1))
        m.put(O+0x114,u32(3<<28))
        for n in range(2):
            if n:
                m.put(P+176,pack(*point(IDENTITY,(101,202,303))))
                m.put(O+0x160,pack(2,4,6))
            m.call(2672,O)
            result = floats(m.get(O+0x120,64))
            require(near(result,point(axes((0,euler[1],0),(2,0,1)),anchor),0.0001) and
                    near(result,floats(self.get(PARENT+28,64))) and near(result,floats(m.get(O+176,64))),
                    "Level basis or carried root")
        t["birth"] += 1

    def failures(self,t):
        for actor in (scale(IDENTITY,0),(-1,*IDENTITY[1:]),(math.inf,*IDENTITY[1:]),
                      (1,1,*IDENTITY[2:])):
            self.put(PLAYER,pack(*actor))
            self.put(A,pack(0,0,0))
            require(not self.run(self.inputs,PLAYER,A,V,V+16),"Invalid input")
            t["bad_actor"] += 1
        for quat in ((0,0,0,0),(0,0,0,1.1),(0,0,math.nan,1)):
            self.put(Q,pack(*quat))
            old = self.get(PARENT,96)
            require(not self.run(self.make,PARENT,1,OWNER,PLAYER,stack=(Q,V+16)) and
                    self.get(PARENT,96)==old,"Bad quaternion replaced a reference")
            t["bad_rotation"] += 1

    def position(self,row,camera,t):
        self.put(REF,bytes(96))
        identity = (1,OWNER,OWNER+256,OWNER+512,OWNER+1024,OWNER+2048,OWNER+4096,
                    row,SOURCE[row],19,PLAYER+256)
        self.put(ID,b"".join(map(u32,identity)))
        self.put(CAMERA,pack(*point(IDENTITY,camera)))
        root = (11,22,33)
        original = (51,-61,71)
        self.put(PARENT,pack(*point(IDENTITY,root)))
        for delta in ((0,0,0),(6,-7,8)):
            if delta[0]:
                self.put(PARENT,pack(*point(IDENTITY,(99,98,97))))
            native = point(IDENTITY,plus(original,delta))
            self.put(OBJECT,pack(*native))
            self.put(OUT,pack(*native))
            require(self.run(self.place,REF,ID,OBJECT,PARENT,stack=(CAMERA,OUT))==1,"Row placement")
            want = plus(root,delta)
            if row in (2,3):
                want = plus(want,(0,0,32.75 if row==2 else -28.75))
                direction = plus(want,scale(camera,-1))
                length = math.hypot(*direction)
                if length:
                    want = plus(want,scale(direction,(-2.5 if row==2 else -5)/length))
            require(near(floats(self.get(OUT,64)),point(IDENTITY,want)),"Position or view offset")
            t["placed"] += 1
        for i,v in enumerate(identity):
            old = self.get(REF,96)+self.get(OUT,64)
            self.put(ID+4*i,u32(v+1))
            require(not self.run(self.place,REF,ID,OBJECT,PARENT,stack=(CAMERA,OUT)) and
                    old==self.get(REF,96)+self.get(OUT,64),"Mixed identity")
            self.put(ID+4*i,u32(v))
            t["wrong_identity"] += 1

    def basis(self,row,sx,change,t):
        right = axes((0,.6,0),(2,0,1))
        face = axes((.4,0,.5),(0,1,2))
        trans = IDENTITY if row==2 else right
        staged = trans if row==1 else IDENTITY
        diagonal = (sx,1.5,.5)
        builder = tuple(IDENTITY[i]*diagonal[i//4] for i in range(12))
        m = point(builder,(9,4,7))
        for p,data in ((BUILDER,(*builder,0,0,0,0)),(STAGE,staged),(LOCAL,trans),
                       (PARENT,right),(OUT,m),(FACING,face)):
            self.put(p,pack(*data))
        if change=="sign":
            self.put(BUILDER,pack(-sx))
        if change=="scale":
            self.put(BUILDER+20,pack(2))
        if change=="staged":
            self.put(STAGE,pack(*face))
        if change=="transform":
            self.put(LOCAL,pack(*face))
        if change=="orientation":
            self.put(FACING,pack(0,0,0,0))
        good = not change or (change=="transform" and row in (0,4)) or (
            change=="orientation" and row in (1,2,3))
        ok = self.run(self.compose,row,BUILDER,STAGE,LOCAL,stack=(PARENT,OUT,FACING,OUT))
        basis = (face,IDENTITY,right,right,face)[row]
        expected = tuple(basis[i]*diagonal[i//4] for i in range(12))+m[12:]
        require(ok==good and near(floats(self.get(OUT,64)),expected if good else m),"Row composition")
        t["composed" if good else "rejected"] += 1


def survey(programs,guests):
    rows = lookup(programs)
    results = {}
    for pin,blob in guests:
        reg = pin["region"]
        m = Owner(programs[reg],reg,rows[reg])
        g = Pose(pin,blob,m)
        t = Counter()
        for order,angles in product(range(6),product((-.4,.3),(-.75,0,.6),(-.25,.1))):
            g.mount(angles,order,t)
        g.failures(t)
        for row,camera in product(range(5),((0,0,0),(11,22,65.75),(11,22,4.25),(-300,12,1))):
            g.position(row,camera,t)
        for row,sx,change in product(range(5),(.000495,1,-1),("","sign","scale","staged","transform","orientation")):
            g.basis(row,sx,change,t)
        t["linked_calls"] = g.calls
        t["stock_calls"] = sum(m.summary.values())
        results[reg+"-"+g.build] = dict(t)
    require(len(results)==6 and all(r==next(iter(results.values())) for r in results.values()),"Profile differences")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,required=True)
    parser.add_argument("--linked",type=Path,required=True)
    a = parser.parse_args()
    print(json.dumps(survey(images(a.config),profiles(a.linked)),sort_keys=True))


if __name__=="__main__":
    main()
