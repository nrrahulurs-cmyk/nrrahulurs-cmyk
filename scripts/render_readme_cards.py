#!/usr/bin/env python3
"""Render self-contained animated GitHub profile SVG cards.

    python scripts/render_readme_cards.py
    GITHUB_TOKEN=... python scripts/render_readme_cards.py --refresh
    STATIC=1 python scripts/render_readme_cards.py

Uses pyftsubset to embed Google Fonts subsets as WOFF data URIs directly in SVG.
A local open-source font fallback supports offline previews; GitHub Actions uses
Instrument Serif and Inter from official Google Fonts repositories.
"""
from __future__ import annotations
import argparse
import base64
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from html import escape
import mimetypes
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / 'cards'
DATA_FILE = ROOT / 'data' / 'contributions.json'
USERNAME = 'nrrahulurs-cmyk'
NAME = 'Rahul Urs'
INK, MUTED, PAPER, BORDER = '#202020', '#68645F', '#F8F6F0', '#DEDAD1'
BLUE, RED, GOLD = '#325BE8', '#E26B50', '#E5AF28'
STATIC = os.getenv('STATIC', '0') == '1'
FONTS = [
    ('Editorial', 'https://raw.githubusercontent.com/google/fonts/main/ofl/instrumentserif/InstrumentSerif-Regular.ttf',
     '/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf'),
    ('Interface', 'https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf',
     '/usr/share/fonts/truetype/lato/Lato-Regular.ttf'),
]
GREEN = '#2E9E6B'
# slug, title, headline, meta, detail, colour, motif
REPOS = [
    ('morphix','Morphix','Convert and edit files, entirely on your machine.','LOCAL-FIRST DESKTOP UTILITY / PYTHON','Private by design · no uploads',BLUE,'swap'),
    ('civicpulse','CivicPulse Bengaluru','Civic grievances, governed like a system.','CIVIC TECH / PYTHON · GIS · AI','369 wards · Telegram-first · DPDP',RED,'pin'),
    ('timora','Timora','A smarter way to plan campus life.','SMART CAMPUS SCHEDULING / TYPESCRIPT','Timetables · rooms · faculty',BLUE,'clock'),
    ('glitchbound','GlitchBound','Climb the corrupted megastructure. Break the simulation.','CYBERPUNK CLIMBING GAME / HTML · THREE.JS','Energy tether · physics · Gameathon 8.0',GOLD,'tether'),
    ('explanio','Explanio','Explain ideas on a clean visual canvas.','VISUAL CANVAS / JAVA','Sketch · arrange · present',RED,'canvas'),
    ('converio','Converio','Offline file conversion, privacy first.','DESKTOP SUITE / JAVA 21 · .NET 10 · C#','No cloud · no tracking · just files',BLUE,'shield'),
]
ALSO_BUILDING = [
    ('NoteAi','Handwritten notes,\ntyped and structured.','PYTHON',BLUE),
    ('CIIRC Admin OS','Research administration,\nconnected.','TYPESCRIPT',RED),
    ('chitraAi','Image generation with\nKrea 2 Turbo.','HUGGING FACE',GOLD),
    ('Gruha Homes','A home-finding\nweb experience.','JAVASCRIPT',GREEN),
]
TOOLBOX = [
    ('LANGUAGES', [('Python',BLUE),('TypeScript',RED),('JavaScript',GOLD),('Java',BLUE),('C#',RED),('HTML / CSS',GOLD)]),
    ('BUILD', [('Three.js',BLUE),('Next.js',RED),('.NET 10',GOLD),('Desktop apps',BLUE),('Actions',RED),('GIS',GOLD)]),
    ('AI / ML', [('Document AI',BLUE),('Hugging Face',RED),('Advisory AI',GOLD),('AI products',BLUE),('Applied ML',RED)]),
]

def E(value): return escape(str(value), quote=True)

def font_faces():
    rules = []
    with TemporaryDirectory() as temp:
        for family, url, fallback in FONTS:
            source = Path(temp) / (family+'.ttf')
            target = Path(temp) / (family+'.woff')
            try:
                data = urlopen(Request(url, headers={'User-Agent':'profile-cards/1.0'}), timeout=12).read()
                if data[:4] not in (b'\x00\x01\x00\x00', b'OTTO', b'true', b'ttcf'):
                    raise ValueError('Not a font')
                source.write_bytes(data)
            except Exception as ex:
                if not Path(fallback).is_file():
                    raise RuntimeError(f'Could not load Google font {family}: {ex}') from ex
                source = Path(fallback)
                print(f'Using locally installed preview font for {family}',file=sys.stderr)
            subprocess.run([
                'pyftsubset', str(source), '--output-file='+str(target), '--flavor=woff',
                '--unicodes=U+0020-007E,U+00B7,U+2013-2014,U+2018-2019,U+201C-201D,U+2022,U+2192,U+2193,U+2197',
                '--layout-features=*','--no-hinting'
            ], check=True, capture_output=True, text=True)
            encoded = base64.b64encode(target.read_bytes()).decode('ascii')
            rules.append(f"@font-face{{font-family:'{family}';src:url(data:font/woff;base64,{encoded}) format('woff');}}")
    return ''.join(rules)

