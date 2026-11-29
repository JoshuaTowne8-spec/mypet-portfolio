# MyPet 简化 Demo 技术蓝图

## 1. 简化目标

这个版本只解决一条可展示的完整链路：

```text
主人创建宠物
→ 人工分类上传短素材
→ 手动标记互动触发点
→ AI 识别宠物反应
→ 主人确认
→ 问卷补充习惯
→ 选择外部动作库动作
→ 绑定到宠物行为
→ Unity 状态机驱动
→ 透明反射盒呈现
```

首版不自动扫描相册寻找事件，不从视频提取骨骼动作，不在平台内自动生成和绑骨 3D 模型，也不在装置中运行大模型。

## 2. 用户需要分类的素材

上传页先让用户选择内容类型，再上传对应素材。

| 类型 | 用户提供 | 平台处理 |
|---|---|---|
| 外观照片 | 正面、侧面、背面、花纹特写 | 保存并用于人工制作纹理 |
| 呼名反应 | 3 至 20 秒、只包含一次呼名的视频 | 分析触发后的宠物反应 |
| 指令反应 | 一个指令对应一个短视频 | 分析宠物是否起身、靠近、坐下等 |
| 靠近反应 | 主人靠近宠物的短视频 | 分析宠物注视、迎接或远离 |
| 睡眠姿态 | 照片或短视频 | 由主人选择姿态标签 |
| 活动姿态 | 坐、趴、观察、舔爪等照片或视频 | 由主人选择习惯动作 |
| 宠物声音 | 已裁剪的叫声、呼噜声等 | 绑定到动作或状态 |

上传要求：

- 一个互动视频只包含一个主要触发；
- 用户填写宠物名字或指令文字；
- 用户在时间轴上点击“触发发生于此”；
- 视频过长时先在浏览器中设置开始和结束点；
- 平台只分析触发点之后约 6 秒。

这样历史素材不需要 ASR、全视频搜索或复杂事件发现。

## 3. 最小系统架构

```mermaid
flowchart LR
    WEB[Next.js 单体应用] --> DB[(SQLite)]
    WEB --> FILES[(data 本地文件)]
    WEB --> FFMPEG[FFmpeg 抽帧]
    FFMPEG --> VLM[云端视觉模型]
    VLM --> REVIEW[主人确认]
    REVIEW --> PROFILE[宠物行为档案]
    MOTIONS[外部动作资产] --> RETARGET[Blender/Unity 重定向]
    RETARGET --> CATALOG[本地动作目录]
    PROFILE --> CONFIG[运行配置 JSON]
    CATALOG --> CONFIG
    CONFIG --> UNITY[Unity PetBox]
    UNITY --> BOX[透明反射盒]
```

仅保留两个可执行应用：

1. **Next.js 单体应用**：页面、API、SQLite、文件上传和 FFmpeg 调用。
2. **Unity 客户端**：模型、动作、状态机、实时关键词和投影渲染。

## 4. 技术选型

| 模块 | 技术 |
|---|---|
| Web、API | Next.js、TypeScript、Route Handlers |
| UI | Tailwind CSS、基础无障碍组件 |
| 数据库 | SQLite、Prisma |
| 文件 | `data/uploads`、`data/processed`、`data/exports` |
| 视频处理 | FFmpeg 命令行 |
| 反应识别 | 一个支持图像输入和 JSON 输出的云端视觉模型 |
| 3D 预览 | React Three Fiber 或 Three.js |
| 模型和动作处理 | Blender、Unity Humanoid 之外的自定义四足骨架 |
| 实时呼名和指令 | sherpa-onnx；早期可用键盘按钮模拟 |
| 主人靠近 | ToF 距离传感器；早期可用按钮模拟 |
| 装置渲染 | Unity LTS |

Demo 不需要 Python、FastAPI、Redis、Celery、PostgreSQL、MinIO、SAM、DeepLabCut、CLAP 或本地大模型。

## 5. 项目目录

