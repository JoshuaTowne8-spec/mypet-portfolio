# Vibe Coding 实施路线

> 归档说明：这是进阶方案的实施路线。当前 Demo 请以 [简化 Vibe Coding 路线](VIBE_CODING_ROADMAP.md) 为准。

## 使用方式

每次只让代码智能体完成一个里程碑。每个里程碑必须经过运行、检查和提交，再继续下一步。不要在首个提示中同时生成 Web、AI、Unity 和硬件代码。

## Milestone 0：项目骨架

### 目标

建立轻量 monorepo、FastAPI 健康检查、SQLite、本地数据目录和 Next.js 首页。

### 给代码智能体的任务

```text
阅读 README.md 和 docs/ADVANCED_TECHNICAL_BLUEPRINT.md。建立 pnpm monorepo：
apps/web 使用 Next.js + TypeScript；services/api 使用 FastAPI；
services/analysis 放置本地媒体和视觉分析；services/cloud-adapters 放置
Qwen3-VL、3D 生成和复杂对话适配器。使用 SQLite data/app.db 和本地
data 目录，不引入 Docker、Redis、Celery、PostgreSQL 或 MinIO。
加入 .env.example、健康检查、格式化和启动说明。
先不要实现 AI、Unity 或登录。完成后实际启动服务并验证健康检查。
```

### 验收

- Web 可访问；
- `/health` 返回成功；
- API 可读写 SQLite 和 data 目录；
- Windows 下一条命令可分别启动 Web 和 API。

## Milestone 1：宠物档案和上传

### 目标

完成宠物 CRUD、分块本地上传、媒体列表和后台任务状态。

### 任务

```text
实现 Pet、MediaAsset、AnalysisJob 数据模型和 Alembic 迁移。
实现创建宠物、分块上传到 data/uploads、上传完成原子重命名、媒体列表和
任务状态 API。使用 FastAPI BackgroundTasks 或可测试的单进程任务队列。
Web 完成创建宠物、批量拖拽上传和任务进度页面。
为大文件上传失败和重复回调实现明确错误处理。
```

### 验收

- 可创建一只宠物；
- 可上传 MP4/JPG/WAV；
- 页面显示处理状态；
- 重复完成回调不会重复创建任务。

## Milestone 2：媒体预处理

### 目标

建立适合本机配置的串行媒体处理管线。

### 任务

```text
在 services/analysis 中实现 ffprobe 元数据读取、PySceneDetect 镜头切分、
视频代理文件、音轨 WAV、每秒预览帧和缩略图。产物写入 data/processed，
状态与错误写入 AnalysisJob。加入可重试、幂等和磁盘空间检查。
用一段短视频完成端到端验证。
```

### 验收

- 任务可重试；
- 产物路径可追踪；
- 页面能播放代理视频和查看关键帧。

## Milestone 3：呼名和指令识别

### 目标

先跑通最容易验证的互动分析。

### 任务

```text
实现 TranscriptionProvider 接口和 FunASR 本地实现，使用 paraformer-zh、
fsmn-vad、ct-punc，支持名字、昵称和指令热词。
根据宠物名字、昵称和主人配置的指令匹配带时间戳的触发点。
为每个触发点创建前 2 秒、后 6 秒候选片段和 InteractionObservation。
实现审核页，允许接受、编辑或拒绝结果。
```

### 验收

- 能在示例视频中找到呼名；
- 点击候选可播放正确时间段；
- 只有确认结果进入正式档案。

## Milestone 4：宠物回应候选

### 目标

对触发后的短片输出有限动作枚举。

### 任务

```text
实现 VisionProvider、PoseProvider、SegmentationProvider 接口。先用 OpenCV
和轻量宠物检测生成运动特征；只对候选短片串行运行 DeepLabCut，分辨率
512p/720p、batch size 1。CLAP 只处理候选短音频。然后向 Qwen3-VL-Flash
发送 4 至 8 张关键帧、ASR 和本地特征，不上传完整视频。输出严格 JSON
Schema，只能选择 behavior-catalog 中的动作枚举。
计算各动作相对触发点的 latency_ms。审核页展示动作时间线、置信度
和来源。保存主人修正数据。每个 GPU 任务结束后卸载模型并释放 CUDA 缓存。
```

### 验收