def css(fontfaces):
    motion = '''
    @keyframes rise{0%{opacity:0;transform:translateY(16px)}100%{opacity:1;transform:translateY(0)}}
    @keyframes grow{0%{opacity:.1;transform:scaleY(.05)}100%{opacity:1;transform:scaleY(1)}}
    @keyframes swing{0%{opacity:0;transform:translateY(28px) rotate(-4deg)}
      72%{opacity:1;transform:translateY(-3px) rotate(1deg)}100%{opacity:1;transform:none}}
    @keyframes cellReveal{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:none}}
    @keyframes nudge{50%{transform:translate(3px,-3px)}}
    @keyframes spin{to{transform:rotate(360deg)}}
    @keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
    @keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}
    @keyframes scroll{to{transform:translateX(-1200px)}}
    @keyframes dashflow{to{stroke-dashoffset:-28}}
    @keyframes glowpulse{0%,100%{opacity:.55}50%{opacity:1}}
    .marquee{animation:scroll 26s linear infinite}
    .flow{animation:dashflow 1.6s linear infinite}
    .glowpulse{animation:glowpulse 3.4s ease-in-out infinite}
    .orbit{transform-box:fill-box;transform-origin:center;animation:spin 26s linear infinite}
    .orbit-rev{transform-box:fill-box;transform-origin:center;animation:spin 38s linear infinite reverse}
    .pulse{animation:pulse 2.2s ease-in-out infinite}
    .floaty{animation:floaty 5s ease-in-out infinite}
    .rise{opacity:0;animation:rise .75s cubic-bezier(.19,1,.22,1) both;animation-delay:var(--d,0s)}
    .bar{transform-box:fill-box;transform-origin:center bottom;animation:grow .68s cubic-bezier(.19,1,.22,1) both;animation-delay:var(--d,0s)}
    .tileEnter{opacity:0;animation:swing .75s cubic-bezier(.2,.82,.24,1) both;animation-delay:var(--d,0s)}
    .cell{opacity:0;animation:cellReveal .4s ease-out both;animation-delay:var(--d,0s)}
    .arrow{animation:nudge 3s ease-in-out infinite 3s}
    @media(prefers-reduced-motion:reduce){
       .rise,.bar,.tileEnter,.cell,.arrow,.orbit,.orbit-rev,.pulse,.floaty,.marquee,.flow,.glowpulse{animation:none!important;opacity:1!important;transform:none!important}
       .shine-layer{display:none!important}
    }
    '''
    static='''.rise,.bar,.tileEnter,.cell,.arrow,.orbit,.orbit-rev,.pulse,.floaty,.marquee,.flow,.glowpulse{animation:none!important;opacity:1!important;transform:none!important}
    .shine-layer{display:none!important}'''
    return f'''<style><![CDATA[{fontfaces}
      text{{font-family:'Interface',Arial,sans-serif;fill:{INK}}}
      .serif{{font-family:'Editorial',Georgia,serif}}
      .muted{{fill:{MUTED}}}
      .label{{font-size:11px;letter-spacing:1.9px;font-weight:700}}
      {static if STATIC else motion}
    ]]></style>'''

def svg(w,h,body,fonts,bg=PAPER):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}" role="img">{css(fonts)}'
           f'<rect width="{w}" height="{h}" rx="13" fill="{bg}"/>{body}</svg>\n')

def line(x,y,x2,color=BORDER,width=1):
    return f'<path d="M{x} {y}H{x2}" stroke="{color}" stroke-width="{width}"/>'

def T(x,y,value,size,cls='',color=None,extra=''):
    if color and 'style="' in extra:
        extra=extra.replace('style="', f'style="fill:{color};', 1)
        fill=''
    else:
        fill=f' style="fill:{color}"' if color else ''
    return f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}"{fill} {extra}>{E(value)}</text>'


def avatar_data_uri():
    asset = ROOT/'assets'/'avatar.b64'
    if asset.is_file():
        encoded = ''.join(asset.read_text().split())
        try:
            base64.b64decode(encoded, validate=True)
            return f'data:image/webp;base64,{encoded}'
        except Exception:
            return ''
    return ''

def avatar_image(cx, base_y, height, delay='0s'):
    """Pixel avatar standing with feet at base_y; aspect ~265x560."""
    uri = avatar_data_uri()
    if not uri:
        return ''
    w = height*265/560
    return (f'<ellipse cx="{cx}" cy="{base_y+4}" rx="{w*.52:.0f}" ry="10" fill="#05081F" fill-opacity=".5"/>'
            f'<g class="floaty" style="animation-delay:{delay}">'
            f'<image x="{cx-w/2:.0f}" y="{base_y-height}" width="{w:.0f}" height="{height}" '
            f'preserveAspectRatio="xMidYMid meet" href="{uri}"/></g>')

def float_chip(x,y,label,color,delay):
    w=44+len(label)*9.2
    return (f'<g class="floaty" style="animation-delay:{delay}">'
            f'<rect x="{x}" y="{y}" width="{w:.0f}" height="32" rx="16" fill="#FFFFFF" fill-opacity=".96"/>'
            f'<circle cx="{x+17}" cy="{y+16}" r="5" fill="{color}"/>'
            + T(x+29,y+21,label,12,'label',color=INK) + '</g>')

