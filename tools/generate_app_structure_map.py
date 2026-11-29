from pathlib import Path
from math import comb
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "design"
OUT.mkdir(exist_ok=True)

W, H = 2400, 3300
BG = "#10110F"
PAPER = "#F2EFE7"
INK = "#11120F"
WHITE = "#FCFBF7"
LIME = "#D5FF45"
BLUE = "#A9D9E7"
MUTED = "#777970"
RULE = "#262822"

FONT_REGULAR = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"

img = Image.new("RGB", (W, H), BG)
draw = ImageDraw.Draw(img)

font_title = ImageFont.truetype(FONT_BOLD, 68)
font_kicker = ImageFont.truetype(FONT_REGULAR, 32)
font_section = ImageFont.truetype(FONT_BOLD, 34)
font_label = ImageFont.truetype(FONT_REGULAR, 25)
font_label_bold = ImageFont.truetype(FONT_BOLD, 25)
font_small = ImageFont.truetype(FONT_REGULAR, 22)

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
    f'<rect width="{W}" height="{H}" fill="{BG}"/>',
    '<style>text{font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif}</style>',
]


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, value, font, fill=INK, anchor="la", svg_size=25, weight=400):
    draw.text((x, y), value, font=font, fill=fill, anchor=anchor)
    svg_anchor = {"la": "start", "ma": "middle", "ra": "end", "mm": "middle"}.get(anchor, "start")
    dominant = "middle" if anchor.endswith("m") else "auto"
    svg.append(
        f'<text x="{x}" y="{y}" fill="{fill}" font-size="{svg_size}" '
        f'font-weight="{weight}" text-anchor="{svg_anchor}" dominant-baseline="{dominant}">{esc(value)}</text>'
    )


def panel(box, radius=22):
    draw.rounded_rectangle(box, radius=radius, fill=PAPER)
    x1, y1, x2, y2 = box
    svg.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" rx="{radius}" fill="{PAPER}"/>')


def node(x, y, label, kind="light", w=None, h=54, fs=25):
    font = font_label_bold if kind in {"dark", "lime"} else font_label
    if w is None:
        bbox = draw.textbbox((0, 0), label, font=font)
        w = max(128, bbox[2] - bbox[0] + 40)
    if kind == "dark":
        fill, fg, outline, shadow = INK, WHITE, INK, BLUE
    elif kind == "lime":
        fill, fg, outline, shadow = LIME, INK, LIME, None
    else:
        fill, fg, outline, shadow = WHITE, INK, INK, BLUE
    box = (x, y, x + w, y + h)
    if shadow:
        draw.rounded_rectangle((x + 6, y + 7, x + w + 6, y + h + 7), radius=13, fill=shadow)
        svg.append(f'<rect x="{x+6}" y="{y+7}" width="{w}" height="{h}" rx="13" fill="{shadow}"/>')
    draw.rounded_rectangle(box, radius=13, fill=fill, outline=outline, width=2)
    draw.text((x + w / 2, y + h / 2), label, font=font, fill=fg, anchor="mm")
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="13" fill="{fill}" stroke="{outline}" stroke-width="2"/>')
    svg.append(
        f'<text x="{x+w/2}" y="{y+h/2}" fill="{fg}" font-size="{fs}" '
        f'font-weight="{500 if kind in {"dark", "lime"} else 400}" text-anchor="middle" dominant-baseline="middle">{esc(label)}</text>'
    )
    return {"x": x, "y": y, "w": w, "h": h, "left": (x, y + h / 2), "right": (x + w, y + h / 2), "top": (x + w / 2, y), "bottom": (x + w / 2, y + h)}


def bezier(a, b, color=RULE, width=3, bend=0.5):
    x1, y1 = a
    x2, y2 = b
    dx = (x2 - x1) * bend
    p0 = (x1, y1)
    p1 = (x1 + dx, y1)
    p2 = (x2 - dx, y2)
    p3 = (x2, y2)
    pts = []
    for i in range(31):
        t = i / 30
        u = 1 - t
        x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    draw.line(pts, fill=color, width=width)
    svg.append(
        f'<path d="M {x1} {y1} C {p1[0]} {p1[1]}, {p2[0]} {p2[1]}, {x2} {y2}" '
        f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'
    )


def section_title(n, title_value, subtitle, y):
    text(105, y, f"({n})", font_kicker, LIME, svg_size=32)
    text(250, y, title_value, font_section, INK, svg_size=34, weight=500)
    text(2300, y, subtitle, font_small, MUTED, anchor="ra", svg_size=22)