```text
mypet/
├─ apps/
│  └─ web/                       # Next.js 单体应用
├─ unity-client/                 # Unity 项目
├─ assets/
│  ├─ base-models/               # 已绑骨猫/狗基础模型
│  ├─ source-motions/            # 合法下载的原始动作
│  ├─ retargeted-motions/        # 重定向后的统一动作
│  └─ licenses/                  # 动作和模型的授权文件
├─ data/
│  ├─ app.db
│  ├─ uploads/
│  ├─ processed/
│  └─ exports/
├─ docs/
└─ .env.example
```

## 6. 数据模型

### Pet

```json
{
  "id": "pet_001",
  "name": "豆豆",
  "aliases": ["豆子"],
  "species": "dog",
  "avatarKey": "dog_doudou_v1"
}
```

### ClassifiedUpload

```json
{
  "id": "upload_001",
  "petId": "pet_001",
  "category": "name_call_response",
  "label": "豆豆",
  "triggerMs": 2200,
  "clipStartMs": 0,
  "clipEndMs": 8200,
  "filePath": "data/uploads/upload_001.mp4"
}
```

`category` 只允许：

```text
appearance
name_call_response
command_response
owner_approach_response
sleep_pose
activity_pose
pet_sound
```

### ReactionObservation

```json
{
  "id": "reaction_001",
  "uploadId": "upload_001",
  "triggerType": "name_call",
  "triggerValue": "豆豆",
  "reaction": "head_raise_and_approach",
  "confidence": 0.86,
  "reviewStatus": "accepted"
}
```

### MotionAsset

```json
{
  "id": "motion_001",
  "key": "head_raise_slow",
  "displayName": "缓慢抬头",
  "filePath": "assets/retargeted-motions/head_raise_slow.fbx",
  "sourceUrl": "https://source.example/motion/123",
  "license": "commercial-use-allowed",
  "skeletonProfile": "mypet_quadruped_v1"
}
```

### BehaviorMotionMapping

```json
{
  "petId": "pet_001",
  "trigger": "name_call",
  "reaction": "head_raise_and_approach",
  "motionSequence": [
    "ear_turn",
    "head_raise_slow",
    "walk_forward_short"
  ],
  "soundKey": "doudou_bark_01"
}
```

## 7. 视频反应识别

### 用户操作

1. 选择“呼名反应”“指令反应”或“靠近反应”。
2. 上传一个短视频。
3. 输入名字或指令；靠近反应无需输入文字。
4. 在时间轴上标记触发发生的时刻。
5. 点击“分析宠物反应”。

### 系统处理

1. FFmpeg 从触发后 0、0.5、1、2、3、4、5、6 秒抽取最多 8 帧。
2. 将关键帧、触发类别和有限动作枚举发送给视觉模型。
3. 模型只能返回指定 JSON Schema。
4. 页面显示结论和关键帧。
5. 主人接受、修改或拒绝。

允许的反应枚举：

```text
no_visible_response
look_at_owner
ear_turn
head_turn
head_raise
stand_up
approach_owner
move_away
sit
lie_down
tail_motion
vocalize
excited_body_motion
```

建议模型输出：

```json
{
  "primaryReaction": "head_raise",
  "secondaryReactions": ["look_at_owner", "approach_owner"],
  "firstVisibleReactionMs": 700,
  "confidence": 0.86,
  "evidenceFrameIndexes": [1, 2, 3]
}
```

正式档案只使用主人确认后的数据。

## 8. 习惯问卷

问卷直接生成习惯配置，不运行行为识别模型。

收集：

- 常见睡姿；
- 喜欢的睡眠地点；
- 活跃时间段；
- 常见坐姿和趴姿；
- 是否经常观察主人、舔爪、理毛、伸懒腰；
- 每种动作的大致频率；
- 明确不会做的动作；
- 对呼名、指令和靠近的典型反应。

每个选项可以附一张照片或一个短视频作为参考。

## 9. 外部动作库方案

平台不从用户视频生成骨骼动画。动作从已有网页资源获取，再统一处理。

