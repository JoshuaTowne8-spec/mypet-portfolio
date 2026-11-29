# MyPet Demo 完整技术蓝图

> 归档说明：这是自动检索长视频、姿态分析和自动 3D 生成方向的进阶方案。当前 Demo 请以 [简化技术蓝图](TECHNICAL_BLUEPRINT.md) 为准。

## 1. 产品目标

平台从主人上传的宠物照片、视频和录音中识别个体外观与互动反应，通过问卷采集宠物习惯，生成已经绑骨的 3D 模型和动作库，最后由宠物智能体驱动模型，在透明反射盒中提供陪伴体验。

首版只覆盖两类行为数据：

1. **互动反馈**：呼名、特殊指令、主人靠近时的反应。
2. **习惯行为**：睡眠姿态、活动姿态、作息、常见动作和动作频率。

### 当前开发机基线

- Intel Core i9-13900H，20 个逻辑处理器；
- 约 16 GB 内存；
- NVIDIA RTX 4060 Laptop，8 GB 显存；
- 系统盘剩余约 126 GB。

本项目默认采用混合部署：FFmpeg、FunASR、OpenCV、候选短片姿态分析、Blender 和 Unity 在本地运行；Qwen3-VL、Hunyuan3D 或同类重模型通过云端按次调用。同一时间只保留一个 GPU 模型，任务完成后卸载模型并释放 CUDA 缓存。完整策略见 [进阶混合部署基线](ADVANCED_HARDWARE_DEPLOYMENT_PROFILE.md)。

## 2. 首版边界

### 必须完成

- 单用户、单宠物。
- 支持猫或狗中的一种作为首个标准骨架。
- 批量上传普通相册照片、视频和录音，无需预先分类。
- 识别呼名、3 至 5 个特殊指令、靠近三种触发。
- 主人审核、修正和确认 AI 结果。
- 习惯行为问卷。
- 一个可实时渲染的个体化绑骨模型。
- 15 个左右公共动作和 3 至 5 个个体动作。
- Unity 状态机、实时呼名、靠近检测和动作播放。
- 无人互动时按问卷习惯睡觉、观察、舔爪和调整姿势。
- 透明反射盒演示。

### 延后

- 多宠物同时识别。
- 完全自动的高质量 3D 重建和绑骨。
- 对宠物心理状态作确定性解释。
- 开放式生成任意动作。
- 医疗判断、健康诊断和叫声翻译。
- 完整社交、多家庭成员权限和商业支付。

## 3. 总体架构

```mermaid
flowchart LR
    U[Web 管理端] --> API[FastAPI]
    API --> DB[(SQLite)]
    API --> FILES[(本地 data 目录)]
    API --> JOBS[BackgroundTasks/单进程任务队列]
    JOBS --> LOCAL[FFmpeg/FunASR/OpenCV]
    LOCAL --> CANDIDATES[候选互动片段]
    CANDIDATES --> POSE[DeepLabCut/CLAP 按需串行]
    CANDIDATES --> CLOUD[Qwen3-VL 云端适配器]
    CLOUD --> API
    POSE --> API
    U --> REVIEW[主人审核与问卷]
    REVIEW --> API
    AVATAR[云端图生 3D] --> BLENDER[Blender 本地修模绑骨]
    BLENDER --> FILES
    DEVICE[Unity PetBox] <-->|WebSocket| API
    DEVICE --> SENSOR[sherpa-onnx/ToF/触摸]
    DEVICE --> DISPLAY[透明反射盒]
```

系统分为四个运行域：

- **Web 平台**：上传、问卷、审核、模型和动作配置。
- **离线 AI 管线**：本地转码、FunASR、轻量候选筛选、短片姿态和云端视觉复核。
- **数字资产管线**：建模、贴图、绑骨、动作重定向和导出。
- **装置运行时**：传感器、状态机、智能体、Unity 渲染和音频。

## 4. 技术选型

