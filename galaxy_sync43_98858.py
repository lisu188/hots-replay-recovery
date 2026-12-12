"""Static 98348 model for trigger checksums with 98858 structural comparisons."""
from argparse import ArgumentParser
from dataclasses import dataclass
import json
from pathlib import Path
from struct import pack, unpack
from zlib import crc32

from command_creator_98858 import locate, structure
from dispatch_layout_98858 import LATEST, TEXT
from galaxy_constant_slots_98858 import direct_triggers
from galaxy_interleaving_98858 import evidence, trace
from galaxy_registry_fields_98858 import integer, native as check_classes
from galaxy_sync47_98858 import native as check_vm, string_payload, table_crc, trailer_fields
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import check, digest
from sound_live_globals_98858 import load_sources
from timer_registration_98858 import registrations
from tower_layer_98858 import registry_hash
from verify_dispatch_group_native import TEXT_RVA

WINDOWS=(
    (0x970c85,0x970cd8,"6dfedbb177fb637a5c729771347d85cd73d6c199e1dc599498300bb13cd1237e"),
    (0xabf0d0,0xabf1fc,"8cb23f64ddb4adcc990b26d3719dcadf34220b0cfbb71a5d540854fcff36339a"),
    (0xabdf30,0xabe35a,"2acaab413365451ce2a554acaf2b5745795a11ec3b3515487335974232e767f4"),
    (0xabe360,0xabe5d4,"159635a834be58e1fa9ee8f65233dd91b5df9b4e1e407f03b636c0b3a96dc071"),
    (0xa36430,0xa3648e,"20a94662b54d04df6a0d1cbe77a00498babf18833828e2dd071d009e734dd71c"),
    (0xac1200,0xac121e,"7caba616ed1bf2e8dfb3726268ec65b5efd57d5ab89106c22a7791ecb631a2cd"),
    (0xac11e0,0xac11fe,"7caba616ed1bf2e8dfb3726268ec65b5efd57d5ab89106c22a7791ecb631a2cd"),
    (0xaee0f0,0xaee15b,"c2a59ffca4a6b031a9b18d44a21b22c974e7a7f080246bb949aef80391359c8d"),
    (0xaee780,0xaee801,"b92e70164bd59df23e62d969c006d1081f88738ef1e2efbd4c04a00fae63c859"),
    (0xacf2f0,0xacf42e,"1fc02fa270e1bcb39567b085689fc77bbef9927e6d127af99c443646d4af62d9"),
    (0xc2af00,0xc2b04e,"bdb167eb17038d120f7b6517a59b92a79007f1598198abe5231ab3e3f5d722d7"),
    (0x20dc3c0,0x20dc4da,"fb0239a8e7ab743ade67146aea2234eecd7b36b8ccd3dee829562dc34d49f904"),
    (0xabfb90,0xabfc0a,"90df6f6ab9b8bf2bd295fb0258ed3364a2ed3e099cfedceb52806c6f7fa2a79f"),
    (0xa90760,0xa90947,"6bf524513274f50e4d2fa42914b48adb99815b4b7602f340ffa3feac3b29b7d4"),
    (0xac0960,0xac0988,"6fc076c3d0f2498e8a4a54239c6aa4db112df35b802e57d9434f3d99aade010c"),
    (0xa3aae0,0xa3aae8,"e624149d4bad3389fa8fe2bdeeaea005083f0a1e12197e87a166e9a9886546b2"),
    (0xa38bf0,0xa38c2a,"d6fe70f6227ab6e19adda6a5b6c0fc39c2d413992bb8dccb339f2e8b426ed76a"),
    (0xa38c2a,0xa38c82,"febc7bfe48dea38a0dad0b3ab3a978f131a7f8be184650f7ad2a58a379368d20"),
    (0xa398c0,0xa39911,"5047b65c814431e661981feaa4d93525c862a35b8c6bf19567b69b6f4aac1647"),
    (0xa3a631,0xa3a697,"4ef308fad1b65cb990f7aa9d7113e65abab38eede135b4d5a05565c37b808607"),
    (0xa3ca30,0xa3ca5f,"363fad60e9c3c8544c6c59cd5f6cb30c145da0c2f6daa21ee022959184af3c93"),
    (0xa3c1a0,0xa3c1a4,"07ad3a50b1c271e07fb57fb47d2f0e77f3342d41bfa410990cb1320a45035fb2"),
    (0xa3c000,0xa3c006,"e36623525b7c35b277173e56616b2d865cf6515aa2be1d12d6814ef725cecffb"),
    (0xa3c1b0,0xa3c1b6,"2ae904b3a6bc4ca2b742b13a6b4372b0110f2731cdf29edd795459ef1845e802"),
    (0xa3c3f0,0xa3c3f5,"e91fc17c29668ca3cd3d0b8e1024b1fc2044b0dc91ae9d7162431eebdaf0d7b0"),
    (0xa3cb20,0xa3cb25,"3b299da343e5cf583322ee6c2f8a2f2d7ec1ade12ab2156f60bf9603f3d3dde6"),
    (0xbfaa60,0xbfab04,"f1f4647668d7c9eaef893598941aad2ba34c3e7f3519771669e5a7377e862967"),
    (0xbfb080,0xbfb0b2,"be5bf764f57fe52faa8ddfbeb0bbf4d78f5d22838eb2b054dc1ccef6f12965e2"),
    (0xbf7c10,0xbf7c7d,"2013f1ac3f4e2de1ed1a2170c9aeb0537327b12663c884666219694da3895476"),
    (0x20dc4da,0x20dc6ef,"d2dba58ed501fc984f3db806c7a766d86d6753ef1349a822078033bfdc8e9152"),
    (0xbfb000,0xbfb075,"f16d0f0731e3923be204960cf303edbcaaa6390d39d78fe93197d0aaed9299b9"),
    (0x2000104,0x2000119,"0f9f2aa3afdbe3b37dc24b1445e271ad33f05c56db77809b1e35f011d6b0674b"),
    (0x2004bdb,0x2004bf3,"7e8e1fb0bc64a7a3c06dcad8ded1296532ec56d568830f344e124b8adf90c15f"),
    (0x20043c3,0x20043db,"2f432e06d9f214f959b09e78a9d2c382ea72383e4620781e92793b167fa5cc3e"),
    (0xbf7c90,0xbf7d70,"0a584c59423e0a05aff6433fd15404591096598283d35b1c7d71397d1cc24aa9"),
    (0xbf7d70,0xbf7ebc,"47578d606f12aed75fb26011b90eb0a08691e3e820bfc45ae9e15d30236b3912"),
    (0xac2410,0xac248e,"c6674bc4046464ca3a5fc53fb7f2349f456d051a40254c7a29b47b1870f102ab"),
    (0x20dc850,0x20dc8ef,"c475d9f37bb697b084ecf30e400555fd608160e69f74015c4018466ff60dc7d5"),
    (0xabf8d0,0xabf941,"ff60fc1e587ef70915c7f1f65f1b8770fee3a5d6f098acd8c5600edee004cfda"),
    (0xac11a0,0xac11e0,"893410c38f8c9c5e6d0c3a1720db9f99becc92e524ec5ca6d7f75971a9c61a96"),
    (0xa3a698,0xa3a7a8,"c6bac7244df56e3e7c35dbfd99949e91a7c6f9e9e8afce2d36d675683898a8be"),
)


