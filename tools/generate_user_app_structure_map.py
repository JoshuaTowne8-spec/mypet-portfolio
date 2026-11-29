from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "design"
OUT.mkdir(exist_ok=True)

W, H = 2200, 3000
BG = "#F3F8FB"
INK = "#101316"
WHITE = "#FAFCFD"
BLUE = "#A6D7E9"
MUTED = "#6E7880"
LINE = "#24292D"
LIME = "#D7FF48"

FONT_REGULAR = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"

img = Image.new("RGB", (W, H), BG)
draw = ImageDraw.Draw(img)
title_font = ImageFont.truetype(FONT_BOLD, 58)
subtitle_font = ImageFont.truetype(FONT_REGULAR, 24)
node_font = ImageFont.truetype(FONT_REGULAR, 24)
node_bold = ImageFont.truetype(FONT_BOLD, 24)
small_font = ImageFont.truetype(FONT_REGULAR, 20)

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
    f'<rect width="{W}" height="{H}" fill="{BG}"/>',
    '<style>text{font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif}</style>',
]


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg_text(x, y, label, size, fill, weight=400, anchor="middle"):
    svg.append(
        f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}" dominant-baseline="middle">{esc(label)}</text>'
    )


def node(x, y, label, kind="light", w=None, h=58):
    font = node_bold if kind in {"dark", "accent"} else node_font
    if w is None:
        bb = draw.textbbox((0, 0), label, font=font)
        w = max(140, bb[2] - bb[0] + 44)
    if kind == "dark":
        fill, fg, outline = INK, WHITE, INK
    elif kind == "accent":
        fill, fg, outline = LIME, INK, LIME
    else:
        fill, fg, outline = WHITE, INK, INK
    draw.rounded_rectangle((x + 6, y + 7, x + w + 6, y + h + 7), radius=12, fill=BLUE)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=12, fill=fill, outline=outline, width=2)
    draw.text((x + w / 2, y + h / 2), label, font=font, fill=fg, anchor="mm")
    svg.append(f'<rect x="{x+6}" y="{y+7}" width="{w}" height="{h}" rx="12" fill="{BLUE}"/>')
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{outline}" stroke-width="2"/>')
    svg_text(x + w / 2, y + h / 2, label, 24, fg, 500 if kind in {"dark", "accent"} else 400)
    return {"x": x, "y": y, "w": w, "h": h, "left": (x, y + h / 2), "right": (x + w, y + h / 2), "top": (x + w / 2, y), "bottom": (x + w / 2, y + h)}


def curve(a, b, color=LINE, width=3):
    x1, y1 = a
    x2, y2 = b
    dx = max(40, (x2 - x1) * 0.48)
    p1 = (x1 + dx, y1)
    p2 = (x2 - dx, y2)
    pts = []
    for i in range(33):
        t = i / 32
        u = 1 - t
        x = u**3*x1 + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*x2
        y = u**3*y1 + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*y2
        pts.append((x, y))
    draw.line(pts, fill=color, width=width)
    svg.append(f'<path d="M{x1},{y1} C{p1[0]},{p1[1]} {p2[0]},{p2[1]} {x2},{y2}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>')


def caption(x, y, label, anchor="la"):
    draw.text((x, y), label, font=small_font, fill=MUTED, anchor=anchor)
    svg_anchor = "start" if anchor.startswith("l") else "end" if anchor.startswith("r") else "middle"
    svg.append(f'<text x="{x}" y="{y}" fill="{MUTED}" font-size="20" text-anchor="{svg_anchor}">{esc(label)}</text>')


# Header
draw.text((W / 2, 88), "MyPet 用户端界面关系图", font=title_font, fill=INK, anchor="ma")
draw.text((W / 2, 158), "USER APP INFORMATION ARCHITECTURE", font=subtitle_font, fill=MUTED, anchor="ma")
svg_text(W / 2, 88, "MyPet 用户端界面关系图", 58, INK, 500)
svg_text(W / 2, 158, "USER APP INFORMATION ARCHITECTURE", 24, MUTED)

# Entry flow
splash = node(110, 260, "启动页", "dark", 150)
onboarding = node(110, 365, "产品介绍", "light", 150)
login = node(110, 470, "登录与隐私授权", "light", 210)
app = node(390, 470, "进入 App", "dark", 150)
curve(splash["bottom"], onboarding["top"])
curve(onboarding["bottom"], login["top"])
curve(login["right"], app["left"])

# Navigation trunk
trunk_x = 560
draw.line((trunk_x, 499, trunk_x, 2725), fill=LINE, width=3)
svg.append(f'<line x1="{trunk_x}" y1="499" x2="{trunk_x}" y2="2725" stroke="{LINE}" stroke-width="3"/>')
curve(app["right"], (trunk_x, 499))

home = node(500, 650, "首页", "dark", 150)
pet = node(500, 1030, "我的宠物", "dark", 170)
interaction = node(500, 1835, "互动", "dark", 150)
device = node(500, 2245, "设备", "dark", 150)
mine = node(500, 2670, "我的", "dark", 150)

# Home section
home_items = [
    node(790, 555, "数字宠物状态", "light", 190),
    node(790, 635, "下一步任务", "light", 160),
    node(790, 715, "设备状态", "light", 150),
    node(790, 795, "消息中心", "light", 150),
]
for n in home_items:
    curve(home["right"], n["left"])