### 导入条件

- 下载来源允许当前演示和未来计划中的使用方式；
- 保存来源 URL、作者、授权类型和授权文件；
- 格式优先 FBX、GLB 或 BVH；
- 动作必须能够重定向到 `mypet_quadruped_v1` 骨架；
- 禁止把无再分发授权的原始动作直接打包到公开仓库。

### 一次性资产处理

```text
下载动作
→ 检查授权
→ Blender 导入
→ 映射源骨骼到标准四足骨骼
→ 修正脚掌、尾巴和根位移
→ 导出 FBX
→ Unity 检查循环和混合
→ 登记到 MotionAsset
```

### 公共动作 P0

```text
idle_breathe
blink
ear_turn
head_turn
head_tilt
stand
sit
lie_down
sleep_curled
wake_up
walk
approach
stretch
groom
lick_paw
observe
tail_motion
```

主人只需在网页中选择动作，并设置启用、频率、速度和适用场景。

## 10. 宠物模型方案

首版准备两种入口：

1. 选择一个已经绑骨的基础猫或狗模型，人工调整颜色、花纹和体型。
2. 上传在平台外制作完成、符合标准骨架的 GLB/FBX。

平台只负责：

- 保存模型版本；
- Web 端 GLB 预览；
- 检查模型缩放、骨架名称和动作兼容性；
- 将模型与动作配置导出给 Unity。

自动图生 3D、自动重拓扑和自动绑骨保留为进阶功能。

## 11. 简化智能体

智能体先使用规则状态机，不调用运行时大模型。

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Notice: 呼名/指令/靠近
    Notice --> Respond: 找到行为映射
    Notice --> Observe: 没有专属映射
    Respond --> Idle: 动作结束
    Observe --> Idle: 超时
    Idle --> Sleep: 到达习惯睡眠时间
    Sleep --> Notice: 呼名/指令/靠近
```

决策顺序：

1. 查找该宠物已确认的互动反应。
2. 查找主人选择的动作映射。
3. 播放动作序列和原始宠物声音。
4. 没有映射时执行通用观察动作。
5. 无互动时按习惯问卷执行睡觉、观察、舔爪和换姿势。

## 12. Unity 和投影盒

Unity 只需要：

- 加载宠物模型和动作；
- 加载导出的运行配置 JSON；
- Animator 状态机和动作混合；
- sherpa-onnx 识别名字和 3 至 5 个指令；
- ToF 距离阈值产生 `owner_approach`；
- 播放宠物原始声音；
- 输出纯黑背景和镜像后的宠物画面。

最早期用键盘按钮模拟所有触发，状态机稳定后再接入麦克风和 ToF。

## 13. Web 页面

首版只做六个页面：

1. 宠物资料；
2. 分类上传；
3. 视频触发点标记；
4. AI 反应审核；
5. 习惯问卷；
6. 模型、动作和行为映射配置。

另加一个“装置模拟器”，用按钮触发呼名、指令、靠近和时间变化。

## 14. 验收标准

- 用户可以创建一只宠物；
- 可以分类上传照片、短视频和声音；
- 可以裁剪视频并标记触发时刻；
- AI 能从固定短片返回有限的宠物反应枚举；
- 主人可以确认和修改结果；
- 问卷能够生成睡眠和活动习惯；
- 可以登记至少 15 个外部动作及授权信息；
- 可以将互动反应映射到动作序列；
- Web 模拟器能够驱动 GLB 动作；
- Unity 能响应呼名、3 至 5 个指令和靠近；
- 无互动时能按习惯进入睡眠和自主动作；
- 能输出到透明反射盒并稳定运行 4 小时。

## 15. 后续升级点

完成 Demo 后再按需要加入：

- 自动在长视频中发现呼名和指令；
- 宠物分割和关键点姿态；
- 从个体视频提取专属动作；
- 自动 3D 重建和绑骨；
- 开放式语言互动；
- 多宠物和多家庭成员。