def hero(fonts):
    s=[f'''<defs>
      <linearGradient id="panel" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#141B3D"/><stop offset=".5" stop-color="#1D2A6B"/>
        <stop offset="1" stop-color="{BLUE}"/></linearGradient>
      <radialGradient id="orb" cx=".35" cy=".3" r=".95">
        <stop offset="0" stop-color="#7D9BFF"/><stop offset=".55" stop-color="{BLUE}"/>
        <stop offset="1" stop-color="#1D2A6B"/></radialGradient>
      <linearGradient id="rule" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stop-color="{BLUE}"/><stop offset=".55" stop-color="{RED}"/>
        <stop offset="1" stop-color="{GOLD}"/></linearGradient>
      <radialGradient id="glowB" cx=".5" cy=".5" r=".5">
        <stop offset="0" stop-color="{BLUE}" stop-opacity=".24"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
      <radialGradient id="glowG" cx=".5" cy=".5" r=".5">
        <stop offset="0" stop-color="{GOLD}" stop-opacity=".26"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>
      <radialGradient id="glowR" cx=".5" cy=".5" r=".5">
        <stop offset="0" stop-color="{RED}" stop-opacity=".18"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
      <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
        <circle cx="2" cy="2" r="1.7" fill="#CFC9BB"/></pattern>
    </defs>''',
      '<circle cx="90" cy="40" r="270" fill="url(#glowB)"/>',
      '<circle cx="620" cy="470" r="290" fill="url(#glowG)"/>',
      '<circle cx="420" cy="10" r="200" fill="url(#glowR)"/>',
      '<rect x="520" y="76" width="132" height="88" fill="url(#dots)"/>',
      '<rect x="40" y="404" width="132" height="44" fill="url(#dots)" fill-opacity=".7"/>']
    s += [line(37,59,923),T(38,40,'R / U',23,color=BLUE),
       T(922,38,'GITHUB  /  PORTFOLIO  /  2026',11,'label muted',extra='text-anchor="end"'),
       T(40,124,"Hello, I'm",28,'serif rise',extra='style="--d:.05s"'),
       T(34,212,NAME,96,'serif rise',extra='style="--d:.16s"'),
       T(40,254,'Building intelligent products, solving real-world',20,'rise',extra='style="--d:.32s"'),
       T(40,284,'problems — useful tools, curious experiments & digital worlds.',20,'rise',extra='style="--d:.4s"'),
       f'<rect x="40" y="304" width="580" height="4" rx="2" fill="url(#rule)"/>',
       T(40,338,'AI / ML UNDERGRADUATE  ·  JYOTHY INSTITUTE OF TECHNOLOGY',12,'label muted rise',extra='style="--d:.5s"'),
       T(40,364,'BENGALURU, INDIA  ·  SOFTWARE  ·  AI  ·  CREATIVE CODING',12,'label muted rise',extra='style="--d:.58s"')]
    s += ['<g class="rise" style="--d:.66s"><rect x="40" y="382" width="268" height="36" rx="18" fill="#EAF5EF" stroke="#BFE3D2"/>'
          f'<circle cx="63" cy="400" r="5" fill="{GREEN}" class="pulse"/>'
          + T(80,405,'OPEN TO COLLABORATION',11,'label',color='#1E6B47') + '</g>',
          T(328,405,'SCROLL FOR THE WORK',11,'label muted rise',extra='style="--d:.72s"')]
    # avatar panel — the star
    s.append('<rect x="662" y="72" width="262" height="368" rx="16" fill="url(#panel)"/>')
    s.append('<rect x="671" y="81" width="244" height="350" rx="12" fill="none" stroke="#FFFFFF" stroke-opacity=".2"/>')
    s.append('<circle cx="793" cy="238" r="150" fill="url(#glowB)" class="glowpulse"/>')
    s.append('<circle cx="793" cy="238" r="104" fill="#FFFFFF" fill-opacity=".06"/>')
    for i,rr in enumerate((104,132)):
        cls='orbit' if i==0 else 'orbit-rev'
        s.append(f'<g class="{cls}"><circle cx="793" cy="238" r="{rr}" fill="none" stroke="#FFFFFF" stroke-opacity="{.38-i*.13}" stroke-dasharray="3 7"/>'
                 f'<circle cx="{793+rr}" cy="238" r="{5-i}" fill="{(RED,GOLD)[i]}"/></g>')
    av = avatar_image(793, 392, 292)
    if av:
        s.append(av)
    else:
        s.append(f'<circle cx="793" cy="238" r="76" fill="url(#orb)"/>'
                 + T(793,268,'RU',72,'serif',color='white',extra='text-anchor="middle" style="fill:white"'))
    s += [T(793,420,'AI · ML · WEB · GAMES',11,'label',color='white',extra='text-anchor="middle" style="fill:white;letter-spacing:2.6px"'),
          float_chip(626,104,'AI / ML',BLUE,'0s'),
          float_chip(832,150,'12 REPOS',RED,'1.2s'),
          float_chip(636,336,'BLR · IN',GOLD,'2.1s')]
    if not STATIC:
        s.append(f'''<defs><linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0">
             <stop offset="0" stop-color="{BLUE}" stop-opacity="0"/>
             <stop offset=".5" stop-color="#C8D3FF" stop-opacity=".6"/>
             <stop offset="1" stop-color="{BLUE}" stop-opacity="0"/>
             <animate attributeName="gradientTransform" from="-2 0" to="2 0"
                dur="4s" begin="3s" repeatCount="indefinite" />
             </linearGradient></defs>
             <text x="34" y="212" font-size="96" class="serif shine-layer"
                fill="url(#sweep)">{E(NAME)}</text>''')
    return svg(960,472,''.join(s),fonts)