# Header
text(80, 90, "(03)", font_kicker, LIME, svg_size=32)
text(250, 72, "MyPet", font_title, WHITE, svg_size=68, weight=500)
text(250, 145, "应用界面结构关系图", font_section, WHITE, svg_size=34, weight=500)
text(2320, 118, "APP INFORMATION ARCHITECTURE / 2026", font_small, "#B8BAAF", anchor="ra", svg_size=22)

# Panel 1: system overview
panel((70, 225, 2330, 755))
section_title("01", "整体产品关系", "从素材到互动设备的完整闭环", 285)

u = node(130, 430, "宠物主人", "dark", 150)
app = node(360, 430, "用户 App", "lime", 150)
studio = node(620, 360, "数字宠物工作室", "dark", 210)
profile = node(620, 510, "宠物档案", "light", 170)
agent = node(980, 430, "每只宠物的智能体", "dark", 250)
plan = node(1350, 430, "ActionPlan", "light", 170)
box = node(1640, 430, "PetBox", "dark", 150)
owner = node(1920, 430, "现实互动", "lime", 160)
ops = node(980, 620, "商户异常与运营后台", "light", 260)

for a, b in [(u["right"], app["left"]), (app["right"], studio["left"]), (app["right"], profile["left"]),
             (studio["right"], agent["left"]), (profile["right"], agent["left"]), (agent["right"], plan["left"]),
             (plan["right"], box["left"]), (box["right"], owner["left"])]:
    bezier(a, b)
bezier(studio["bottom"], ops["top"], color=MUTED, width=2)
bezier(ops["top"], agent["bottom"], color=MUTED, width=2)

text(725, 330, "模型 · 骨架 · 动作 · 声音", font_small, MUTED, anchor="ma", svg_size=22)
text(1105, 405, "大脑", font_small, MUTED, anchor="ma", svg_size=22)
text(1715, 405, "身体与感官", font_small, MUTED, anchor="ma", svg_size=22)

# Panel 2: user app hierarchy
panel((70, 810, 2330, 2525))
section_title("02", "用户端页面关系", "底部五个主导航与核心二级流程", 870)

start = node(115, 1020, "启动", "dark", 120)
login = node(300, 1020, "登录与授权", "light", 160)
home_root = node(530, 1020, "进入 App", "dark", 140)
bezier(start["right"], login["left"])
bezier(login["right"], home_root["left"])

hub_x = 760
leaf_x = 1010
deep_x = 1415
far_x = 1830

home_h = node(hub_x, 980, "首页", "lime", 130)
pet_h = node(hub_x, 1250, "我的宠物", "lime", 150)
interact_h = node(hub_x, 1690, "互动", "lime", 130)
device_h = node(hub_x, 1990, "设备", "lime", 130)
mine_h = node(hub_x, 2360, "我的", "lime", 130)
for h in [home_h, pet_h, interact_h, device_h, mine_h]:
    bezier(home_root["right"], h["left"], width=2)

# Home leaves
home_leaves = [
    node(leaf_x, 915, "数字宠物状态", "dark", 185),
    node(leaf_x, 985, "下一步任务", "light", 160),
    node(leaf_x, 1055, "设备状态", "light", 150),
    node(leaf_x, 1125, "消息中心", "light", 150),
]
for n in home_leaves:
    bezier(home_h["right"], n["left"], width=2)

# My pet branches
pet_branches = [
    node(leaf_x, 1190, "创建宠物", "light", 150),
    node(leaf_x, 1260, "素材中心", "light", 150),
    node(leaf_x, 1330, "数字宠物工作室", "dark", 220),
    node(leaf_x, 1400, "宠物智能体", "dark", 180),
    node(leaf_x, 1470, "版本与宠物设置", "light", 210),
]
for n in pet_branches:
    bezier(pet_h["right"], n["left"], width=2)

# Studio detailed flow
studio_steps = [
    ("素材体检", 1165), ("外观档案", 1235), ("模型生成", 1305), ("自动绑骨", 1375),
    ("行为学习", 1445), ("动作匹配", 1515), ("整体预览", 1585), ("发布版本", 1655),
]
studio_nodes = []
for label, yy in studio_steps:
    n = node(deep_x, yy, label, "light", 150)
    studio_nodes.append(n)
    bezier(pet_branches[2]["right"], n["left"], width=2)