caption(790, 525, "首页集中显示当前最重要的任务")

# My pet section — second level
pet_profile = node(790, 900, "宠物档案", "light", 160)
materials = node(790, 980, "素材中心", "light", 160)
studio = node(790, 1100, "数字宠物工作室", "accent", 230)
agent = node(790, 1460, "宠物智能体", "accent", 180)
versions = node(790, 1720, "版本与宠物设置", "light", 220)
for n in [pet_profile, materials, studio, agent, versions]:
    curve(pet["right"], n["left"])

# Studio grouped steps
studio_items = [
    node(1160, 930, "素材体检与外观档案", "light", 260),
    node(1160, 1010, "模型生成", "light", 160),
    node(1160, 1090, "自动绑骨", "light", 160),
    node(1160, 1170, "行为学习与动作匹配", "light", 260),
    node(1160, 1250, "整体预览", "light", 160),
    node(1160, 1330, "发布数字形象", "dark", 200),
]
for n in studio_items:
    curve(studio["right"], n["left"])
caption(1160, 900, "生成模型、骨架和可用动作")

# Agent grouped steps
agent_items = [
    node(1510, 1370, "智能体概览", "light", 180),
    node(1510, 1450, "主人互动", "light", 160),
    node(1510, 1530, "日常习惯", "light", 160),
    node(1510, 1610, "表现风格", "light", 160),
    node(1510, 1690, "记忆与隐私", "light", 180),
    node(1510, 1770, "测试与发布", "dark", 180),
]
for n in agent_items:
    curve(agent["right"], n["left"])
caption(1510, 1340, "设置每只宠物如何理解和回应主人")

# Interaction
interaction_items = [
    node(790, 1775, "数字宠物房间", "accent", 200),
    node(790, 1855, "互动模拟器", "light", 180),
    node(790, 1935, "自主习惯", "light", 160),
    node(790, 2015, "动作收藏", "light", 160),
    node(790, 2095, "互动记录", "light", 160),
]
for n in interaction_items:
    curve(interaction["right"], n["left"])

# Device
device_purchase = node(790, 2175, "了解与购买 PetBox", "light", 240)
device_bind = node(790, 2255, "绑定与启用", "accent", 180)
device_control = node(790, 2495, "设备控制与诊断", "light", 220)
for n in [device_purchase, device_bind, device_control]:
    curve(device["right"], n["left"])

purchase_items = [
    node(1160, 2125, "商品详情", "light", 150),
    node(1160, 2205, "订单与物流", "light", 170),
]
for n in purchase_items:
    curve(device_purchase["right"], n["left"])

bind_items = [
    node(1160, 2285, "扫码绑定", "light", 150),
    node(1160, 2365, "网络配置", "light", 150),
    node(1160, 2445, "同步数字宠物", "dark", 190),
]
for n in bind_items:
    curve(device_bind["right"], n["left"])

# Mine
mine_items = [
    node(790, 2590, "账号与家庭成员", "light", 220),
    node(790, 2670, "订单与物流", "light", 170),
    node(790, 2750, "客服与售后", "light", 170),
    node(790, 2830, "通知与隐私", "light", 170),
]
for n in mine_items:
    curve(mine["right"], n["left"])

# Core relationship strip
caption(1340, 2700, "核心使用链路")
flow_nodes = [
    node(1280, 2740, "上传素材", "light", 150),
    node(1495, 2740, "生成形象", "light", 150),
    node(1710, 2740, "设置智能体", "light", 170),
    node(1945, 2740, "同步 PetBox", "dark", 180),
]
for a, b in zip(flow_nodes, flow_nodes[1:]):
    curve(a["right"], b["left"])

# Footer legend
draw.text((110, 2940), "主导航", font=small_font, fill=WHITE, anchor="lm")
draw.rounded_rectangle((80, 2910, 190, 2966), radius=10, fill=INK)
draw.text((135, 2938), "主导航", font=small_font, fill=WHITE, anchor="mm")
draw.rounded_rectangle((250, 2910, 370, 2966), radius=10, fill=LIME)
draw.text((310, 2938), "核心模块", font=small_font, fill=INK, anchor="mm")
draw.rounded_rectangle((430, 2910, 550, 2966), radius=10, fill=WHITE, outline=INK, width=2)
draw.text((490, 2938), "普通页面", font=small_font, fill=INK, anchor="mm")
svg.append(f'<rect x="80" y="2910" width="110" height="56" rx="10" fill="{INK}"/>')
svg_text(135, 2938, "主导航", 20, WHITE, 400)
svg.append(f'<rect x="250" y="2910" width="120" height="56" rx="10" fill="{LIME}"/>')
svg_text(310, 2938, "核心模块", 20, INK, 400)
svg.append(f'<rect x="430" y="2910" width="120" height="56" rx="10" fill="{WHITE}" stroke="{INK}" stroke-width="2"/>')
svg_text(490, 2938, "普通页面", 20, INK, 400)
caption(2090, 2942, "MyPet / USER APP", "ra")

svg.append("</svg>")

png_path = OUT / "mypet-user-app-structure-map.png"
svg_path = OUT / "mypet-user-app-structure-map.svg"
img.save(png_path, quality=96)
svg_path.write_text("\n".join(svg), encoding="utf-8")
print(png_path)
print(svg_path)