| 层 | 技术 | 原因 |
|---|---|---|
| Web | Next.js、TypeScript、Tailwind | 适合上传、表单、审核时间线和 3D 预览 |
| 3D Web 预览 | React Three Fiber / Three.js | 直接预览 GLB 和动作 |
| API | FastAPI、Pydantic、SQLAlchemy | Python 可直接连接 CV 和音频工具 |
| 后台任务 | FastAPI BackgroundTasks 或单进程任务队列 | 减少 16 GB 内存下的常驻服务，接口可后续换 Celery |
| 数据库 | SQLite | Demo 零运维；生产再迁移 PostgreSQL/pgvector |
| 文件存储 | `data/` 本地目录 | Demo 直接存储上传、处理中间产物和模型 |
| 视频 | FFmpeg、PySceneDetect、OpenCV | 转码、镜头切分、抽帧、光流和运动特征 |
| 本地语音 | FunASR paraformer-zh、fsmn-vad、ct-punc | 中文转写、VAD、时间戳和热词匹配 |
| 实时关键词 | sherpa-onnx | 装置端离线呼名和指令识别 |
| 宠物分割 | `SegmentationProvider`；本地 SAM 2.1 tiny/small 或云端 | 仅对候选短片按需使用，保留 SAM 3 升级路径 |
| 宠物姿态 | DeepLabCut SuperAnimal Quadruped | 只处理 512p/720p 候选短片，batch size 1 |
| 音频事件 | CLAP | 对候选短音频按需识别叫声和环境声音 |
| 视觉语义 | 云端 Qwen3-VL-Flash | 每个候选仅发送 4 至 8 帧、ASR 和本地特征，输出严格 JSON |
| 3D 初稿 | 云端 Hunyuan3D 或同类 `AvatarGenerator` | 每只宠物少量调用，下载 GLB 后本地继续处理 |
| 资产制作 | Blender | 网格清理、UV、绑骨、蒙皮和动画 |
| 装置端 | Unity、Animation Rigging | 状态机、IK、实时渲染和硬件输入 |
| 智能体 | 本地状态机；复杂问题按次调用语言模型 | 无网时仍能执行预设回应 |
| 实时连接 | WebSocket | 设备事件和配置同步 |

## 5. Monorepo 结构

```text
mypet/
├─ apps/
│  └─ web/                    # Next.js 管理平台
├─ services/
│  ├─ api/                    # FastAPI、数据库、WebSocket
│  ├─ analysis/               # FFmpeg、FunASR、OpenCV、DLC、CLAP
│  └─ cloud-adapters/         # Qwen3-VL、3D 生成、复杂对话适配器
├─ packages/
│  ├─ contracts/              # OpenAPI 生成的 TS 客户端和 JSON Schema
│  └─ behavior-catalog/       # 触发、动作、状态和问卷定义
├─ unity-client/              # Unity 装置项目
├─ assets/
│  ├─ base-rigs/              # 标准猫/狗骨架
│  ├─ motions/                # 公共动作源文件
│  └─ demo/                   # 可公开的 Demo 素材
├─ data/
│  ├─ app.db                  # SQLite
│  ├─ uploads/
│  ├─ processed/
│  ├─ avatars/
│  └─ audio/
├─ docs/
└─ .env.example
```

数据库和本地文件仅由 FastAPI 及其后台任务访问。Web 和 Unity 都通过 API 或 WebSocket 访问。生产化时可将 SQLite、本地文件和单进程任务分别替换为 PostgreSQL、S3 和 Celery，而不改变业务接口。

### Provider 接口

```text
TranscriptionProvider  # FunASR；可切换云端转写
VisionProvider         # Qwen3-VL；可切换其他 VLM
SegmentationProvider   # SAM 2.1 tiny/small、SAM 3 或云端服务
PoseProvider           # DeepLabCut；可切换轻量姿态模型
AvatarGenerator        # Hunyuan3D 或同类图生 3D 服务
AgentProvider          # 本地规则引擎或云端语言模型
```

模型供应商实现不得直接出现在路由和业务服务中。

## 6. 核心数据模型

### Pet

```json
{
  "id": "pet_001",
  "name": "豆豆",
  "aliases": ["豆子", "小豆"],
  "species": "dog",
  "breed": "mixed",
  "life_stage": "adult",
  "avatar_status": "rigged"
}
```

### MediaAsset

```json
{
  "id": "media_001",
  "pet_id": "pet_001",
  "type": "video",
  "purpose": ["interaction", "motion", "appearance"],
  "storage_key": "pets/pet_001/original/media_001.mp4",
  "duration_ms": 18320,
  "analysis_status": "completed"
}
```

### InteractionObservation

```json
{
  "id": "obs_001",
  "pet_id": "pet_001",
  "media_id": "media_001",
  "trigger": {
    "type": "name_call",
    "value": "豆豆",
    "start_ms": 4200,
    "confidence": 0.94
  },
  "responses": [
    {"motion": "ear_turn", "latency_ms": 420, "confidence": 0.82},
    {"motion": "head_raise", "latency_ms": 780, "confidence": 0.88},
    {"motion": "approach", "latency_ms": 1650, "confidence": 0.71}
  ],
  "source": "historical_media",
  "review_status": "pending"
}
```

### HabitProfile