def native(exe,reference,latest):
    old=Image(pinned(exe,OLD_PE))
    code=pinned(reference,TEXT)
    new=Image(pinned(latest,LATEST))
    def read(a,n):
        return code[a-TEXT_RVA:a-TEXT_RVA+n]
    for a,b,h in WINDOWS:
        check(digest(read(a,b-a))==h,"Changed trigger code or jump table at "+hex(a))
    for a,b in ((0x970cc6,0xabf0d0),(0xabf1b4,0xa36430),(0xabf1de,0xaee0f0),
                (0xabf1f7,0xabdf30),(0xaee156,0x2d71a0),(0xabe116,0xabe360),
                (0xabe4c0,0x2826d0),(0xabe5b6,0xa36430),(0x20dc8cb,0xac2410),
                (0x2000114,0xacf2f0),(0x20043d6,0xc2af00),(0x2004bee,0x20dc3c0),
                (0xacf40e,0xa38bf0),(0xacf429,0xabfb90),(0xc2b019,0xa38bf0),
                (0xc2b029,0xbfb000),(0xc2b034,0xabfb90),(0x20dc4f9,0xa38bf0),
                (0x20dc6bb,0xabfb90),(0xa3cb20,0xbfaa60),(0xa3c3f0,0xbfb080),
                (0xbfb097,0x2d2470),(0xbfb0ad,0xbf7c10),(0xbf7c76,0xbf7c90),(0xbf7db0,0x2d2470)):
        check(read(a,1) in (b"\xe8",b"\xe9") and a+5+unpack("<i",read(a+1,4))[0]==b,
              "Wrong branch at "+hex(a))
    check(read(0x970cc0,6)==bytes.fromhex("c703ffffffff") and
          read(0x970ccb,13)==bytes.fromhex("8b03488bcbf7d08987b4000000") and (0xb4-8)//4==43,
          "Primary checksum slot")
    dispatch=unpack("<68I",read(0xa3a698,272))
    check(dispatch[0]==0xa38c2a and dispatch[40-4]==0xa398c0,"Specialized factory arms")
    sites=dict(slot43=0xabf0d0,timer_list=0xaee0f0,trigger_table=0xabdf30,trigger_body=0xabe360,
               event=0xa36430,map_init=0xacf2f0,timer=0xc2af00,generic=0x20dc3c0,attach=0xabfb90,
               factory=0xa38bf0,create=0xabf8d0,name=0xac2410)
    for k,t in ((0,0x26ac8a8),(4,0x26ad088),(40,0x26ad028)):
        for off in (24,32):
            sites[f"event_{k}_{off}"]=unpack("<Q",old.read(t+off,8))[0]-old.base
    hits=locate(structure(exe,OLD_PE,0),structure(latest,LATEST,0x3000),sites)
    for k,t,at,body,kind in ((0,0x26ac8a8,0xa3a662,0xa3ca30,0xa3c1a0),
                              (4,0x26ad088,0xa38c5b,0xa3c3f0,0xa3c000),
                              (40,0x26ad028,0xa398f1,0xa3cb20,0xa3c1b0)):
        check(at+7+unpack("<i",read(at+3,4))[0]==t,"Factory table address")
        for off,expected in ((24,body),(32,kind)):
            key=f"event_{k}_{off}"
            check(sites[key]==expected and unpack("<Q",new.read(t+0x3000+off,8))[0]==new.base+hits[key],
                  "Changed event dispatch")
    check_classes(exe,reference,latest)
    table,_,_=check_vm(exe,reference,latest)
    return table,hits