def marquee(fonts):
    words=[('AI / ML',BLUE),('WEB',RED),('GAMES',GOLD),('DESKTOP APPS','#7D9BFF'),
           ('CIVIC TECH',RED),('CREATIVE CODING',GOLD),('BENGALURU','#7D9BFF'),
           ('OPEN SOURCE',RED)]
    seg=''; x=0
    for word,color in words:
        seg+=f'<circle cx="{x+8}" cy="27" r="4" fill="{color}"/>'
        seg+=T(x+22,33,word,15,'label',color='white',extra='style="fill:white;letter-spacing:3px"')
        x+=52+len(word)*11.36
    # segment is ~1200 wide; duplicate for a seamless loop
    body=(f'<defs><clipPath id="mqclip"><rect width="960" height="54" rx="13"/></clipPath></defs>'
          '<rect width="960" height="54" rx="13" fill="#171A26"/>'
          f'<g clip-path="url(#mqclip)"><g class="marquee"><g>{seg}</g>'
          f'<g transform="translate(1200,0)">{seg}</g></g></g>')
    return svg(960,54,body,fonts,bg='#171A26')

def section_header(fonts,num,title,sub,color):
    s=[f'<defs><linearGradient id="sh{num}" x1="0" y1="0" x2="1" y2="0">'
       f'<stop offset="0" stop-color="{color}"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>',
       T(880,86,num,84,'serif',color,extra=f'style="fill:{color};opacity:.12" text-anchor="end"'),
       f'<rect x="38" y="30" width="34" height="5" rx="2.5" fill="{color}"/>',
       T(38,86,title,46,'serif rise',extra='style="--d:.05s"'),
       T(922,80,sub,11,'label muted',extra='text-anchor="end"'),
       f'<rect x="38" y="100" width="884" height="2" fill="url(#sh{num})"/>']
    return svg(960,116,''.join(s),fonts)

def activity_data():
    try: obj=json.loads(DATA_FILE.read_text())
    except FileNotFoundError: return []
    days=[]
    for item in obj.get('days',[]):
        try: days.append((date.fromisoformat(item['date']),max(0,int(item.get('count',item.get('contributionCount',0))))) )
        except (ValueError,KeyError,TypeError): pass
    return sorted(days)

def statistics(days):
    if not days:return None
    counts=dict(days)
    today=date.today()
    cur=today if counts.get(today,0)>0 else today-timedelta(days=1)
    streak=0
    while counts.get(cur,0)>0:
        streak+=1;cur-=timedelta(days=1)
    monthly=defaultdict(int)
    for d,n in days: monthly[d.strftime('%Y-%m')]+=n
    return {'total':sum(n for _,n in days),'active':sum(n>0 for _,n in days),
            'streak':streak,'best':max(days,key=lambda item:(item[1],item[0])),
            'months':monthly}

def graph(fonts,days):
    stats=statistics(days)
    s=[T(38,42,'A year in commits',30,'serif rise',extra='style="--d:.68s"'),line(38,55,922)]
    if stats:
        label=f"{stats['total']:,} CONTRIBUTIONS · {stats['active']} ACTIVE DAYS"
        w=44+len(label)*7.4
        s.append(f'<rect x="{922-w:.0f}" y="14" width="{w:.0f}" height="30" rx="15" fill="#EAF0FF" stroke="#C8D3FF"/>'
                 f'<circle cx="{922-w+18:.0f}" cy="29" r="4.5" fill="{BLUE}" class="pulse"/>'
                 + T(922-w+31,34,label,11,'label',color='#24449E'))
    else:
        s.append(T(923,36,'AWAITING FIRST SYNC',11,'label muted',extra='text-anchor="end"'))
    counts=dict(days);today=date.today()
    start=today-timedelta(days=(today.weekday()+1)%7)-timedelta(weeks=52)
    for col in range(53):
        for row in range(7):
            day=start+timedelta(days=col*7+row)
            if day>today:continue
            n=counts.get(day,0)
            color=('#E6E2D9' if not n else '#CED8FD' if n==1 else '#9DB5FF' if n<=3 else '#6787F2' if n<=7 else BLUE)
            x=51+col*16.3;y=72+row*16
            s.append(f'<rect x="{x:.1f}" y="{y}" width="13" height="13" rx="2.3" fill="{color}" class="cell" style="--d:{.82+col*.014+row*.01:.3f}s"/>')
    s.append(T(51,204,'LAST 365 DAYS / PUBLIC CONTRIBUTIONS' if stats else 'ACTIVITY APPEARS AFTER THE FIRST SCHEDULED SYNC',11,'label muted'))
    s.append(T(742,204,'LESS',10,'label muted'))
    for i,col in enumerate(('#E6E2D9','#CED8FD','#9DB5FF','#6787F2',BLUE)):
        s.append(f'<rect x="{778+i*15}" y="194" width="11" height="11" rx="2" fill="{col}"/>')
    s.append(T(923,204,'MORE',10,'label muted',extra='text-anchor="end"'))
    return svg(960,221,''.join(s),fonts)

