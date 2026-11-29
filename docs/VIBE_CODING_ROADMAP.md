# MyPet 简化 Vibe Coding 路线

## 原则

每次只完成一个里程碑。先用假数据和示例模型跑通流程，再连接云端视觉模型、Unity和硬件。

## Milestone 0：Next.js 单体骨架

### 任务提示

```text
阅读 README.md 和 docs/TECHNICAL_BLUEPRINT.md。创建 apps/web Next.js
TypeScript 项目，使用 Prisma + SQLite。建立 data/uploads、processed、exports
目录，实现 /api/health 和简单首页。不要加入 Python、FastAPI、Docker、Redis、
Celery 或登录。完成后启动应用，运行类型检查并验证 SQLite 可读写。
```

### 验收

- Web 可以启动；
- `/api/health` 正常；
- `data/app.db` 创建成功；
- Windows 路径和中文文件名可以处理。

## Milestone 1：宠物资料和习惯问卷

```text
实现 Pet、HabitProfile 数据模型。完成宠物创建、编辑和习惯问卷页面。
问卷包含睡姿、活动姿态、活跃时间、常见动作、动作频率和排除动作。
使用 JSON Schema 定义问卷并验证提交数据。加入加载、空状态和错误状态。
```

## Milestone 2：人工分类上传

```text
实现 ClassifiedUpload 数据模型和分类上传页面。类别只允许 appearance、
name_call_response、command_response、owner_approach_response、sleep_pose、
activity_pose、pet_sound。支持批量上传，但每个文件必须选择类别。
互动视频需要 label、clipStartMs、clipEndMs、triggerMs。文件保存在
data/uploads，数据库保存相对路径。加入扩展名、大小和时长校验。
```

### 验收

- 不分类不能上传；
- 一个指令视频只对应一个指令；
- 可以在时间轴上标记触发点；
- 页面可回放裁剪区间。

## Milestone 3：FFmpeg关键帧和假分析器

```text
实现 FFmpegService。根据 triggerMs，从触发后 0、0.5、1、2、3、4、5、6 秒
抽取最多 8 张关键帧到 data/processed。实现 ReactionAnalyzer 接口和
FakeReactionAnalyzer，在未配置云端密钥时返回可预测的测试结果。
实现 AnalysisJob 状态和失败重试。不要加入队列服务。
```

## Milestone 4：云端视觉反应识别

```text
实现 CloudReactionAnalyzer。输入只能是关键帧、已知触发类别、trigger label
和允许的反应枚举；禁止上传完整视频。要求严格 JSON Schema 输出：
primaryReaction、secondaryReactions、firstVisibleReactionMs、confidence、
evidenceFrameIndexes。校验失败最多重试一次，然后进入人工填写流程。
```

## Milestone 5：主人审核

```text
实现 ReactionObservation 和审核页。显示原视频、触发标记、关键帧和 AI 结果。
允许主人接受、修改、拒绝或完全手动填写。只有 accepted 和 edited 数据进入
宠物行为档案。重新分析不能覆盖已确认数据。
```

## Milestone 6：外部动作目录

```text
实现 MotionAsset、MotionLicense 和 MotionCatalog 页面。支持登记动作 key、
显示名、文件路径、来源 URL、作者、授权类型、骨架版本和循环属性。
动作文件先由人工在 Blender/Unity 中完成重定向，再导入平台。
拒绝缺少来源或授权信息的动作。不要实现自动动作抓取和自动骨骼映射。
```

## Milestone 7：模型和行为映射

```text
使用 React Three Fiber 实现 GLB 预览。实现 BehaviorMotionMapping 页面，
让主人把已确认的互动反应映射到一个或多个 MotionAsset，并选择声音、速度、
频率和冷却时间。加入动作预览和映射冲突提示。
```

## Milestone 8：Web装置模拟器

```text
实现本地 PetStateMachine 和 Device Simulator。提供 name_call、command、
owner_approach、time_tick 按钮，按 BehaviorMotionMapping 播放 GLB 动作。
无互动时根据 HabitProfile 执行睡眠、观察、舔爪和换姿势。
不要调用运行时大模型。加入状态、当前动作和触发日志面板。
```

### 验收

- 三类互动可以触发动作；
- 3 至 5 个指令有独立映射；
- 未配置动作时执行通用观察；
- 不会连续机械重复同一动作。

## Milestone 9：导出Unity配置

```text
实现 /api/pets/:id/runtime-config 和导出按钮。导出宠物信息、习惯、动作目录、
行为映射和声音目录为版本化 JSON。使用 Zod 或 JSON Schema 校验，生成
fixtures/runtime-config.example.json，并为兼容性写测试。
```

## Milestone 10：Unity运行时

```text
建立 unity-client。加载 runtime-config、宠物 FBX/GLB 和动作。实现
PetStateMachine、MotionController、AudioController 和调试面板。
先使用键盘触发呼名、指令和靠近；实现纯黑背景、水平镜像和窗口化输出。
验证动作切换、循环、冷却和声音同步。
```

## Milestone 11：实时输入和投影盒

1. 接入 sherpa-onnx，识别名字和 3 至 5 个固定指令；
2. 接入 ToF 距离传感器产生靠近事件；
3. 调整麦克风、扬声器和触发阈值；
4. 接入透明板和显示屏；
5. 做四小时稳定运行测试。

## 固定提示尾句

每次给代码智能体的任务末尾附加：

```text
只完成本里程碑，不加入进阶技术。复用已有数据结构和组件。
实现加载、空状态、错误状态和输入校验。运行格式化、类型检查、测试，
并实际启动受影响页面验证。最后列出修改文件、验证结果和剩余限制。
```

## 推荐工期

| 模块 | 时间 |
|---|---:|
| Web骨架、档案、问卷 | 1周 |
| 分类上传、标记和FFmpeg | 1至2周 |
| AI识别和审核 | 1周 |
| 动作目录、映射和Web模拟器 | 1至2周 |
| 3D资产人工处理 | 1至2周，可并行 |
| Unity和硬件 | 2周 |

个人 Vibe Coding 的简化 Demo 预计需要 6 至 9 周。

