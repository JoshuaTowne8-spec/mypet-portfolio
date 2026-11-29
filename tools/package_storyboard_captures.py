from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/storyboard-cat'
font_path='C:/Windows/Fonts/arial.ttf'
bold_path='C:/Windows/Fonts/arialbd.ttf'
def font(size,bold=False): return ImageFont.truetype(bold_path if bold else font_path,size)
groups=[
 ('01','A Warm Welcome',[('01_welcome_walk','Walk in place')]),
 ('02','Sharing Attention',[('02a_name_look','Look toward owner'),('02b_hand_look','Shift attention')]),
 ('03','A Gentle Touch',[('03_touch_sit','Calm sitting pose')]),
 ('04','Play, Then Pause',[('04a_jump','Jump'),('04b_stop_stand','Stop / natural stand')]),
 ('05','A Sound Breaks the Quiet',[('05_sound_alert','Alert / look around')]),
 ('06','Quiet Company',[('06a_rest_awake','Rest nearby'),('06b_sleep','Settle to sleep')]),
]
sheet=Image.new('RGB',(2400,1510),'#faf5ed');d=ImageDraw.Draw(sheet)
d.text((60,30),'MyPet | Storyboard Action Captures',font=font(55,True),fill='#cc8869')
d.text((64,104),'Unity Demo assets - full-body, in-place pose frames',font=font(24),fill='#6f5b50')
for idx,(num,title,shots) in enumerate(groups):
 card=Image.new('RGB',(740,625),'#faf5ed');cd=ImageDraw.Draw(card)
 cd.text((20,16),num,font=font(48,True),fill='#ef6d31')
 cd.text((20,80),title,font=font(32,True),fill='#3d3028')
 n=len(shots);w=(700-(n-1)*16)//n
 for j,(name,label) in enumerate(shots):
  src=Image.open(OUT/f'{name}_transparent.png').convert('RGBA')
  # Fit the original capture intact; never crop the character.
  src.thumbnail((w,410),Image.Resampling.LANCZOS)
  x=20+j*(w+16); y=140
  cd.rectangle((x,y,x+w,y+410),fill='#080808')
  card.paste(src,(x+(w-src.width)//2,y+(410-src.height)//2),src)
  cd.text((x,y+430),label,font=font(21),fill='#6f5b50')
 card.save(OUT/f'scene_{num}.png')
 sheet.paste(card,(60+(idx%3)*780,185+(idx//3)*650))
sheet.save(OUT/'storyboard-preview.png')
for name in [s[0] for _,_,shots in groups for s in shots]:
 im=Image.open(OUT/f'{name}_transparent.png');b=im.getbbox()
 assert b and b[0]>5 and b[1]>5 and b[2]<im.width-5 and b[3]<im.height-5,(name,b)
print('Verified all nine alpha silhouettes stay inside the image borders.')
with zipfile.ZipFile(OUT.parent/'MyPet_storyboard_captures.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in OUT.iterdir():
  if p.name.startswith('alt_') or p.name=='check.jpg':continue
  if p.suffix in ('.png','.txt'):z.write(p,p.name)
print(OUT/'storyboard-preview.png')