def monthly(fonts,days):
    s=[f'<defs><linearGradient id="barG" x1="0" y1="1" x2="0" y2="0">'
       f'<stop offset="0" stop-color="#1D2A6B"/><stop offset="1" stop-color="#7D9BFF"/></linearGradient>'
       f'<linearGradient id="barPeak" x1="0" y1="1" x2="0" y2="0">'
       f'<stop offset="0" stop-color="{RED}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient></defs>',
       T(38,41,'The rhythm of building',32,'serif rise',extra='style="--d:1.14s"'),
       T(38,70,'CONTRIBUTIONS BY MONTH  /  LAST 12 MONTHS',11,'label muted'),line(38,85,923)]
    st=statistics(days)
    if not st:
        s += [T(50,168,'Your real contribution statistics will appear here.',23,'serif muted'),
              T(50,202,'This preview uses no invented counts.',13,'muted')]
    else:
        today=date.today();months=[]
        for i in range(11,-1,-1):
            y=today.year;m=today.month-i
            while m<=0:y-=1;m+=12
            months.append(f'{y}-{m:02d}')
        vals=[st['months'].get(m,0) for m in months]
        peak=max(max(vals),1);best=max(range(12),key=lambda idx:vals[idx])
        for frac in (.33,.66,1.0):
            gy=226-round(106*frac)
            s.append(f'<path d="M55 {gy}H913" stroke="{BORDER}" stroke-dasharray="2 6"/>')
        for i,(m,n) in enumerate(zip(months,vals)):
            bh=max(2,round(n/peak*106));x=60+i*74;y=226-bh
            fill='url(#barPeak)' if i==best else ('url(#barG)' if n else '#E6E2D9')
            s.append(f'<rect x="{x}" y="{y}" width="35" height="{bh}" rx="5" fill="{fill}" class="bar" style="--d:{1.25+i*.058:.3f}s"/>')
            if i==best and n:
                s.append(f'<g class="rise" style="--d:2s"><rect x="{x-14}" y="{y-34}" width="63" height="24" rx="12" fill="{INK}"/>'
                         + T(x+17,y-18,f'PEAK {n}',10.5,'label',color='white',
                             extra='text-anchor="middle" style="fill:white"') + '</g>')
            s.append(T(x+17,248,date(int(m[:4]),int(m[5:]),1).strftime('%b'),11,'muted',extra='text-anchor="middle"'))
        s.append(line(55,226,913))
        bestday=st['best'][0].strftime('%d %b %Y')
        s.append(T(40,287,f"{st['total']:,} CONTRIBUTIONS    {st['active']} ACTIVE DAYS    {st['streak']} DAY STREAK",13))
        s.append(T(916,287,f"BUSIEST: {bestday}  ·  {st['best'][1]}",11,'muted',extra='text-anchor="end"'))
    return svg(960,309,''.join(s),fonts)

def tile(fonts,title,color,subtitle,num,delay,repo):
    gid='tile'+title.lower()
    s=[f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
       f'<stop offset="0" stop-color="{color}"/><stop offset="1" stop-color="#202020" stop-opacity=".55"/></linearGradient></defs>'
       f'<rect width="306" height="254" rx="13" fill="url(#{gid})"/>',
       f'<path d="M18 236 L294 14" stroke="#FFF" stroke-opacity=".19"/>',
       '<circle cx="258" cy="199" r="92" stroke="white" stroke-opacity=".2" fill="none"/>',
       '<circle cx="258" cy="199" r="54" stroke="white" stroke-opacity=".13" fill="none"/>',
       T(286,120,num,96,'serif',color='white',extra='text-anchor="end" style="fill:white;opacity:.14"'),
       T(24,40,f'{num} / {repo}',11,'label',color='white'),
       T(22,134,title,54,'serif tileEnter',color='white',extra=f'style="fill:white;--d:{delay:.2f}s"'),
       T(24,171,subtitle,14,'rise',color='white',extra=f'style="fill:white;--d:{delay+.16:.2f}s"'),
       '<path d="M24 218 H281" stroke="white" stroke-opacity=".65"/>',
       T(24,240,'OPEN PROJECT',11,'label',color='white'),
       '<g class="arrow" stroke="white" stroke-width="2" fill="none"><path d="M255 233 L283 205 M265 205 H283 V223"/></g>']
    return svg(306,254,''.join(s),fonts,bg=color)

def motif(kind,color,x=852,y=86):
    """Small line motif per project, drawn in a 72x72 box centred on x,y."""
    c=color
    if kind=='swap':
        body=(f'<path d="M{x-26} {y-14}H{x+14}M{x+2} {y-26}L{x+16} {y-14}L{x+2} {y-2}" />'
              f'<path d="M{x+26} {y+14}H{x-14}M{x-2} {y+2}L{x-16} {y+14}L{x-2} {y+26}" />')
    elif kind=='pin':
        body=(f'<path d="M{x} {y+30}C{x-22} {y+8} {x-24} {y-6} {x-24} {y-14}'
              f'A24 24 0 1 1 {x+24} {y-14}C{x+24} {y-6} {x+22} {y+8} {x} {y+30}Z"/>'
              f'<circle cx="{x}" cy="{y-14}" r="8"/>')
    elif kind=='clock':
        body=(f'<circle cx="{x}" cy="{y}" r="28"/><path d="M{x} {y-16}V{y}L{x+13} {y+8}"/>'
              f'<path d="M{x} {y-28}V{y-21}M{x+28} {y}H{x+21}M{x} {y+28}V{y+21}M{x-28} {y}H{x-21}"/>')
    elif kind=='tether':
        body=(f'<circle cx="{x-20}" cy="{y+24}" r="7"/><circle cx="{x+24}" cy="{y-26}" r="5"/>'
              f'<path d="M{x-15} {y+18}Q{x+6} {y-6} {x+20} {y-21}" stroke-dasharray="4 5"/>'
              f'<path d="M{x-30} {y+34}H{x+30}" stroke-opacity=".45"/>')
    elif kind=='note':
        body=(f'<rect x="{x-20}" y="{y-30}" width="40" height="58" rx="4"/>'
              f'<path d="M{x-11} {y-14}H{x+11}M{x-11} {y-2}H{x+11}M{x-11} {y+10}H{x+3}"/>')
    elif kind=='canvas':
        body=(f'<rect x="{x-30}" y="{y-24}" width="60" height="48" rx="6"/>'
              f'<circle cx="{x-14}" cy="{y-6}" r="6"/><rect x="{x+4}" y="{y-14}" width="16" height="12" rx="3"/>'
              f'<path d="M{x-8} {y-6}H{x+4}M{x-14} {y}V{y+12}H{x+12}"/>'
              f'<circle cx="{x+12}" cy="{y+12}" r="4"/>')
    else:  # shield
        body=(f'<path d="M{x} {y-30}L{x+24} {y-20}V{y+2}C{x+24} {y+18} {x+12} {y+26} {x} {y+32}'
              f'C{x-12} {y+26} {x-24} {y+18} {x-24} {y+2}V{y-20}Z"/>'
              f'<path d="M{x-10} {y}L{x-3} {y+8}L{x+12} {y-10}"/>')
    return (f'<circle cx="{x}" cy="{y}" r="46" fill="{c}" fill-opacity=".08"/>'
            f'<g fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">{body}</g>')