def word(value):
    return integer(value,4)


def words(values):
    return b"".join(word(v) for v in values)


@dataclass(frozen=True)
class NullEvent:
    """Explicitly observed null. None is reserved for missing evidence."""


@dataclass(frozen=True)
class MapInit:
    """The type-zero default event, with a second copy of the type in its body."""


@dataclass(frozen=True)
class TimerEvent:
    handle:int
    listener_word:int


@dataclass(frozen=True)
class Property:
    name:bytes|None
    byte14:int
    word10:int
    word18:int


@dataclass(frozen=True)
class Properties:
    word20:int
    chain:tuple


@dataclass(frozen=True)
class Generic:
    name:bytes|None
    properties:Properties|None


def event_bytes(event):
    if type(event) is NullEvent:
        return b"\xff"
    if type(event) is MapInit:
        return b"\0\0"
    if type(event) is TimerEvent:
        return b"\x28"+word(event.handle)+word(event.listener_word)
    check(type(event) is Generic,"Unknown or missing event")
    result=b"\x04"+string_payload(event.name)
    props=event.properties
    if props is None:
        return result+word(0)
    check(type(props) is Properties and type(props.chain) is tuple,"Unresolved property traversal")
    result+=words((1,len(props.chain),props.word20))
    for item in props.chain:
        check(type(item) is Property,"Missing property")
        result+=string_payload(item.name)+integer(item.byte14,1)+words((item.word10,item.word18))
    return result


