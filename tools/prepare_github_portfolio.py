"""Prepare a clean public source tree and complete Windows demo archives."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "github-publication"
SOURCE = OUT / "source"
RELEASE = OUT / "releases"
REPO = "https://github.com/JoshuaTowne8-spec/mypet-portfolio"

def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)

def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def main():
    SOURCE.mkdir(parents=True, exist_ok=True)
    RELEASE.mkdir(parents=True, exist_ok=True)
    for folder in ("prototype", "tools", "scripts", "config", "hardware"):
        for f in (ROOT / folder).rglob("*"):
            if f.is_file() and not set(f.parts) & {"__pycache__", "node_modules"} and f.suffix not in {".pyc", ".bak"}:
                dest = SOURCE / f.relative_to(ROOT)
                copy(f, dest)
                if f.suffix == ".ino":
                    text = dest.read_text(encoding="utf-8")
                    text = re.sub(r'(WIFI_SSID\[\]\s*=\s*)"[^"]*"', r'\1"YOUR_WIFI_SSID"', text)
                    text = re.sub(r'(WIFI_PASSWORD\[\]\s*=\s*)"[^"]*"', r'\1"YOUR_WIFI_PASSWORD"', text)
                    text = re.sub(r'(GATEWAY_IP\[\]\s*=\s*)"[^"]*"', r'\1"192.168.1.100"', text)
                    write(dest, text)
    # Keep editable project configuration and authored code, without redistributing
    # third-party animation/model source files or Unity's machine-generated cache.
    for folder in ("Assets/MyPetDemo", "Packages", "ProjectSettings"):
        for f in (ROOT / "My project" / folder).rglob("*"):
            if f.is_file() and f.suffix.lower() not in {".fbx", ".png", ".jpeg", ".jpg"} and not f.name.endswith((".fbx.meta", ".png.meta", ".jpeg.meta", ".jpg.meta")):
                copy(f, SOURCE / f.relative_to(ROOT))
    docs = ["TECHNICAL_BLUEPRINT.md", "VIBE_CODING_ROADMAP.md", "APP_PRODUCT_ARCHITECTURE.md", "AUTOMATED_CREATION_STUDIO.md", "PET_AGENT_ARCHITECTURE.md", "ADVANCED_TECHNICAL_BLUEPRINT.md", "ADVANCED_VIBE_CODING_ROADMAP.md", "DEMO_FEEDBACK_RUNTIME.md", "MyPet_传感器与大模型行为控制接入.md", "MyPet_项目代码结构索引.md"]
    for name in docs:
        copy(ROOT / "docs" / name, SOURCE / "docs" / name)
    for f in (ROOT / "artifacts/demo").glob("*.md"):
        copy(f, SOURCE / "artifacts/demo" / f.name)
    for name in ("interaction-demo-visible.png", "mypet-sensor-fsm-final.png"):
        copy(ROOT / "artifacts/demo" / name, SOURCE / "media" / name)
    write(SOURCE / ".gitignore", """__pycache__/
*.pyc
.env
.env.*
!.env.example
node_modules/
[Ll]ibrary/
[Tt]emp/
[Oo]bj/
[Ll]ogs/
[Uu]ser[Ss]ettings/
*.log
*.zip
*.exe
*.dll
""")
    write(SOURCE / "README.md", f"""# MyPet · Digital Companion

将宠物的个体特征转化为可互动数字分身的设计与工程原型。项目连接移动端制作流程、Unity 猫咪行为系统和 PetBox 透明反射展示装置。

A design and engineering prototype connecting a pet creation journey, an interactive Unity companion, and a physical PetBox display.

**[下载全部 Windows Demo / Download demos]({REPO}/releases/latest)** · [网页交互原型源码](prototype/) · [Unity 核心代码](My%20project/Assets/MyPetDemo/) · [硬件固件](hardware/)

![MyPet interactive demo](media/interaction-demo-visible.png)

## 体验方式