def scene(kind,color):
    """Distinctive mini visual per project inside panel x716..924, y26..184."""
    c=color; out=[]
    if kind=='swap':  # Morphix: file chips converting
        for (x,y,lab) in [(742,52,'PDF'),(742,124,'DOC')]:
            out.append(f'<rect x="{x}" y="{y}" width="62" height="34" rx="8" fill="#FFFFFF" stroke="{BORDER}"/>'
                       + T(x+31,y+22,lab,13,'label',extra='text-anchor="middle"'))
        for (x,y,lab) in [(838,52,'PNG'),(838,124,'MD')]:
            out.append(f'<rect x="{x}" y="{y}" width="62" height="34" rx="8" fill="{c}"/>'
                       + T(x+31,y+22,lab,13,'label',color='white',
                           extra='text-anchor="middle" style="fill:white"'))
        out.append(f'<g fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round">'
                   f'<path d="M810 69H832M824 61L833 69L824 77" class="flow" stroke-dasharray="5 4"/>'
                   f'<path d="M832 141H810M818 133L809 141L818 149" class="flow" stroke-dasharray="5 4"/></g>')
    elif kind=='pin':  # CivicPulse: ward grid + pin
        for gx in range(6):
            for gy in range(4):
                op=.12+.14*((gx*7+gy*3)%5)/4
                out.append(f'<rect x="{736+gx*30}" y="{44+gy*30}" width="24" height="24" rx="5" '
                           f'fill="{c}" fill-opacity="{op:.2f}"/>')
        out.append(motif('pin',c,852,96))
    elif kind=='clock':  # Timora: timetable blocks
        blocks=[(0,0,2,BLUE),(2,0,1,RED),(3,0,2,GOLD),(0,1,1,GOLD),(1,1,3,BLUE),
                (4,1,1,RED),(0,2,2,RED),(2,2,1,GOLD),(3,2,2,BLUE)]
        for gx,gy,span,col in blocks:
            out.append(f'<rect x="{738+gx*35}" y="{46+gy*40}" width="{span*35-7}" height="30" rx="7" '
                       f'fill="{col}" fill-opacity=".85"/>')
        out.append(f'<path d="M738 38V172" stroke="{INK}" stroke-opacity=".35" stroke-dasharray="3 5"/>')
    elif kind=='tether':  # GlitchBound: megastructure + tether
        for x,w,h in [(736,34,96),(776,26,132),(808,38,76),(852,28,118),(886,30,88)]:
            out.append(f'<rect x="{x}" y="{176-h}" width="{w}" height="{h}" fill="#232946"/>')
            for wy in range(176-h+12,168,18):
                out.append(f'<rect x="{x+7}" y="{wy}" width="6" height="6" fill="{GOLD}" fill-opacity=".8"/>')
        out.append(f'<path d="M752 150Q806 60 868 44" fill="none" stroke="{c}" stroke-width="3" '
                   f'stroke-dasharray="6 5" class="flow" stroke-linecap="round"/>'
                   f'<circle cx="752" cy="150" r="8" fill="{RED}"/>'
                   f'<circle cx="868" cy="44" r="6" fill="{c}" class="pulse"/>'
                   f'<path d="M728 176H916" stroke="{INK}" stroke-opacity=".4"/>')
    elif kind=='canvas':  # Explanio: nodes + sticky notes
        out.append(f'<rect x="738" y="44" width="168" height="124" rx="10" fill="#FFFFFF" stroke="{BORDER}"/>')
        out.append(f'<path d="M776 84H838M776 84V128H858M838 84V116" fill="none" stroke="{c}" '
                   f'stroke-width="2.5" stroke-dasharray="5 4" class="flow"/>')
        out.append(f'<rect x="748" y="62" width="56" height="44" rx="6" fill="{GOLD}" fill-opacity=".85"/>')
        out.append(f'<rect x="838" y="62" width="52" height="40" rx="6" fill="{BLUE}" fill-opacity=".85"/>')
        out.append(f'<circle cx="858" cy="128" r="17" fill="{RED}" fill-opacity=".9"/>')
        out.append(T(776,90,'IDEA',11,'label',color='white',extra='text-anchor="middle" style="fill:white"'))
    else:  # Converio: shield + format chips
        out.append(motif('shield',c,786,102))
        for i,lab in enumerate(('PDF','DOCX','MP4')):
            y=52+i*44
            out.append(f'<rect x="842" y="{y}" width="66" height="32" rx="16" fill="#FFFFFF" stroke="{BORDER}"/>'
                       f'<circle cx="860" cy="{y+16}" r="4.5" fill="{c}"/>'
                       + T(872,y+21,lab,12,'label'))
    return ''.join(out)