def event_list(events):
    check(type(events) is tuple,"Need captured event order")
    return word(len(events))+b"".join(event_bytes(e) for e in events)


@dataclass(frozen=True)
class Trigger:
    fields:tuple
    callback:bytes
    compiled_index:int
    subscriptions:tuple

    def encode(self):
        check(type(self.fields) is tuple and len(self.fields)==4,"Need four trigger words")
        check(type(self.callback) is bytes and b"\0" not in self.callback and self.callback,
              "Only resolved named callbacks are supported")
        return (words(self.fields)+word(registry_hash(self.callback))
                +word(self.compiled_index)+event_list(self.subscriptions))


def trigger_table(limit,rows,trailer):
    """Supply slot records in index order and the original 20 trailer bytes."""
    check(type(rows) is tuple,"Need captured trigger order")
    buf=bytearray(words((limit,len(rows))))
    for i,(tag,a,b,body) in enumerate(rows):
        buf.extend(word(tag)+integer(a,2)+integer(b,2))
        if i<limit and tag>>20==i:
            check(type(body) is Trigger,"Missing active trigger")
            buf.extend(body.encode())
        else:
            check(body is None,"Unexpected inactive trigger")
    buf.extend(pack("<HI7H",*trailer_fields(trailer)))
    return bytes(buf)


def slot_input(active,timers,limit,rows,trailer):
    """Active listeners and timers must each be supplied in native traversal order."""
    check(type(timers) is tuple,"Need captured timer list")
    return event_list(active)+word(len(timers))+words(timers)+trigger_table(limit,rows,trailer)


def study(exe,reference,latest,root,index,wells,observations):
    table,hits=native(exe,reference,latest)
    candidate,files=load_sources(root,index,wells)
    direct,_=direct_triggers(candidate,files)
    events,_,_=trace(candidate,files,evidence(observations))
    links=registrations(candidate,files,events)
    hashes=tuple(registry_hash(name.encode("ascii")) for _,name,_ in direct)
    check(len(set(hashes))==len(hashes)==1202,"Callback names or collisions")
    map_ids=[]
    for i,(dest,_,body) in enumerate(direct):
        for line in body.splitlines():
            if "TriggerAddEventMapInit(" in line:
                check(line.strip()==f"TriggerAddEventMapInit({dest});","Different map trigger")
                map_ids.append(i)
    check(len(map_ids)==4 and len(links)==301 and all(direct[r.trigger][1]==r.callback for r in links),
          "Unexpected direct registrations")
    # Keep only individually known fields. The concatenation is a reproducibility check.
    callback_bytes=words(hashes)
    check(table_crc(table,callback_bytes)==crc32(callback_bytes),"Callback hash stream CRC")
    return dict(reference=98348,target=98858,verified_window_bytes=sum(b-a for a,b,_ in WINDOWS),
                candidate_sites={k:hex(v) for k,v in sorted(hits.items())},
                target_instruction_proof=False,primary_slot=43,
                callback_hashes=len(hashes),callback_order_sha256=digest(callback_bytes),
                isolated_callback_crc32=hex(crc32(callback_bytes)),map_trigger_ordinals=map_ids,
                timer_links=len(links),timer_cells=len({r.timer for r in links}),
                distinct_timer_callbacks=len({hashes[r.trigger] for r in links}),
                stable_timer_links=sum(r.stable for r in links),
                known_compiled_indices=0,live_state_verified=False,ten_slot43=None,
                verified_sync=0,complete_inputs_added=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("exe","reference","latest","root","index","wells","observations"):
        cli.add_argument(key,type=Path)
    print(json.dumps(study(**vars(cli.parse_args())),sort_keys=True,indent=2))
