"""Render a source-backed English portfolio board as PNG and editable SVG."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from pygments import lex
from pygments.lexers import CSharpLexer, PythonLexer
from pygments.styles import get_style_by_name
import base64, hashlib, html, json, textwrap

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/coding-board'
OUT.mkdir(parents=True, exist_ok=True)
CS = 'My project/Assets/MyPetDemo/'
W, H = 3600, 2240
BG, INK, MUTED, ORANGE = '#F6F3EE', '#302E2B', '#74665D', '#CF8B63'
FONT = Path('C:/Windows/Fonts')
FONTS = {'regular': 'segoeui.ttf', 'bold': 'segoeuib.ttf', 'mono': 'consola.ttf'}

def font(size, kind='regular'):
    return ImageFont.truetype(str(FONT / FONTS[kind]), round(size))

specs = [
    ('Sensor packets', CS+'PetSensorHub.cs', '                    SubmitToF(packet.distance_m, source);', 4,
     'Distance, sound and touch enter Unity as one coherent sensor frame, keeping perception separate from the response.'),
    ('Speech to intent', 'tools/mypet_llm_gateway.py', '        packet = {\n            "type": "speech",', 8,
     'Streaming ASR turns microphone audio into a final transcript, then returns it to the normal event pipeline.'),
    ('Head or hand tracking', CS+'PetOwnerTargetProvider.cs', '            if (sensors.HandNearFresh)', 10,
     'A nearby hand takes focus; otherwise, a confident face becomes the target. Tracking runs locally in Unity.'),
    ('Local or cloud decision', 'tools/mypet_llm_gateway.py', '        cloud_voice_command =', 3,
     'Simple events use local rules. Voice commands can request a cloud decision without blocking incoming sensor data.'),
    ('Duplicate protection', CS+'PetLLMActionBridge.cs', '                if (recentIds.Contains(plan.requestId))', 8,
     'A request-ID cache rejects repeated action plans before they reach the shared decision coordinator.'),
    ('Fresh input wins', CS+'PetDecisionCoordinator.cs', '                pending.RemoveAll(e => e.expires <= now', 4,
     'New input replaces waiting events of equal or lower priority. Short expiry limits prevent a backlog of old reactions.'),
    ('Adjustable daily rhythm', CS+'PetRuntimeProfile.cs', '        public float friendliness', 10,
     'Personality traits and daily time blocks tune the baseline behavior, while live interaction can take priority.'),
    ('Smooth motion playback', CS+'Pet14DemoController.cs', '            var motion = motions[index];', 5,
     'The selected animation is blended into the current pose. A playback event keeps body-turn control in sync.'),
    ('Runtime feedback', CS+'PetDecisionCoordinator.cs', '                byte[] bytes = Encoding.UTF8.GetBytes(json);', 3,
     'Unity sends its current state and profile back to the local gateway, giving the next decision recent context.'),
]

manifest = []
style = get_style_by_name('github-dark')

def code_shot(index, spec):
    title, rel, anchor, count, caption = spec
    source = (ROOT / rel).read_text(encoding='utf-8-sig')
    offset = source.index(anchor)
    start = source[:offset].count('\n')
    lines = source.splitlines()[start:start+count]
    # Remove only shared indentation; all code characters remain unchanged.
    snippet = textwrap.dedent('\n'.join(lines))
    lines = snippet.splitlines()
    cw, ch = 1252, 680
    im = Image.new('RGB', (cw, ch), '#20242B')
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, cw, 85), fill='#292E36')
    d.text((34, 25), Path(rel).name, font=font(30,'mono'), fill='#E3E5E8')
    label = f'L{start+1}–{start+count}'
    d.text((cw-35-d.textlength(label,font=font(27,'mono')),29),label,font=font(27,'mono'),fill='#A5AFBB')
    lexer = PythonLexer() if rel.endswith('.py') else CSharpLexer()
    token_lines=[[]]
    for tok, val in lex(snippet, lexer):
        color = '#' + (style.style_for_token(tok).get('color') or 'E0E4EA')
        parts=val.split('\n')
        for i, piece in enumerate(parts):
            if piece: token_lines[-1].append((piece,color))
            if i<len(parts)-1: token_lines.append([])
    # Editor-style visual wrapping preserves complete source lines at a readable size.
    for fs in range(32,21,-1):
        rows=[]
        for i,line in enumerate(lines):
            row=[]; xx=105; number=str(start+i+1)
            for word,color in token_lines[i]:
                for char in word:
                    ff=ImageFont.truetype(str(FONT/'msyh.ttc'),fs) if ord(char)>0x2fff else font(fs,'mono')
                    step=d.textlength(char,font=ff)
                    if xx+step > cw-30:
                        rows.append((number,row)); row=[];xx=105;number=''
                    row.append((char,color,ff)); xx+=step
            rows.append((number,row))
        if len(rows)*fs*1.4 <= ch-140: break
    lh=fs*1.4
    top=108+max(0,(ch-135-lh*len(rows))/2)
    for i,(number,row) in enumerate(rows):
        y=top+i*lh
        d.text((24,y),number or '›',font=font(fs-2,'mono'),fill='#8B97A6')
        xx=105
        for char,color,ff in row:
            d.text((xx,y),char,font=ff,fill=color)
            xx+=d.textlength(char,font=ff)
    path=OUT/f'code-{index:02d}.png'; im.save(path)
    manifest.append(dict(number=index,title=title,file=rel,start_line=start+1,end_line=start+count,
                         excerpt=snippet,sha256=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest(),caption=caption))
    return path

shots=[code_shot(i+1,s) for i,s in enumerate(specs)]

im=Image.new('RGB',(W,H),BG)
d=ImageDraw.Draw(im)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',f'<rect width="{W}" height="{H}" fill="{BG}"/>']

def rect(x,y,w,h,fill,stroke=None,r=0):
    d.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=fill,outline=stroke,width=2)
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"'+(f' stroke="{stroke}" stroke-width="2"' if stroke else '')+'/>')

def text(x,y,value,size=30,color=INK,kind='regular',align='left'):
    ff=font(size,kind)
    tw=d.textlength(value,font=ff)
    xx=x-tw/2 if align=='center' else x-tw if align=='right' else x
    # Pillow anchor lt and SVG hanging baseline produce the same editable layout.
    d.text((xx,y),value,font=ff,fill=color,anchor='lt')
    weight='600' if kind=='bold' else '400'
    svg.append(f'<text x="{xx:.2f}" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" dominant-baseline="text-before-edge">{html.escape(value)}</text>')

def paragraph(x,y,value,width,size=28,color=MUTED,line=38):
    words=value.split(); lines=[]; current=''
    for word in words:
        trial=(current+' '+word).strip()
        if current and d.textlength(trial,font=font(size))>width: lines.append(current);current=word
        else:current=trial
    if current:lines.append(current)
    for i,ln in enumerate(lines):text(x,y+i*line,ln,size,color)
    return len(lines)*line

def path(points,color='#9D9A94',width=3,dashed=False,arrow=False):
    if dashed:
        for (x1,y1),(x2,y2) in zip(points,points[1:]):
            length=((x2-x1)**2+(y2-y1)**2)**.5
            for s in range(0,int(length),20):
                e=min(s+10,length);t=s/max(1,length);u=e/max(1,length)
                d.line((x1+(x2-x1)*t,y1+(y2-y1)*t,x1+(x2-x1)*u,y1+(y2-y1)*u),fill=color,width=width)
    else:d.line(points,fill=color,width=width,joint='curve')
    sv=' '.join(f'{x},{y}' for x,y in points)
    svg.append(f'<polyline points="{sv}" fill="none" stroke="{color}" stroke-width="{width}"'+(' stroke-dasharray="10 10"' if dashed else '')+'/>')
    if arrow:
        (x0,y0),(x,y)=points[-2:];dx=x-x0;dy=y-y0;length=max(1,(dx*dx+dy*dy)**.5);ux,uy=dx/length,dy/length
        tri=[(x,y),(x-ux*15-uy*7,y-uy*15+ux*7),(x-ux*15+uy*7,y-uy*15-ux*7)]
        d.polygon(tri,fill=color);svg.append('<polygon points="'+' '.join(f'{a},{b}' for a,b in tri)+f'" fill="{color}"/>')

def badge(x,y,n):
    r=23;d.ellipse((x-r,y-r,x+r,y+r),fill=ORANGE)
    svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{ORANGE}"/>')
    text(x,y-17,str(n),27,'#FFFFFF','bold','center')

def block(x,y,w,h,title,sub,nums=()):
    rect(x,y,w,h,'#F1E7DC',None,15)
    text(x+w/2,y+25,title,40,INK,'bold','center')
    text(x+w/2,y+83,sub,25,MUTED,align='center')
    for i,n in enumerate(nums):badge(x+28+i*58,y,n)

text(64,38,'Coding',151,ORANGE,'bold')
text(72,222,'A responsive digital companion — from sensing to behavior',33,MUTED)
text(3536,237,'MYPET / DEMO ARCHITECTURE',24,MUTED,align='right')

diagram_start=len(svg)
# Left: a compact six-stage architecture, with one clearly separated feedback loop.
rect(64,325,1420,1750,'#FFFEFC')
text(104,363,'CORE CALL FLOW',28,INK,'bold')
text(104,409,'Live input',25,MUTED)
for x,title,sub,n in [(104,'Sensors','Touch + distance',1),(548,'Voice','PCM audio → ASR',2),(992,'Camera','Head + hand',3)]:
    rect(x,467,388,142,'#F1E7DC',None,12)
    badge(x+24,467,n)
    text(x+194,495,title,37,INK,'bold','center')
    text(x+194,552,sub,25,MUTED,align='center')
for cx in (298,742,1186):path([(cx,609),(cx,652),(742,652)])
path([(742,652),(742,705)],arrow=True)
block(224,705,1036,140,'Python gateway','Sensor fusion · local rules · optional cloud reasoning',(4,))
path([(742,845),(742,930)],arrow=True)
text(742,867,'facts + action candidates',25,MUTED,align='center')
block(224,930,1036,152,'Unity decision','Input validation · local fallback · priority arbitration',(5,6))
path([(742,1082),(742,1180)],arrow=True)
block(224,1180,1036,152,'Behavior + state','Action sequences · daily rhythm · personality · emotion',(7,))
path([(742,1332),(742,1430)],arrow=True)
block(224,1430,1036,152,'Motion + attention','Animation blending · navigation · head and body tracking',(8,))
path([(224,1006),(156,1006),(156,1506),(224,1506)],color='#AAA49B',width=3,arrow=True)
text(82,1345,'Local',23,MUTED)
text(82,1378,'gaze',23,MUTED)
path([(742,1582),(742,1680)],arrow=True)
block(224,1680,1036,140,'Projection output','Animator + camera · black background · safe frame')
path([(1260,1256),(1398,1256),(1398,775),(1260,775)],color=ORANGE,dashed=True,arrow=True)
badge(1398,1015,9)
text(104,1892,'Continuous gaze stays local.',32,INK,'bold')
paragraph(104,1945,'State returns to the gateway every 0.5 s. Cloud responses remain subject to local validation and priority rules.',1220,28,MUTED,39)

diagram_end=len(svg)
# Right: nine real source excerpts, matching the numbered callouts.
startx, gap, cardw=1590,44,620
for idx,(spec,shot) in enumerate(zip(specs,shots),1):
    row,col=divmod(idx-1,3);x=startx+col*(cardw+gap);y=325+row*590
    sh=Image.open(shot).resize((cardw,337),Image.Resampling.LANCZOS);im.paste(sh,(x,y))
    data=base64.b64encode(shot.read_bytes()).decode()
    svg.append(f'<image x="{x}" y="{y}" width="{cardw}" height="337" xlink:href="data:image/png;base64,{data}"/>')
    text(x,y+365,f'{idx:02d}  {spec[0]}',31,INK,'bold')
    used=paragraph(x,y+418,spec[4],cardw,27,MUTED,37)
    assert used<=148,(idx,'caption too long',used)

text(72,2178,'Solid arrows: input / execution     Dashed arrow: runtime feedback',25,MUTED)
text(3536,2178,'SOURCE EXCERPTS / CURRENT DEMO / 27 NOV 2026',23,MUTED,align='right')
svg.append('</svg>')
(OUT/'MyPet_Coding_Board.svg').write_text('\n'.join(svg),encoding='utf-8')
im.save(OUT/'MyPet_Coding_Board.png',dpi=(300,300))
im.crop((64,325,1484,2075)).save(OUT/'MyPet_Core_Framework.png',dpi=(300,300))
(OUT/'MyPet_Core_Framework.svg').write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1420" height="1750" viewBox="64 325 1420 1750">'+
    '\n'.join(svg[diagram_start:diagram_end])+'</svg>',encoding='utf-8')
im.resize((1607,1000),Image.Resampling.LANCZOS).save(OUT/'MyPet_Coding_Board_preview.png')
(OUT/'source-excerpts.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'README.txt').write_text('MyPet Coding Board\n\nPNG: 3600 x 2240, 300 dpi.\nSVG: editable diagram, titles and captions; embedded source-code images.\ncode-01.png to code-09.png: original source excerpts, with filenames and line numbers.\nsource-excerpts.json: file paths, exact excerpts and SHA-256 source hashes.\n\nThe board is an abstraction of the current source, not a hardware validation report.\nCode images preserve the original source; only common leading indentation is removed.\n',encoding='utf-8')
print(OUT/'MyPet_Coding_Board.png')