def repo(fonts,r,idx):
    slug,title,description,meta,detail,color,kind=r
    d=.2+.1*idx
    s=[f'<defs><linearGradient id="wash{idx}" x1="0" y1="0" x2="1" y2="0">'
       f'<stop offset="0" stop-color="{color}" stop-opacity=".12"/>'
       f'<stop offset=".62" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
       f'<rect width="960" height="210" rx="13" fill="url(#wash{idx})"/>',
       f'<rect x="0" y="0" width="960" height="5" fill="{color}"/>',
       T(676,196,f'{idx+1:02}',118,'serif',color,extra=f'style="fill:{color};opacity:.07" text-anchor="end"'),
       f'<rect x="716" y="26" width="208" height="158" rx="12" fill="#FFFFFF" fill-opacity=".55" stroke="{BORDER}"/>',
       f'<g class="rise" style="--d:{d+.18:.2f}s">{scene(kind,color)}</g>',
       T(34,64,f'{idx+1:02}',28,'serif rise',color,extra=f'style="fill:{color};--d:{d:.2f}s"'),
       f'<path d="M90 30 V178" stroke="{BORDER}"/>',
       T(118,72,title,40,'serif rise',extra=f'style="--d:{d+.04:.2f}s"'),
       T(119,112,description,18.5,'rise',extra=f'style="--d:{d+.13:.2f}s"'),
       T(119,148,meta,11,'label muted'),
       T(119,178,detail,13,'muted rise',extra=f'style="--d:{d+.22:.2f}s"'),
       f'<g class="arrow" stroke="{color}" stroke-width="2.5" fill="none">'
       f'<path d="M648 52 L676 24 M657 24 H676 V43"/></g>']
    return svg(960,210,''.join(s),fonts)

def chip(x,y,label,color,delay):
    w=34+len(label)*8.6
    return (f'<g class="rise" style="--d:{delay:.2f}s">'
            f'<rect x="{x}" y="{y}" width="{w:.0f}" height="38" rx="19" fill="#FFFFFF" stroke="{BORDER}"/>'
            f'<circle cx="{x+19}" cy="{y+19}" r="5" fill="{color}"/>'
            + T(x+32,y+25,label,15) + '</g>', w)


def toolbox(fonts):
    s=[f'<defs><linearGradient id="tbwash" x1="0" y1="0" x2="1" y2="1">'
       f'<stop offset="0" stop-color="{BLUE}" stop-opacity=".07"/>'
       f'<stop offset=".55" stop-color="{RED}" stop-opacity=".04"/>'
       f'<stop offset="1" stop-color="{GOLD}" stop-opacity=".08"/></linearGradient></defs>'
       '<rect width="960" height="300" rx="13" fill="url(#tbwash)"/>']
    y=34; delay=.15
    for gi,(group,items) in enumerate(TOOLBOX):
        bar=(BLUE,RED,GOLD)[gi%3]
        s.append(f'<rect x="38" y="{y+4}" width="5" height="30" rx="2.5" fill="{bar}"/>')
        s.append(T(56,y+25,group,11,'label muted'))
        x=196
        for label,color in items:
            node,w=chip(x,y,label,color,delay); delay+=.05
            if x+w>922:
                x=196; y+=52; node,w=chip(x,y,label,color,delay)
            s.append(node); x+=w+12
        y+=64
    s.append(line(38,y+2,922))
    s.append(T(38,y+38,'Plus an AI/ML degree in progress — and a habit of shipping the experiment.',
               16,'serif muted rise',extra='style="--d:.9s"'))
    s.append(T(922,y+38,'EST. BENGALURU',10.5,'label muted',extra='text-anchor="end"'))
    return svg(960,300,''.join(s),fonts)

def also_building(fonts):
    s=[T(38,46,'Also building',30,'serif rise',extra='style="--d:.1s"'),
       T(922,40,'MORE FROM THE WORKBENCH',11,'label muted',extra='text-anchor="end"'),line(38,60,922)]
    for i,(title,desc,meta,color) in enumerate(ALSO_BUILDING):
        x=38+i*228
        if i:s.append(f'<path d="M{x-18} 82 V196" stroke="{BORDER}"/>')
        s += [f'<rect x="{x}" y="80" width="52" height="5" rx="2.5" fill="{color}"/>',
              f'<g class="arrow" stroke="{color}" stroke-width="2" fill="none">'
              f'<path d="M{x+168} 96 L{x+188} 76 M{x+176} 76 H{x+188} V88"/></g>',
              T(x,132,title,24,'serif rise',extra=f'style="--d:{.2+i*.1:.2f}s"')]
        for j,part in enumerate(desc.split('\n')):
            s.append(T(x,158+j*21,part,14,'muted'))
        s.append(T(x,214,meta,10.5,'label muted'))
    return svg(960,238,''.join(s),fonts)


