from dataclasses import replace
from unittest import TestCase

from galaxy_callback_rank_98858 import (FunctionIndex, Symbol, bind_snapshot, floor_slot, offsets, qualified,
                                         registry_hash)
from galaxy_sync43_98858 import Trigger, trigger_table
from galaxy_sync47_98858 import BucketItem, bucket_tail


def record(name,position,scope=0xffffffff):
    key=qualified(name,scope)
    return BucketItem(key,registry_hash(key),name,b"sig",(8,12,position,16),(),(scope,4,10))


class Tests(TestCase):
    def test_exact_bucket_order(self):
        # Both unequal ASCII names have the same seeded 32-bit hash.
        a,b=record(b"case_84119",70),record(b"case_83685",19)
        self.assertEqual((a.key,b.key),(0x4da35899,)*2)
        idx=FunctionIndex.from_slot47(((),(a,b)),2)
        self.assertEqual((idx.lookup(a.name),idx.lookup(b.name)),(1,0))
        self.assertEqual(idx.lookup(b"Case_84119"),0xffffffff)
        self.assertEqual(idx.lookup(None),0xffffffff)

    def test_signed_and_equal_keys(self):
        chain=tuple(record(n,pc) for n,pc in zip((b"a",b"b",b"c",b"d",b"e"),(8,8,8,8,0xfffffffe)))
        idx=FunctionIndex.from_slot47((chain,),5)
        self.assertEqual(idx.keys,(-2,8,8,8,8))
        self.assertEqual([r.name for r in idx.ordered],[b"e",b"a",b"c",b"d",b"b"])
        self.assertEqual(idx.lookup(b"b"),4)
        self.assertEqual(idx.opcode2_operand(b"b",0xffffffff),2016+2)
        with self.assertRaises(ValueError):
            idx.opcode2_operand(b"e",0xffffffff)

    def test_qualified_fixup(self):
        self.assertEqual(qualified(b"f",0xffffffff),b"f")
        self.assertEqual(qualified(b"f",0xfffffffe),b"f#4294967294")
        a=record(b"$GIStackInit",4,0)
        self.assertEqual(a.name,b"$GIStackInit#0")
        self.assertEqual(a.key,0xbdfc4bb5)
        idx=FunctionIndex.from_slot47(((a,),),1)
        self.assertEqual(idx.lookup(a.first),0xffffffff)
        self.assertEqual(idx.lookup(a.name),0)
        self.assertEqual(idx.opcode2_operand(a.first,0),2016)
        with self.assertRaises(ValueError):
            idx.opcode2_operand(a.first,1)

    def test_cross_slot(self):
        # The emitted order differs from traversal order.
        widths=bytes([1,1,5])+bytes([4])*140
        starts,size=offsets((("entry",b"trigger"),("op",2),("op",1),("entry",b"other"),("op",0)),widths)
        self.assertEqual((starts,size),({b"trigger":4,b"other":10},11))
        a,b=record(b"other",starts[b"other"]),record(b"trigger",starts[b"trigger"])
        buckets=((a,b),)
        tail=bucket_tail(buckets,2,())
        idx=FunctionIndex.from_slot47(buckets,2)
        unresolved=Trigger((1,0,0,0),b"other",None,())
        self.assertEqual(idx.bind(unresolved).compiled_index,1)
        self.assertEqual(idx.bind(replace(unresolved,callback=b"trigger")).compiled_index,0)
        self.assertIsNone(unresolved.compiled_index)
        self.assertEqual(tail,bucket_tail(buckets,2,()))
        out=trigger_table(1,((1,1,0,idx.bind(unresolved)),),bytes(20))
        self.assertEqual(out[32:44],bytes.fromhex("0fc5546e 01000000 00000000"))
        for bad in (replace(unresolved,callback=b"missing"),replace(unresolved,compiled_index=0)):
            with self.assertRaises(ValueError):
                idx.bind(bad)

    def test_complete_table(self):
        startup=record(b"$GIStackInit",4,0)
        a,b=record(b"trigger",5),record(b"other",10)
        triggers=(Trigger((1,0,0,0),b"other",None,()),)
        starts={b"trigger":5,b"other":10}
        result=bind_snapshot(((b,startup,a),),3,triggers,starts)
        self.assertEqual(result[0].compiled_index,2)
        self.assertEqual(triggers[0].compiled_index,None)
        for entries,labels in (((a,b),starts),((startup,a,b),{b"trigger":5}),
                               ((startup,a,b),{**starts,b"other":12}),
                               ((record(b"$GIStackInit",6,0),a,b),starts)):
            with self.assertRaises(ValueError):
                bind_snapshot((entries,),len(entries),triggers,labels)

    def test_bucket_failures(self):
        a=record(b"other",4)
        for buckets,count in ((((a,),()),1),(((a,a),),2),(((a,),),2),
                              (((replace(a,key=3),),),1),(((replace(a,name=b"x"),),),1),
                              (((),(),()),0),(((replace(a,fields=(1,2)),),),1)):
            with self.assertRaises(ValueError):
                FunctionIndex.from_slot47(buckets,count)
        with self.assertRaises(ValueError):
            FunctionIndex(((Symbol(b"f",registry_hash(b"f"),None),),),1)
        self.assertEqual(FunctionIndex((),0).lookup(b"f"),0xffffffff)

    def test_offset_failures(self):
        for nodes in ((("op",143),),(("entry",b""),),(("entry",b"f"),)*2,
                      (("op",True),),(("unknown",1),)):
            with self.assertRaises(ValueError):
                offsets(nodes,bytes([1])*143)
        with self.assertRaises(ValueError):
            offsets((),bytes(143))

    def test_search_edges(self):
        self.assertEqual(floor_slot([],22),-1)
        a=[-2,0,1,1,15]
        self.assertEqual([floor_slot(a,k) for k in (-3,-2,-1,0,1,2,16)],[-1,0,0,1,2,3,4])
