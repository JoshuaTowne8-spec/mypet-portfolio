# App 内自动化数字宠物工作室

## 1. 结论

数字宠物制作工作台可以自动化，并作为用户 App 中“我的宠物 → 数字宠物工作室”的一部分。

App 负责：

- 引导用户准备素材；
- 发起生成任务；
- 展示每个生成阶段；
- 让用户选择模型方案；
- 预览绑骨和动作；
- 修改外观与行为；
- 发布到数字宠物和 PetBox。

手机不直接运行 3D 大模型、Blender 或绑骨算法。它调用云端异步任务，接收进度、预览和结果。商户后台保留一个小型异常队列，只处理自动化失败、质量不达标或用户多次退回的任务。

## 2. App 中的位置

保留原来的底部导航：

```text
首页｜我的宠物｜互动｜设备｜我的
```

在“我的宠物”中加入一级入口“数字宠物工作室”：

```text
数字宠物工作室
├─ 01 素材体检
├─ 02 外观档案
├─ 03 生成模型
├─ 04 自动绑骨
├─ 05 学习行为
├─ 06 匹配动作
├─ 07 整体预览
└─ 08 发布版本
```

用户随时可以退出，任务在云端继续。任务完成、失败或需要选择时通过 App 通知用户。

## 3. 推荐的双路径生成方案

### 路径 A：标准骨架个性化，作为默认模式

```text
照片
→ 提取物种、品种、体型、毛色和花纹
→ 选择标准猫/狗基础模型
→ 调整体型参数和局部形状
→ 生成个性化纹理
→ 直接使用标准骨架
→ 自动套用标准动作库
```

优势：

- 生成结果稳定；
- 无需对每个宠物重新设计骨架；
- 公共动作库可以直接使用；
- 更容易保证脚掌、尾巴和耳朵动作；
- 适合小程序 Demo 和首批设备。

首版仍可以在界面中称为“生成数字宠物”，用户不需要理解底层使用了基础模型。

### 路径 B：自由模型生成和自动绑骨，作为增强模式

```text
多角度照片
→ 图生 3D
→ 网格清理与减面
→ 纹理生成
→ 四足绑骨兼容性检查
→ 自动生成骨架和权重
→ 动作重定向
→ 自动变形检查
```

优势是外形自由度更高。风险包括肢体粘连、尾巴缺失、拓扑不稳定、权重错误和动作穿模，因此必须经过自动质量门槛，并保留人工修正入口。

## 4. 当前可用技术判断

截至 2026 年 10 月：