```json
{
  "pet_id": "pet_001",
  "sleep_poses": ["curled_left", "side_lying"],
  "activity_poses": ["sit_lean_left", "front_paws_crossed"],
  "active_periods": ["07:00-09:00", "18:00-21:00"],
  "frequent_motions": ["stretch", "follow_owner"],
  "owner_confirmed": true
}
```

### MotionAsset

```json
{
  "id": "motion_001",
  "key": "head_raise_slow",
  "origin": "pet_specific",
  "clip_url": "motions/pet_001/head_raise_slow.glb",
  "valid_states": ["sleeping", "resting"],
  "duration_ms": 1300,
  "enabled": true,
  "frequency": 0.6
}
```

### EvidenceRule

每条结论保留来源等级：

1. 多次历史素材观察。
2. 单次历史素材观察。
3. 主人问卷确认。
4. 主人选择的公共动作。
5. 系统生成补充。

UI 必须展示来源，不将生成行为包装成真实记忆。

## 7. API 边界

```text
POST   /v1/pets
GET    /v1/pets/{pet_id}
PATCH  /v1/pets/{pet_id}

POST   /v1/media/upload
POST   /v1/media/{media_id}/analyze
GET    /v1/jobs/{job_id}

GET    /v1/pets/{pet_id}/observations
PATCH  /v1/observations/{observation_id}/review

GET    /v1/questionnaires/habits
PUT    /v1/pets/{pet_id}/habit-profile

GET    /v1/motions/catalog
PUT    /v1/pets/{pet_id}/motions/{motion_id}

POST   /v1/pets/{pet_id}/agent/decide
GET    /v1/pets/{pet_id}/runtime-config
WS     /v1/devices/{device_id}/events
```

Demo 直接将分块上传写入 `data/uploads`，完成后原子重命名。生产环境通过 `StorageProvider` 切换为预签名对象存储上传。

## 8. 音视频分析管线

### 8.1 通用预处理

1. FFmpeg 转为统一 MP4/H.264 和 WAV。
2. PySceneDetect 切分镜头，检测时长、帧率、方向和旋转 metadata。
3. 每秒提取低成本预览帧。
4. 计算清晰度、亮度、宠物可见比例、光流和运动特征。
5. FunASR 本地完成 VAD、中文转写、标点、时间戳和热词匹配。
6. 生成代理视频供审核界面播放。
7. 先完成候选事件筛选，再加载 GPU 姿态或分割模型。

### 8.2 呼名识别

1. 从 `Pet.aliases` 生成关键词列表。
2. 使用 FunASR 本地转写，并通过名字和昵称热词取得时间戳。
3. 做精确匹配、同音匹配和主人确认的方言匹配。
4. 以命中点为中心截取前 2 秒、后 6 秒。
5. 对窗口内宠物执行轻量跟踪，再按需执行姿态和动作分析。
6. 生成候选 `InteractionObservation`。

### 8.3 特殊指令

1. 主人先录入指令文本、别名和示例录音。
2. 对转写结果执行短语匹配。
3. 对未精确命中的句子使用受约束的语义分类器。
4. 只允许输出主人已经配置的指令 ID。
5. 分析指令后宠物动作并交给主人审核。

### 8.4 主人靠近

第一人称视频没有完整主人画面时，只生成 `approach_candidate`：

- 宠物框面积持续增大；
- 宠物框面积和中心位置持续变化；
- 全局光流显示相机前移；
- 手进入画面；
- 宠物持续朝向相机。

UI 询问“这段视频中是你在靠近宠物吗？”。确认后才转为 `owner_approach`。第三人称视频可通过人宠检测和空间距离直接判断。

### 8.5 宠物回应

首版动作枚举：

```text
no_visible_response
ear_turn
head_turn
head_raise
stand_up
sit
lie_down
approach
move_away
tail_motion
vocalize
play_bow
```

先用轻量宠物检测、位移、光流和音频规则产生候选。出现候选后，串行加载 DeepLabCut，以 512p 或 720p、batch size 1 分析短片；CLAP 仅分析短音频。随后向云端 Qwen3-VL-Flash 发送 4 至 8 张关键帧、ASR 文本和本地运动特征，做结构化复核。不得上传整段原始视频。大模型不能输出枚举之外的正式动作，只能把额外观察写入 `notes`。

### 8.6 GPU 串行调度

```text
FFmpeg/FunASR/OpenCV 完成候选筛选
→ 卸载无关模型
→ DeepLabCut 或 SAM 按需运行
→ 保存结果并释放模型、执行 CUDA cache 清理
→ 进入下一个 GPU 任务
```