- 无效动作会被 schema 拒绝；
- 可以修正动作和延迟；
- 同一任务重跑不会覆盖人工确认结果。

## Milestone 5：靠近候选

### 目标

对第一人称素材提供保守的靠近判断。

### 任务

```text
使用宠物框面积、中心位置变化和全局光流生成 approach_candidate。
不得自动标记 owner_approach。审核 UI 必须询问主人当时是否正在靠近，
只有确认后生成正式触发。加入一段正样本和一段反例用于回归验证。
```

## Milestone 6：问卷和动作配置

### 目标

完成习惯档案和公共动作选择。

### 任务

```text
建立 JSON Schema 驱动的习惯问卷，包含睡姿、活动姿态、活跃时间、
互动习惯和排除动作。实现 MotionCatalog 与 PetMotionConfig。
Web 用临时示例 GLB 预览动作，并允许启用、禁用、速度、频率和幅度配置。
```

## Milestone 7：Agent 模拟器

### 目标

在没有 Unity 和传感器时先验证行为逻辑。

### 任务

```text
实现 PetStateMachine 和 /agent/decide。创建浏览器内的 Device Simulator，
可点击 name_call、special_command、owner_approach 和 tick_time 事件。
用示例 GLB 播放动作序列。大模型仅能选择已启用动作，所有输出经过
JSON Schema 验证。加入冷却时间，避免同一动作连续重复。
```

### 验收

- 三类触发都能得到稳定序列；
- 睡眠习惯会影响无互动状态；
- 禁用动作不会被 Agent 选择。

## Milestone 8：个体 3D 资产

### 目标

用人工辅助方式交付第一只宠物模型。

### 工作内容

- 选定标准骨架；
- Blender 调整体型；
- 制作个体贴图；
- 绑骨和蒙皮；
- 导出 GLB/FBX；
- 对公共动作做重定向；
- 替换 Device Simulator 的示例模型。

此阶段包含 DCC 人工作业，不适合仅靠代码智能体完成。让代码智能体负责资产导入验证、格式检查和运行时加载。

使用 `AvatarGenerator` 云端适配器调用 Hunyuan3D 或同类服务。每只宠物只生成少数初稿，选定 GLB 下载到 `data/avatars`，随后在本地 Blender 修模、绑骨和动作处理。本机不运行高质量 3D 生成模型。

## Milestone 9：Unity PetBox

### 目标

将浏览器模拟器的协议迁移到 Unity。

### 任务

```text
建立 Unity LTS 项目。实现 RuntimeConfigLoader、PetStateMachine、
MotionController、LookAtController、AudioController 和 WebSocket 客户端。
导入个体 FBX 和动作。先用键盘触发三类事件，再接入麦克风和摄像头。
集成 sherpa-onnx 离线关键词识别，日常回应由本地状态机完成；复杂开放式
问题通过 AgentProvider 按次调用云端语言模型，无网络时退化为预设回应。
添加纯黑渲染背景、画面水平翻转和诊断叠层开关。
```

## Milestone 10：传感器和盒子

### 目标

接入真实装置。

### 顺序

1. 普通显示器验证 Unity。
2. ToF 距离传感器检测人是否接近。
3. sherpa-onnx 通过麦克风检测宠物名字和 3 至 5 个指令。
4. 可选触摸传感器通过串口发送事件。
5. 调整透明板、亮度、反射和镜像。
6. 做四小时稳定性测试。

装置端不得运行 Qwen3-VL、SAM、DeepLabCut 或 Hunyuan3D。

## 每轮 Vibe Coding 固定提示尾句

建议在每个开发任务后附加：

```text
先阅读现有实现和技术蓝图。只完成本里程碑，不提前扩展范围。
复用现有类型和服务边界。实现完整错误状态和空状态。
运行格式化、类型检查和相关测试；启动受影响服务做一次真实验证。
最后列出修改文件、验证结果和剩余风险。
```

## 提交节奏

```text
chore: scaffold monorepo and local services
feat: add pet profiles and media upload
feat: add media preprocessing pipeline
feat: detect name calls and configured commands
feat: add interaction review workflow
feat: add habit questionnaire and motion catalog
feat: add pet state machine and device simulator
feat: integrate individualized pet avatar
feat: add Unity petbox runtime
feat: connect sensors and holographic display
```