- [Tripo API v3](https://developers.tripo3d.ai/en/docs/introduction)提供图片/多视图生成、网格处理、绑骨检查、自动绑骨和动画重定向。
- [Tripo 非人形绑骨接口](https://developers.tripo3d.ai/en/docs/animations-rig)的 `v2.5-20260210` 模型明确支持 `quadruped`，可以输出 GLB 或 FBX。这是当前最适合直接集成猫狗自动绑骨的托管接口。
- [Meshy Image-to-3D](https://docs.meshy.ai/en/api/quick-start)可以异步生成 GLB/FBX，适合作为备用 3D 生成供应商；其官方绑骨示例仍主要针对直立人形角色，不作为首选四足绑骨方案。
- [Hunyuan3D 2.1](https://github.com/tencent-hunyuan/hunyuan3d-2.1)可用于自建图生 3D 和 PBR 纹理服务，但需要额外拼接四足绑骨与动作流程。
- [UniRig](https://github.com/usagi-epta/unirig)公开了多类别骨架和蒙皮预测实现，支持动物等多类资产，推理要求至少约 8GB CUDA 显存。它适合后续降低供应商成本或建立自有绑骨服务。
- Blender Rigify 自带 Basic Quadruped、Cat、Wolf 和 Horse 等元骨架，但仍需要把元骨架对齐到模型，适合作为异常修复和标准骨架制作工具。

外部服务能力会变化，因此业务代码必须通过供应商适配层调用，不能让页面直接依赖某个供应商的任务字段。

## 5. 自动化总流程

```mermaid
flowchart TD
    APP[App 数字宠物工作室] --> API[Creation API]
    API --> ORCH[任务编排器]
    ORCH --> MEDIA[素材质量检查]
    MEDIA --> PROFILE[外观特征档案]
    PROFILE --> GEN[模型生成]
    GEN --> MESH[减面/UV/纹理/格式处理]
    MESH --> RIGCHECK[四足绑骨检查]
    RIGCHECK --> RIG[自动绑骨]
    RIG --> RETARGET[动作重定向]
    RETARGET --> QA[自动质量检查]
    QA --> PREVIEW[生成预览]
    PREVIEW --> USER[用户确认]
    QA --> EXCEPTION[异常处理队列]
    EXCEPTION --> PREVIEW
    USER --> AGENT[创建/更新宠物智能体]
    AGENT --> CONFIG[发布运行配置]
    CONFIG --> PETBOX[PetBox]
```

每一步都是独立、可重试、可恢复的任务。任务必须保存供应商任务 ID、输入版本、输出版本、费用和错误信息。

## 6. 八个 App 页面

### 01 素材体检

系统自动检查：

- 是否包含正面、左右侧面和背面；
- 宠物是否完整入镜；
- 清晰度和光照；
- 毛发是否大面积遮挡四肢；
- 照片是否属于同一只宠物；
- 视频时长、触发点和分类是否完整。

输出只使用可操作提示，例如“缺少一张左侧照片”，避免只显示笼统的低质量分数。

### 02 外观档案

视觉模型输出可编辑的结构化档案：

```json
{
  "species": "dog",
  "bodyType": "medium_slim",
  "coatLength": "short",
  "baseColor": "golden",
  "markings": ["white_chest", "dark_ear_tips"],
  "earShape": "semi_floppy",
  "tailShape": "curved_long"
}
```

用户通过图片选项修正体型、耳朵、尾巴、毛色和花纹。确认后才开始付费的 3D 生成任务。

### 03 生成模型

- 默认生成 2 至 3 个候选版本。
- 使用统一转盘预览正面、侧面和背面。
- 用户选择“最像的一版”。
- 用户可以标记脸、耳朵、身体、尾巴或花纹需要调整。
- 每次调整创建新版本，保留已选择的旧版本。

### 04 自动绑骨

页面不显示骨骼编辑器，只播放一组测试动作：

```text
站立 → 走路 → 坐下 → 趴下 → 抬头 → 转头 → 摇尾
```

用户回答“动作正常”“某个部位不自然”或“整体不自然”。部位反馈包括前腿、后腿、头、耳朵、尾巴和身体。

### 05 学习行为

系统处理已分类视频：

- 根据用户标记的触发点抽取关键帧；
- 识别触发后的宠物反应标签；
- 合并同类视频；
- 形成呼名、特殊指令和主人靠近的反应档案；
- 由用户确认。

这里识别“发生了什么动作”，不从视频直接生成新的骨骼动画。

### 06 匹配动作

系统从已经获得合法授权且已经重定向的动作库中寻找候选：

```text
宠物反应标签
→ 动作标签检索
→ 过滤物种和骨架
→ 按姿态、方向、幅度和情绪强度排序
→ 生成动作序列
→ 在当前宠物模型上预览
```

例如：

```text
历史反应：抬头 + 看向主人 + 靠近
动作序列：ear_alert → head_raise → turn_to_owner → walk_short
```

用户可以替换动作、调整速度和活跃程度，但不能下载原始动作资源。

### 07 整体预览

测试四种场景：

- 呼叫名字；
- 特殊指令；
- 主人靠近；
- 无人互动时的自主行为。

页面同时检查动作、声音、等待时间和行为频率。用户提交的修改会精确回到外观、绑骨、动作或习惯阶段。

### 08 发布版本

- 创建或更新该宠物的 `PetAgentVersion`；
- 生成 Web 预览版本；
- 生成 Unity/PetBox 运行包；
- 显示模型、动作、声音和行为配置版本；
- 支持发布到已绑定设备；
- 保留上一份可用版本，发布失败时自动回退。

## 7. 自动任务状态机

```text
DRAFT
→ VALIDATING_MEDIA
→ EXTRACTING_APPEARANCE
→ WAITING_APPEARANCE_CONFIRMATION
→ GENERATING_MODEL
→ PROCESSING_MESH
→ RIG_CHECKING
→ RIGGING
→ RETARGETING_MOTIONS
→ ANALYZING_BEHAVIOR
→ MAPPING_MOTIONS
→ AUTOMATED_QA
→ WAITING_USER_REVIEW
→ READY
→ PUBLISHED
```

任何阶段都可以进入：

```text
NEEDS_USER_INPUT
RETRY_SCHEDULED
MANUAL_REVIEW
FAILED
CANCELLED
```

App 将这些技术状态翻译成“检查素材”“生成形象”“让它动起来”“学习习惯”“等待你确认”等用户语言。

## 8. 自动质量检查

### 文件检查

- GLB/FBX 是否可以解析；
- 文件大小、面数、材质和纹理是否在设备预算内；
- UV 和纹理是否存在；
- 单位、朝向和模型中心是否正确；
- 是否存在丢失引用。

### 骨架检查

- 骨架类型为猫、狗或通用四足；
- 必要骨骼存在；
- 骨骼层级无环且命名可映射；
- 四肢、头、脊柱和尾巴关节位置合理；
- 顶点权重归一化；
- 没有大面积未绑定顶点。

### 动画检查

- 待机、走、坐、趴等基准动作能够播放；
- 关节没有明显反向弯折；
- 关键部位没有严重穿模；
- Root Motion 和 In Place 设置正确；
- 循环动作首尾连续；
- 投影视角下没有明显脚底滑动。

自动检查通过后仍要让用户观看测试动作。技术检查只能发现结构错误，不能完全判断“像不像这只宠物”。

## 9. 后台异常队列

异常队列只接收：

- 素材多次检查失败；
- 3D 服务连续失败；
- 模型缺少肢体或尾巴；
- 自动绑骨兼容性检查失败；
- 动画质量分低于阈值；
- 用户连续两次拒绝模型；
- 授权动作无法用于当前产品；
- PetBox 构建或同步失败。

后台操作员可以：

- 更换生成供应商；
- 切换到标准骨架模式；
- 上传人工修正模型；
- 修正骨架映射；
- 替换不兼容动作；
- 重新运行指定阶段；
- 将新版本送回 App 审核。

## 10. 服务架构

### Demo

```text
App/Web
→ Next.js API
→ SQLite 任务表
→ Provider Adapter
→ 云端 3D API
→ 本地/云端文件目录
→ 轮询任务状态
```

Demo 可以使用同一 Next.js 项目完成接口和任务轮询。必须为每个阶段建立假实现，先用固定 GLB 和动作验证完整界面。

### 生产版本

```text
App
→ API Gateway
→ PostgreSQL
→ 对象存储
→ 工作流/任务队列
→ 媒体分析 Worker
→ 3D Provider Adapter
→ Blender Headless Worker
→ QA Worker
→ 通知服务
→ PetBox 发布服务
```

建议接口抽象：

```ts
interface ModelGenerator {
  create(input: ModelGenerationInput): Promise<ExternalTask>;
  get(taskId: string): Promise<ModelGenerationResult>;
}

interface QuadrupedRigger {
  check(modelUrl: string): Promise<RigCompatibility>;
  rig(input: RigInput): Promise<ExternalTask>;
}

interface MotionRetargeter {
  retarget(modelUrl: string, motionId: string): Promise<ExternalTask>;
}
```

页面只读取平台自己的 `CreationRun` 状态，不读取 Tripo、Meshy 或其他供应商的原始状态。

## 11. 核心数据对象

```text
CreationRun
CreationStageRun
ProviderTask
AppearanceProfile
ModelCandidate
ModelVersion
RigVersion
QualityReport
BehaviorProfileVersion
MotionCandidate
MotionMappingVersion
PreviewBuild
RuntimeConfigVersion
ManualReviewCase
```

`CreationStageRun` 至少保存：

```text
stage
status
inputVersion
outputVersion
provider
providerTaskId
attempt
creditsConsumed
startedAt
finishedAt
errorCode
errorMessage
```

这样可以避免用户重试时重复付费，也能从中断阶段继续。

## 12. API 边界

```text
POST /pets/:petId/creation-runs
GET  /creation-runs/:runId
POST /creation-runs/:runId/appearance/confirm
POST /creation-runs/:runId/model-candidates/:id/select
POST /creation-runs/:runId/rig-feedback
POST /creation-runs/:runId/behavior/confirm
POST /creation-runs/:runId/motion-mappings/confirm
POST /creation-runs/:runId/retry
POST /creation-runs/:runId/publish
POST /webhooks/providers/:provider
```

所有创建和重试接口使用幂等键。供应商密钥只保存在服务端，不能放入小程序。

## 13. 实施路径

### P0：自动化体验 Demo

- 在 App 中完成八步数字宠物工作室。
- 使用固定标准猫/狗模型和动作。
- 用假任务模拟模型生成、绑骨和动作匹配。
- 真实实现素材上传、状态流转、3D 预览、用户选择和发布。
- 商户后台只实现异常任务列表。

这一阶段验证用户是否理解流程，以及模型审核和修改是否顺畅。

### P1：稳定的半自动版本

- 用视觉模型生成外观档案。
- 使用标准骨架模型，通过参数和纹理完成个性化。
- 真实实现视频反应识别和公共动作匹配。
- 使用 Blender 脚本自动导出 GLB/FBX 和 Unity 配置。
- 自动检查失败时进入人工队列。

这一阶段可以形成可交付的首版产品。

### P2：自由模型自动化

- 接入多视图图生 3D。
- 接入四足 rig-check、自动绑骨和动作重定向。
- 自动生成多个候选并运行变形测试。
- 统计各阶段成功率、费用和人工介入率。
- 只有达到质量门槛的模型才提供给用户。

### P3：自建和优化

- 评估 Hunyuan3D、UniRig 或后续模型的自建成本。
- 使用真实宠物失败案例训练质量评分和模型选择器。
- 建立猫、犬种和体型专用模板。
- 逐步降低外部 API 成本和人工介入率。

## 14. MVP 验收标准

- 用户不离开 App 即可完成素材检查、模型生成、绑骨预览、行为确认、动作选择和发布。
- App 关闭后任务继续运行，重新打开可以恢复进度。
- 每次生成都有明确版本，不覆盖已发布版本。
- 至少一套标准猫或狗骨架可以播放 15 个公共动作。
- 互动视频可以映射到有限反应标签和动作序列。
- 用户可以指出外观或动作问题并生成修改任务。
- 自动任务失败后可以进入后台异常队列，并从失败阶段恢复。
- 发布结果可以同时被 Web 预览和 Unity/PetBox 读取。