# Agent detailed flow
agent_steps = [
    ("智能体概览", 1285), ("主人互动", 1355), ("日常习惯", 1425),
    ("表现风格", 1495), ("记忆与隐私", 1565), ("测试与发布", 1635),
]
for label, yy in agent_steps:
    n = node(far_x, yy, label, "light", 170)
    bezier(pet_branches[3]["right"], n["left"], width=2)

# Interaction
interaction_leaves = [
    node(leaf_x, 1635, "数字宠物房间", "dark", 200),
    node(leaf_x, 1705, "互动模拟器", "light", 170),
    node(leaf_x, 1775, "日常习惯", "light", 150),
    node(leaf_x, 1845, "动作收藏与互动记录", "light", 240),
]
for n in interaction_leaves:
    bezier(interact_h["right"], n["left"], width=2)

# Device
device_leaves = [
    node(leaf_x, 1940, "设备商品与购买", "light", 210),
    node(leaf_x, 2010, "扫码绑定", "light", 150),
    node(leaf_x, 2080, "网络配置", "light", 150),
    node(leaf_x, 2150, "宠物同步", "dark", 150),
    node(leaf_x, 2220, "控制与诊断", "light", 170),
]
for n in device_leaves:
    bezier(device_h["right"], n["left"], width=2)

# Mine
mine_leaves = [
    node(leaf_x, 2300, "账号与家庭成员", "light", 210),
    node(leaf_x, 2370, "订单 · 物流 · 售后", "light", 220),
    node(leaf_x, 2440, "通知与隐私", "light", 170),
]
for n in mine_leaves:
    bezier(mine_h["right"], n["left"], width=2)

# Relationship cues
publish = studio_nodes[-1]
agent_publish = node(far_x, 1760, "PetAgentVersion", "dark", 210)
bezier(publish["right"], agent_publish["left"], color=MUTED, width=2)
bezier(agent_publish["left"], interaction_leaves[0]["right"], color=MUTED, width=2)
sync = device_leaves[3]
bezier(agent_publish["bottom"], sync["right"], color=MUTED, width=2)

# Panel 3: operations and device runtime
panel((70, 2580, 2330, 3235))
section_title("03", "商户后台与设备运行", "自动化异常、运营管理与 PetBox 状态", 2640)

admin = node(140, 2810, "商户后台", "dark", 160)
admin_nodes = [
    node(390, 2725, "总览与制作工单", "light", 210),
    node(390, 2795, "自动化异常队列", "lime", 210),
    node(390, 2865, "动作资产与授权", "light", 210),
    node(390, 2935, "智能体配置诊断", "light", 210),
    node(390, 3005, "设备 · 订单 · 售后", "light", 230),
]
for n in admin_nodes:
    bezier(admin["right"], n["left"], width=2)

exception_actions = [
    node(720, 2755, "重试指定阶段", "light", 180),
    node(720, 2825, "切换生成供应商", "light", 210),
    node(720, 2895, "人工修正后送审", "dark", 220),
]
for n in exception_actions:
    bezier(admin_nodes[1]["right"], n["left"], width=2)

petbox = node(1260, 2810, "PetBox Runtime", "dark", 210)
box_nodes = [
    node(1580, 2690, "未绑定 / 扫码", "light", 190),
    node(1580, 2760, "同步配置", "light", 160),
    node(1580, 2830, "待机与自主行为", "light", 210),
    node(1580, 2900, "呼名 · 指令 · 靠近", "lime", 230),
    node(1580, 2970, "离线使用最近版本", "light", 230),
    node(1580, 3040, "更新 / 故障恢复", "light", 210),
]
for n in box_nodes:
    bezier(petbox["right"], n["left"], width=2)

results = [
    node(1950, 2795, "动作与声音", "light", 170),
    node(1950, 2880, "全息投影", "dark", 160),
    node(1950, 2965, "互动记录", "light", 160),
]
for n in results:
    bezier(box_nodes[3]["right"], n["left"], width=2)

# Footer
text(85, 3270, "MYPET / PRODUCT STRUCTURE", font_small, "#A6A99F", svg_size=22)
text(2315, 3270, "用户端 · 自动化工作室 · 宠物智能体 · PetBox · 商户后台", font_small, "#A6A99F", anchor="ra", svg_size=22)

svg.append("</svg>")

png_path = OUT / "mypet-app-structure-map.png"
svg_path = OUT / "mypet-app-structure-map.svg"
img.save(png_path, quality=96)
svg_path.write_text("\n".join(svg), encoding="utf-8")
print(png_path)
print(svg_path)
