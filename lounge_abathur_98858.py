"""Screen public tournament scoreboards and inspect only recordings with Abathur actually drafted."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import struct
from urllib.request import Request, urlopen

from opening_birth_wire import target_protocol


HOST = "https://heroeslounge.gg"
REPLAY = re.compile(r'<span class="badge badge-info">([^<]+)</span>\s*<a href="(https://heroeslounge\.gg/storage/app/uploads/public/[0-9a-f]{3}/[0-9a-f]{3}/[0-9a-f]{3}/[0-9a-f]+\.stormreplay)" download>')
SCORE = re.compile(r'<img[^>]+class="Icon50x" alt="([^"]+)"[^>]*>\s*<p class="d-none">[^<]+</p>\s*</th>\s*<td')
PATCH_DAY = "2026-12-08"
ROOT = "38e51a5494abb1b49d61d36343cf9ec3"


def fetch(url, limit, header=False):
    headers = {"User-Agent":"Offline-Replay-Research/1.0", "Accept-Encoding":"identity"}
    if header:
        headers["Range"]="bytes=0-2047"
    with urlopen(Request(url,headers=headers),timeout=15) as result:
        if result.geturl()!=url:
            raise ValueError("Unexpected redirect")
        data=result.read(limit if header else limit+1)
        if len(data)>limit:
            raise ValueError("Page exceeds maximum size")
        return data


def listing(n):
    text=fetch(f"{HOST}/eu-season-31/division-{n}",1000000).decode()
    recent=text.split("Recent Results</h3>",1)[-1]
    return list(dict.fromkeys(re.findall(r'/match/view/(\d+)"\s*>\s*<span class="f100 badge',recent)))[:14]


def sheet(n):
    url=f"{HOST}/match/view/{n}"
    page=fetch(url,900000).decode()
    dt=re.search(r"Scheduled for\s+(\d\d [A-Za-z]{3} 20\d\d)",page)
    date=datetime.strptime(dt[1],"%d %b %Y").date().isoformat() if dt else None
    spots=list(REPLAY.finditer(page))
    games=[]
    for i,sp in enumerate(spots):
        body=page[sp.end():spots[i+1].start() if i+1<len(spots) else None]
        heroes=list(dict.fromkeys(unescape(x) for x in SCORE.findall(body)))
        if len(heroes)!=10:
            raise ValueError(f"Expected ten score rows in public match {n}, found {len(heroes)}")
        rec=sp[2]
        # Heroes Lounge's storage path uses the upload time as the first eight hex digits.
        # This is used to prioritize checks; the replay header is authoritative for build identity.
        upload=datetime.fromtimestamp(int(rec.rsplit("/",1)[1][:8],16),timezone.utc).date().isoformat()
        games.append(dict(map=unescape(sp[1]),roster=sorted(heroes),storage_day=upload,
                          candidate_url=rec if "Abathur" in heroes else None))
    return dict(sheet=int(n),date=date,games=games)


def run():
    with ThreadPoolExecutor(max_workers=3) as pool:
        known={i for group in pool.map(listing,range(1,7)) for i in group}
        # The calendar can also contain reported matches not in the divisions' recent lists.
        calendar=fetch(HOST+"/calendar",1000000).decode()
        ids=list(dict.fromkeys(re.findall(r'/match/view/(\d+)" title="Match Details"',calendar)))
        known.update(ids[:15])
        sheets=list(pool.map(sheet,sorted(known)))
    positives=[]
    for item in sheets:
        for g in item["games"]:
            url=g["candidate_url"]
            if not url or max(item["date"] or "",g["storage_day"]) < PATCH_DAY:
                continue
            data=fetch(url,2048,True)
            magic,_,_,size=struct.unpack_from("<4s3I",data)
            if magic!=b"MPQ\x1b" or size>len(data)-16:
                raise ValueError("Invalid user-data header")
            h=target_protocol().decode_replay_header(data[16:16+size])
            v=h["m_version"]
            builds=[v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"]]
            positives.append(dict(sheet=item["sheet"],map=g["map"],url=url,builds=builds,
                                  root=h["m_ngdpRootKey"]["m_data"].hex(),header_sha256=sha256(data).hexdigest()))
    return dict(patch_day=PATCH_DAY,source=HOST+"/calendar",series=len(sheets),
                public_scoreboards=sum(len(s["games"]) for s in sheets),candidate_headers=positives,
                sheets=sheets)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--report",required=True,type=Path)
    args=cli.parse_args()
    args.report.write_text(json.dumps(run(),indent=2)+"\n",encoding="utf-8")