| Demo | 入口 | 内容 |
| --- | --- | --- |
| 用户端网页原型 | `prototype/index.html` | 42 个页面路由，素材准备、生活习惯问卷、数字宠物制作与设备绑定；使用本地模拟状态 |
| Interaction Demo（推荐） | `MyPetInteractionDemo.exe` | 键鼠互动、自动演示、情绪与微动作、真实位移与视线跟随 |
| Feedback Demo | `MyPetFeedbackDemo.exe` | 作息、性格与统一反馈机制的独立构建 |
| Sensor FSM Demo | `MyPetAlive.exe` | 传感器输入、融合置信度与状态机调试 |
| Action Demo | `MyPet14.exe` | 基础动作预览构建 |
| Projection Demo | `MyPetProjection.exe` | PetBox 反射展示输出构建 |

从 Releases 下载 `MyPet-All-Windows-Demos.zip`，**完整解压后**进入对应目录运行 EXE。每个目录都保留 Data、MonoBleedingEdge 和 UnityPlayer.dll，不能只复制 EXE。桌面程序需要 Windows 64 位；浏览器不能直接运行 EXE。不同构建代表开发阶段快照，不保证功能相同。

网页原型无需安装依赖：

```powershell
python -m http.server 4173 --directory prototype
```

打开 <http://localhost:4173/#/home>。也可直接打开 `prototype/index.html`。页面中的上传、生成、发布、支付和设备绑定属于原型演示，不执行真实服务。

## 代码导览

- `My project/Assets/MyPetDemo/`：C# 行为编排、优先级决策、传感器抽象、情绪、微动作、移动、视线、投影输出，以及 Editor 构建工具。
- `tools/mypet_llm_gateway.py`：传感器事件聚合和受动作白名单约束的决策网关。
- `tools/mypet_camera_bridge.py`：摄像头与 MediaPipe 桥接。
- `tools/mypet_audio_protocol.py`、`mypet_qwen_asr.py`：ESP32 音频协议与语音识别接入。
- `tools/blender_*.py`：动作重定向、步态修正和骨骼检查工具。部分历史工具使用本机资产路径，运行前需调整。
- `hardware/`：ESP32-S3 固件；公开副本的 Wi-Fi 配置已替换为占位符。
- `config/pet_personality.json`：示例宠物性格配置。
- [互动指南](artifacts/demo/INTERACTION_DEMO_GUIDE.md)、[硬件协议](artifacts/demo/HARDWARE_INTEGRATION.md)、[技术蓝图](docs/TECHNICAL_BLUEPRINT.md)。

## Unity 与硬件运行

Unity 版本为 **2022.3.36f1**。源码保留作者编写的脚本、场景、控制器和项目配置；第三方 Animalia 原始资源、模型/贴图与重定向 FBX 不在公开源码包中，因此源码包不是完整可直接重建的 Unity 工程。复建需要自行取得对应授权资源并恢复路径，见 [资源说明](THIRD_PARTY_NOTICES.md)。直接体验请使用 Releases 中的完整构建。

键鼠演示不要求硬件或 API 密钥。硬件和实时语音为可选接入，需要配置固件网络、摄像头依赖和服务环境变量。网关可用无 API 模式：

```powershell
python tools/mypet_llm_gateway.py --no-api
```

摄像头依赖见 `tools/requirements-mypet-live.txt`。云端语音需要自己的服务账号与环境变量；不要将密钥写入仓库。

## 验证

```powershell
node tools/test_prototype.js
python -m unittest discover -s tools -p test_mypet_live_audio.py
python -m unittest discover -s tools -p test_pet_gateway_decisions.py
python -m unittest discover -s tools -p test_mypet_camera_bridge.py
```

2026-11-29：42 个页面路由检查通过，28 项 Python 离线测试通过。测试不代表已验证真实传感器或云端服务。构建启动检查记录见 `VALIDATION.md`。

## 项目边界

当前项目是作品集原型：网页演示流程和 Unity 交互运行时分别实现。完整自动化视频动作提取、生产级数字宠物生成与实体设备交付尚未完成。猫模型存在已知网格与性能问题，详见各 Demo 说明。