API 维护全局 GPU 任务锁。同一时间不运行 DeepLabCut、SAM、Blender GPU 渲染或其他重模型。Unity 和 Blender 调试期间暂停离线 GPU 分析。

## 9. 主人审核工作流

每个候选片段显示：

- 原视频时间段；
- 识别到的呼名或指令；
- 宠物动作时间线；
- 置信度；
- “正确”“部分正确”“错误”按钮；
- 动作和时间点编辑器；
- “当时你在做什么”补充问题。

只有 `accepted` 和 `edited` 结果进入正式档案。修正结果保留为以后训练小模型的数据。

## 10. 习惯问卷

问卷定义存放在 `packages/behavior-catalog`，由 JSON Schema 驱动，避免将题目写死在页面。

分组：

- 睡眠地点、时间和姿态；
- 醒来方式；
- 常见坐姿、趴姿和站姿；
- 行走速度、活跃时段；
- 跟随、玩耍、理毛、伸展等频率；
- 主人靠近、呼名和特殊指令的典型回应；
- 主人明确排除的动作。

每个选项可关联一个动作预览和一个可选证据视频。

## 11. 3D 资产管线

### Demo 路线

1. 从素材中筛选正面、侧面和背面清晰图像。
2. 通过 `AvatarGenerator` 调用云端 Hunyuan3D 或同类服务，生成少数 3D 初稿。
3. 选择一个 GLB 下载到 `data/avatars`，并与标准猫或狗骨架模板结合。
4. 根据照片调整体型、头部、耳朵、腿、尾巴、毛色和花纹。
5. 对缺失视角生成的几何和贴图进行主人确认。
6. Blender 中清理网格、重拓扑、UV、绑骨和蒙皮。
7. 在走、坐、趴和睡姿上做变形测试。
8. 导出 FBX 给 Unity，导出 GLB 给 Web。

### 研究增强路线

可试验 Animal Avatar、4D-Animal 等可动画化动物重建方法，结果仍进入人工修模流程。3D Gaussian Splatting 不作为首版可动画角色主体。

### 骨架约定

```text
Root
└─ Pelvis
   ├─ Spine_01 → Spine_02 → Neck → Head → Jaw
   ├─ FrontLeg_L / FrontLeg_R
   ├─ HindLeg_L / HindLeg_R
   └─ Tail_01 ... Tail_N
Head
├─ Ear_L / Ear_R
├─ Eye_L / Eye_R
└─ Eyelid controls
```

所有公共动作必须绑定到同一标准骨架版本。

## 12. 动作库

### 公共动作 P0

```text
idle_breathe, blink, ear_turn, head_turn, head_tilt,
stand, sit, lie_down, curl_sleep, wake_up,
walk, trot, approach, stretch, groom, lick_paw,
shift_sleep_pose, observe, tail_motion
```

### 个体动作

从真实视频提取 3 至 5 个最有辨识度的动作。流程为关键点提取、3D 姿态估计、骨架映射、平滑、重定向和动画师清理。

### 动作配置

主人可设置：

- `enabled`；
- `frequency`；
- `speed_multiplier`；
- `amplitude`；
- 可用状态；
- 冷却时间；
- 是否属于真实记录。

## 13. 宠物智能体

### 分层决策

1. **反射层**：本地执行转耳、转头、注视，目标 100 至 300 毫秒内出现视觉反馈。
2. **行为层**：有限状态机处理休息、注意、迎接、互动、睡眠。
3. **语义层**：大模型理解自然语言、检索记忆，从允许的动作中选择序列。

### 状态机

```mermaid
stateDiagram-v2
    [*] --> Resting
    Resting --> Noticing: 呼名/靠近/指令
    Noticing --> Greeting: 熟悉触发
    Noticing --> Observing: 低置信度触发
    Greeting --> Interacting: 指令或持续互动
    Interacting --> CoolingDown: 互动结束
    CoolingDown --> Resting
    Resting --> Sleeping: 时间和习惯条件满足
    Sleeping --> Noticing: 呼名或靠近
```

### Agent 输出协议

```json
{
  "state": "greeting",
  "attention_target": "owner",
  "motions": [
    {"key": "ear_turn", "delay_ms": 0},
    {"key": "head_raise", "delay_ms": 350},
    {"key": "approach", "delay_ms": 900}
  ],
  "sound_key": "greeting_bark_01",
  "evidence_source": "historical_observation",
  "memory_id": null
}
```

服务端必须使用 JSON Schema 验证输出，并拒绝不存在或未启用的动作。

## 14. Unity 装置运行时