def footer(fonts):
    s=[f'''<defs><linearGradient id="foot" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#171A26"/><stop offset=".6" stop-color="#202020"/>
        <stop offset="1" stop-color="#1D2A6B"/></linearGradient>
        <radialGradient id="footGlow" cx=".5" cy=".5" r=".5">
        <stop offset="0" stop-color="{BLUE}" stop-opacity=".5"/>
        <stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient></defs>''',
       '<rect width="960" height="232" rx="13" fill="url(#foot)"/>',
       '<circle cx="826" cy="116" r="150" fill="url(#footGlow)" class="glowpulse"/>']
    for i,rr in enumerate((86,116)):
        cls='orbit' if i==0 else 'orbit-rev'
        s.append(f'<g class="{cls}"><circle cx="826" cy="116" r="{rr}" fill="none" stroke="#FFFFFF" '
                 f'stroke-opacity="{.3-i*.12}" stroke-dasharray="3 7"/>'
                 f'<circle cx="{826+rr}" cy="116" r="{4-i}" fill="{(GOLD,RED)[i]}"/></g>')
    av=avatar_image(826,206,168,delay='1s')
    if av:
        s.append(av)
    s += [T(40,54,'SAY HELLO',11,'label',color='#B9C6FF',extra='style="fill:#B9C6FF"'),
          T(38,116,"Let's build something useful.",46,'serif rise',color='white',extra='style="fill:white;--d:.1s"'),
          T(40,154,'Open to collaboration, internships and interesting problems.',16,'rise',color='#D8DCEC',extra='style="fill:#D8DCEC;--d:.25s"'),
          '<g class="rise" style="--d:.4s"><rect x="40" y="174" width="252" height="38" rx="19" fill="#FFFFFF"/>'
          + T(156,198,'OPEN GITHUB',12,'label',color=INK,extra='text-anchor="middle"')
          + f'<g stroke="{INK}" stroke-width="2" fill="none"><path d="M228 200 L242 186 M233 186 H242 V195"/></g></g>',
          T(316,198,'Bengaluru, India',13,'label',color='#D8DCEC',extra='style="fill:#D8DCEC"')]
    return svg(960,232,''.join(s),fonts,bg='#171A26')

def refresh():
    token=os.getenv('GITHUB_TOKEN')
    if not token: raise RuntimeError('GITHUB_TOKEN required for --refresh')
    query='''query($login: String!) { user(login:$login) { contributionsCollection {
       contributionCalendar { totalContributions weeks { contributionDays {date contributionCount} } }
    } } }'''
    data=json.dumps({'query':query,'variables':{'login':USERNAME}}).encode()
    request=Request('https://api.github.com/graphql',data=data,headers={
        'Authorization':f'Bearer {token}','Content-Type':'application/json','User-Agent':'profile-cards/1.0'})
    with urlopen(request,timeout=30) as response:payload=json.load(response)
    if payload.get('errors'):raise RuntimeError(f"GitHub GraphQL: {payload['errors']}")
    calendar=payload['data']['user']['contributionsCollection']['contributionCalendar']
    days=[{'date':day['date'],'count':int(day['contributionCount'])}
          for week in calendar['weeks'] for day in week['contributionDays']]
    DATA_FILE.parent.mkdir(parents=True,exist_ok=True)
    DATA_FILE.write_text(json.dumps({'username':USERNAME,'source':'github_graphql',
       'refreshed_at':datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
       'total':calendar['totalContributions'],'days':days},indent=2)+'\n')
    print(f'Fetched {len(days)} real contribution days')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true',help='Update JSON from authenticated GitHub GraphQL')
    args=parser.parse_args()
    if args.refresh:refresh()
    days=activity_data()
    fonts=font_faces()
    CARDS.mkdir(parents=True,exist_ok=True)
    content={
      'hero.svg':hero(fonts), 'marquee.svg':marquee(fonts),
      'header-activity.svg':section_header(fonts,'01','Activity','THE LAST 365 DAYS',BLUE),
      'header-featured.svg':section_header(fonts,'02','Featured work','SIX PROJECTS, SHIPPED',RED),
      'header-toolbox.svg':section_header(fonts,'03','Toolbox','WHAT I BUILD WITH',GOLD),
      'contributions.svg':graph(fonts,days), 'activity.svg':monthly(fonts,days),
      'build.svg':tile(fonts,'BUILD',BLUE,'Useful tools. Thoughtful systems.','01',1.67,'TIMORA'),
      'play.svg':tile(fonts,'PLAY',RED,'Side quests. Digital worlds.','02',1.81,'GLITCHBOUND'),
      'learn.svg':tile(fonts,'LEARN',GOLD,'Ideas, drawn clearly.','03',1.95,'EXPLANIO'),
      'toolbox.svg':toolbox(fonts), 'also-building.svg':also_building(fonts),
      'footer.svg':footer(fonts),
    }
    for i,r in enumerate(REPOS):content[f'repo-{r[0]}.svg']=repo(fonts,r,i)
    # Exactly 10 cards stay directly in cards/ so the existing refresh
    # workflow (which validates and commits cards/*.svg) keeps passing;
    # the static project/toolbox/footer cards live in cards/more/.
    more={f'repo-{r[0]}.svg' for r in REPOS}|{'also-building.svg','toolbox.svg','footer.svg'}
    (CARDS/'more').mkdir(parents=True,exist_ok=True)
    for filename,body in content.items():
        target=(CARDS/'more'/filename) if filename in more else (CARDS/filename)
        target.write_text(body,encoding='utf-8')
        if filename in more:(CARDS/filename).unlink(missing_ok=True)
    print(f'Rendered {len(content)} SVG cards ({"STATIC final frame" if STATIC else "animated"})')

if __name__ == '__main__':main()