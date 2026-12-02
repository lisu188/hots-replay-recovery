"""Project one private TEN replay.details member using the historical-layout map's dependency list."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from depot_s2mh_wire import Reader
from encoders import encode_details
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from reference_replay import SortedVersionedEncoder
from smartcam_tags import DST_SCHEMA, SRC_SCHEMA


SOURCE='e8f167cbb163f178c3f01c0eaf6eba393d9f010c2eec533e3ca82c35e7f4c824'
R8='4f2435e8cd678aeac16c0b1403cfdf67ab8e513b04f0f93e22d504c187bbaf19'
DRAGON='5cb124138d8570dc016bb7d40bd8b9b7735b3e9e1e1526b1c37969fba3491436'
CUSTOM_MAPS={
    '0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35':2206738,
    'd01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2':2208125,
}
DATA='bnet:Heroes of the Storm (Data Mod)/0.0/999,file:Mods/HeroesData.StormMod'
STOCK_MOD='bnet:Dragon Shire (Mod)/0.0/1498,file:Mods\\heroesmapmods/battlegroundmapmods/dragonshire.stormmod'
DEFAULTS={'m_description':b'','m_imageFilePath':b'','m_campaignIndex':0}
PROFILES={
    41810:(41810,SRC_SCHEMA,635140,'83d43a8647bb5ca5caa6f2f09064da55'),
    98285:(96477,DST_SCHEMA,2438570,'b5114c16bd78f1844ab9fe97cbd9c305'),
    98785:(96477,DST_SCHEMA,1454835,'3df8639047d04a9cdb8b3afdae20a3d8'),
}


def check(condition,message):
    if not condition:
        raise ValueError(message)


def pin(path,expected):
    check(sha256(path.read_bytes()).hexdigest()==expected,'Input digest differs')
    return path


def physical(raw):
    reader=Reader(raw)
    tree=reader.read()
    check(reader.pos==len(raw),'Additional versioned wire data')
    return tree


def encode(row,p):
    encoder=SortedVersionedEncoder(p.typeinfos)
    encoder.instance(p.game_details_typeid,row)
    return encoder.getvalue()


def protocol(build):
    schema,expected,_,_=PROFILES[build]
    p=load_protocol(schema)
    check(p.recovery_schema_sha256==expected,'Unexpected replay schema')
    return p


def replay(path,digest,build):
    _,_,size,root=PROFILES[build]
    check(path.stat().st_size==size,'Unexpected archive length')
    p=protocol(build)
    with closing(MPQArchive(pin(path,digest))) as arc:
        raw=read_member(arc,'replay.details')
        row=p.decode_replay_details(raw)
        head=p.decode_replay_header(arc.header['user_data_header']['content'])
        desc=p.decode_replay_initdata(read_member(arc,'replay.initData'))['m_syncLobbyState']['m_gameDescription']
    version=head['m_version']
    check((version['m_build'],version['m_baseBuild'],head['m_dataBuildNum'])==(build,)*3 and
          head['m_ngdpRootKey']['m_data'].hex()==root,'Unexpected replay build or data root')
    check(encode(row,p)==raw and row['m_cacheHandles']==desc['m_cacheHandles'],'Replay field validation failed')
    return raw,row


def cache_file(root,ref):
    check(ref[:8]==b's2ma\x00\x00EU' and len(ref)==40,'Unexpected depot handle')
    key=ref[8:].hex()
    return pin(root/key[:2]/key[2:4]/(key+'.s2ma'),key)


def map_info(path,members_to_read=('DocumentInfo','DocumentHeader','MapInfo')):
    with closing(MPQArchive(path)) as arc:
        members={k:read_member(arc,k) for k in members_to_read}
    requires=[e.text for e in ET.fromstring(members['DocumentInfo']).findall('Dependencies/Value')]
    return members,requires


def project(source,r8,stock,custom,cache,output):
    sr,old=replay(source,SOURCE,41810)
    rr,later=replay(r8,R8,98285)
    nr,current=replay(stock,DRAGON,98785)
    target=protocol(98785)
    a,b,c=map(physical,[sr,rr,nr])
    check(a.keys()==b.keys() and [k for k in a if a[k]!=b[k]]==[10] and
          set(b)-set(c)=={7,8,15} and set(c)<=set(b),'Different TEN detail field layout')
    check(all(later[k]==v and k not in current for k,v in DEFAULTS.items()),'Legacy values or control differ')
    old_refs=old['m_cacheHandles']
    stock_refs=current['m_cacheHandles']
    check(len(old_refs)==5 and len(stock_refs)==6 and later['m_cacheHandles']==stock_refs and
          old_refs[:4]==stock_refs[:4],'Unexpected dependency list')
    standard=['Core','Teams10','Heroes','HeroesData']
    for ref,mod in zip(old_refs[:4],standard,strict=True):
        check(cache_file(cache,ref).read_bytes()==f'Standard Data: {mod}.StormMod'.encode(),'Common dependency differs')
    source_files,d1=map_info(cache_file(cache,old_refs[-1]))
    current_files,d2=map_info(cache_file(cache,stock_refs[-1]))
    _,d3=map_info(cache_file(cache,stock_refs[-2]),('DocumentInfo',))
    custom_raw=custom.read_bytes()
    custom_digest=sha256(custom_raw).hexdigest()
    check(CUSTOM_MAPS.get(custom_digest)==len(custom_raw),'Unrecognized custom map digest or length')
    custom_files,d4=map_info(pin(custom,custom_digest))
    check(d1==d3==d4==[DATA] and d2==[STOCK_MOD] and source_files==custom_files and
          custom_files['DocumentInfo']!=current_files['DocumentInfo'],'Map package dependencies differ')
    new_refs=[*old_refs[:4],old_refs[-1][:8]+bytes.fromhex(custom_digest)]
    projected={k:v for k,v in later.items() if k not in DEFAULTS}
    projected['m_cacheHandles']=new_refs
    member=encode(projected,target)
    tree=physical(member)
    check(list(tree)==list(c) and all(tree[k]==b[k] for k in c if k!=10) and tree[10]==new_refs
          and target.decode_replay_details(member)==projected,'Projection changed preserved TEN fields')
    with output.open('xb') as f:
        f.write(member)
    return dict(source_sha256=SOURCE,r8_sha256=R8,stock_dragon_sha256=DRAGON,custom_map_sha256=custom_digest,
                source_details_sha256=sha256(sr).hexdigest(),r8_details_sha256=sha256(rr).hexdigest(),
                stock_details_sha256=sha256(nr).hexdigest(),projected_details_sha256=sha256(member).hexdigest(),
                projected_details_bytes=len(member),omitted_empty_legacy_fields=sorted(DEFAULTS),preserved_player_rows=len(old['m_playerList']),
                historical_map_metadata_matches_custom={k:sha256(v).hexdigest() for k,v in custom_files.items()},
                standard_data_dependencies=standard,custom_dependency_count=len(new_refs),stock_dependency_count=len(stock_refs),
                source_changes_in_r8=[10],r8_already_sorted=encode(later,target)==rr,
                default_encoder_reproduces_projection=encode_details(projected,target)==member,
                conditional_on=['custom package resolution via the selected EU map handle',
                                'application of observed current field presence and retained flags to the custom game'],
                custom_checksum_computed=False,initdata_or_battlelobby_rewritten=False,replay_assembled=False)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('source','r8','stock','custom','cache','output'):
        cli.add_argument(arg,type=Path)
    print(json.dumps(project(**vars(cli.parse_args())),indent=2))