源码公开用于项目展示与阅读；未另行授予开源再分发许可。第三方依赖和运行库遵循各自条款。
""")
    write(SOURCE / "THIRD_PARTY_NOTICES.md", """# 资源与复建说明

- Unity 构建包含 Unity Player / Mono 运行依赖，权利归各自权利人所有。
- 猫咪动作使用 Animalia Cat 动作库并重定向至目标模型。Animalia 原始 FBX、纹理、模型及可提取的重定向 FBX 不随公开源码再分发，需自行取得合法授权；编译 Demo 仅作为本项目交互展示。
- Unity 编辑器构建脚本期望 `Assets/MyPetDemo/MyPet_Cat_Expanded_Actions.fbx`、`Cat_BaseColor.jpeg` 与动作清单。模型与纹理有意省略；场景和材质可能显示缺失引用，恢复对应授权资源后才能重建相同视觉效果。
- Python / MediaPipe / OpenCV / websocket-client、ESP32 与传感器库的许可证由其项目分别提供。安装依赖不授予其他资产的使用权。
- 作品集包不包含浏览器资料、原始宠物媒体、Unity Library 缓存、本机密钥、云端生成任务记录与聊天交接记录。
- 所有演示均为原有构建快照；没有将后续文档描述自动等同于每个旧构建的功能。
""")
    workflow = """name: Prototype checks
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '22'
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: node tools/test_prototype.js
      - run: python -m unittest discover -s tools -p 'test_mypet_live_audio.py'
      - run: python -m unittest discover -s tools -p 'test_pet_gateway_decisions.py'
      - run: python -m unittest discover -s tools -p 'test_mypet_camera_bridge.py'
"""
    write(SOURCE / ".github/workflows/checks.yml", workflow)
    manifest = []
    archive = RELEASE / "MyPet-All-Windows-Demos.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for folder in ("demo", "projection"):
            base = ROOT / "artifacts" / folder
            for f in sorted(base.rglob("*")):
                if not f.is_file() or f.suffix in {".log", ".png", ".csv"} or "DoNotShip" in str(f):
                    continue
                relative = f.relative_to(ROOT / "artifacts").as_posix()
                z.write(f, relative)
                manifest.append({"path": relative, "bytes": f.stat().st_size, "sha256": hashlib.file_digest(f.open("rb"), "sha256").hexdigest()})
        z.writestr("START_HERE.txt", "MyPet portfolio demos - Windows 64-bit\nExtract the ENTIRE archive before running.\nRecommended: demo/MyPetInteractionDemo.exe (F1: automatic demo).\nOther snapshots: MyPet14, MyPetAlive, MyPetFeedbackDemo.\nPetBox output: projection/MyPetProjection.exe.\nKeep all *_Data directories, MonoBleedingEdge, UnityPlayer.dll together.\n")
    write(RELEASE / "runtime-manifest.json", json.dumps(manifest, indent=2))
    write(OUT / "RELEASE_NOTES.md", """# MyPet Portfolio Demo · v1.0.0

作品集展示包，包含 5 个 Windows 64 位 Unity Demo。完整解压 `MyPet-All-Windows-Demos.zip` 后，推荐运行 `demo/MyPetInteractionDemo.exe`，按 F1 开始自动演示。

- Interaction / Feedback / Sensor FSM / Action / PetBox Projection 五个构建快照。
- `MyPet-Source.zip` 包含网页原型、Unity 作者代码、Python/Blender 工具、ESP32 固件与技术文档。
- Unity 模型与第三方原始动画资源不在源码包中；完整运行无需 Unity 编辑器。
- `SHA256SUMS.txt` 用于校验下载文件；`runtime-manifest.json` 列出运行文件与校验值。
""")
    print(json.dumps({"source": str(SOURCE), "runtime_zip": str(archive), "runtime_files": len(manifest), "zip_MB": round(archive.stat().st_size/1e6, 1)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
