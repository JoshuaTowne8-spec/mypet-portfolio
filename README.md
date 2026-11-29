# MyPet · Digital Companion

将宠物的个体特征转化为可互动数字分身的设计与工程原型。项目连接移动端制作流程、Unity 猫咪行为系统和 PetBox 透明反射展示装置。

A design and engineering prototype connecting a pet creation journey, an interactive Unity companion, and a physical PetBox display.

**[在线体验网页原型 / Live prototype](https://JoshuaTowne8-spec.github.io/mypet-portfolio/)** · **[下载全部 Windows Demo / Download demos](https://github.com/JoshuaTowne8-spec/mypet-portfolio/releases/latest)** · [网页交互原型源码](prototype/) · [Unity 核心代码](My%20project/Assets/MyPetDemo/) · [硬件固件](hardware/)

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