### Unity 模块

```text
RuntimeConfigLoader
SensorManager
VoiceTriggerDetector
PresenceDetector
PetStateMachine
AgentClient
MotionController
LookAtController
AudioController
DeviceWebSocketClient
DiagnosticsOverlay
```

### 实时事件

```json
{
  "type": "trigger.detected",
  "device_id": "box_001",
  "pet_id": "pet_001",
  "trigger": "name_call",
  "value": "豆豆",
  "confidence": 0.96,
  "timestamp": "2026-10-04T12:00:00Z"
}
```

### 离线能力

设备缓存最近一次 `runtime-config`，断网时仍支持待机、睡眠、呼名、靠近和基础动作。复杂语义请求在联网后启用。

## 15. 全息盒子

首版使用单面 Pepper's Ghost 结构：

- 屏幕水平或上置；
- 透明板约 45 度；
- 内部消光黑；
- Unity 输出纯黑背景；
- 根据反射方向水平翻转画面；
- 摄像头放置在观看方向附近；
- 麦克风与扬声器避免直接声学回授。

先在普通显示器验证 Unity 运行时，再接入透明反射盒。首版固定单一最佳观看方向。

## 16. 本地开发环境

```text
Node.js 22+
pnpm
Python 3.11
FFmpeg
FunASR
sherpa-onnx
Blender
Unity LTS
```

环境变量：

```text
DATABASE_URL=sqlite:///./data/app.db
DATA_ROOT=./data
TRANSCRIPTION_PROVIDER=funasr
VISION_PROVIDER=qwen3_vl
SEGMENTATION_PROVIDER=sam2_local
POSE_PROVIDER=deeplabcut
AVATAR_PROVIDER=hunyuan3d
AGENT_PROVIDER=local_rules
QWEN_API_KEY=
AVATAR_API_KEY=
```

密钥仅保存在 API 或 Worker 服务端，不进入 Next.js 浏览器包和 Unity 客户端。

### 当前电脑运行约束

- 默认只启动 Web、FastAPI 和当前需要的分析进程。
- Unity、Blender 和 GPU 分析模型避免同时运行。
- 模型、上传视频和缓存优先放到新增 SSD；当前系统盘保留空间报警阈值。
- 内存升级到 32 GB 是优先级最高的硬件升级；GPU 暂不更换。
- 高质量 3D 初稿按次调用云端服务，不购买长期 GPU 服务器。

## 17. 验收指标

### 数据平台

- 可上传至少 1 GB 视频并查看异步进度。
- 分析失败可重试且不会重复创建正式观察记录。
- 所有正式行为均有证据或主人确认来源。

### 互动分析

- Demo 数据中呼名时间点命中率达到可展示水平。
- 主人可以在一分钟内审核一个候选片段。
- 靠近候选未经确认不会进入个体回应档案。

### 3D 和动作

- 模型可在 Web 和 Unity 中加载。
- 走、坐、趴、睡时没有明显穿模和关节塌陷。
- 15 个公共动作、3 个个体动作可切换和混合。

### 装置

- 呼名或靠近后 300 毫秒内开始本地视觉反馈。
- 稳定 30 FPS 以上。
- 断网可执行基础状态机。
- 连续运行 4 小时无明显内存增长或崩溃。
- 装置端不加载 Qwen3-VL、SAM、DeepLabCut 或 3D 生成模型。
- sherpa-onnx 可离线识别宠物名字和 3 至 5 个特殊指令。

## 18. 风险和降级方案

| 风险 | 降级方案 |
|---|---|
| 历史视频看不到主人 | 输出互动线索候选并询问主人 |
| 视频太少或视角不足 | 使用标准模型和人工外观调整 |
| 自动动作提取抖动 | 关键姿势加手工动画，不展示原始结果 |
| 大模型误判 | 结构化枚举、置信度和主人审核 |
| 云端延迟 | 本地反射层先响应，语义层随后补充 |
| 全息盒亮度不足 | 缩小画面、提高对比、优化内部消光 |

## 19. 推荐 Demo 剧本

1. 主人在 Web 中打开宠物档案。
2. 展示系统找到的一段“呼名后抬头靠近”的历史视频。
3. 展示主人确认的睡姿和习惯。
4. 展示个体化 3D 模型和动作选择。
5. 主人走近盒子，宠物先抬头注视。
6. 主人呼叫名字，宠物按历史节奏转耳、抬头和接近。
7. 一段无互动时间后，宠物进入主人选择的睡姿。

这条剧本覆盖数据采集、AI 分析、主人审核、个体模型、动作库、智能体和装置呈现。
