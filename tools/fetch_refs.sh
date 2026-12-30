#!/bin/bash
# 从 Wikimedia Commons 抓取参考照片（只用于对照，不进包）
out="$1"; mkdir -p "$out"
q() { python3 - "$1" <<'P'
import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1]))
P
}
one() { n="$1"; s=$(q "$2"); curl -s -m 20 -A "refs-fetch/1.0" "https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=6&gsrsearch=$s%20filetype:bitmap&prop=imageinfo&iiprop=url&iiurlwidth=640&format=json" | python3 -c "
import json,sys
d=json.load(sys.stdin).get('query',{}).get('pages',{})
for i,p in enumerate(d.values()): print(p['imageinfo'][0]['thumburl'], '$out/$n'+'_%d.jpg'%i)" ; }
export -f one q; export out
{ one dusty "dusty car abandoned dust" & one barn "barn find car dust" & one foam "car wash foam snow foam" & one jet "pressure washer car washing" & one hex "car detailing studio lights" & one rr "Rolls-Royce Ghost interior" & one seat "Rolls-Royce rear seat interior" & one star "starlight headliner" & one beads "water beading car paint" & one write "wash me dirty car window" & one leaves "abandoned car leaves windshield" & wait; } > "$out/urls.txt"
xargs -P 8 -L1 sh -c 'curl -sL -m 25 -A "refs-fetch/1.0" -o "$1" "$0"' < "$out/urls.txt"
