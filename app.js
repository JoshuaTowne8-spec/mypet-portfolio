const defaultActivityProfile = {
  frequencies: {
    walking: "daily",
    running: "sometimes",
    jumping: "rarely",
    sitting: "often",
    lying: "often",
    stretching: "daily",
  },
  wakeTime: "07:10",
  breakfastTime: "07:40",
  napStart: "12:30",
  napEnd: "15:00",
  activeStart: "17:30",
  activeEnd: "20:00",
  sleepTime: "22:30",
};

function loadActivityProfile() {
  try {
    const stored = JSON.parse(localStorage.getItem("mypet-activity-profile") || "null");
    return stored
      ? { ...defaultActivityProfile, ...stored, frequencies: { ...defaultActivityProfile.frequencies, ...(stored.frequencies || {}) } }
      : { ...defaultActivityProfile, frequencies: { ...defaultActivityProfile.frequencies } };
  } catch (_error) {
    return { ...defaultActivityProfile, frequencies: { ...defaultActivityProfile.frequencies } };
  }
}

const appState = {
  petName: "豆豆",
  uploadCount: Number(localStorage.getItem("mypet-upload-count") || 6),
  appearanceUploads: (localStorage.getItem("mypet-appearance-uploads") || "").split(",").filter(Boolean),
  soundUploaded: localStorage.getItem("mypet-sound-uploaded") === "true",
  postureUploads: (localStorage.getItem("mypet-posture-uploads") || "").split(",").filter(Boolean),
  interactionUploaded: localStorage.getItem("mypet-interaction-uploaded") === "true",
  activityQuestionnaireCompleted: localStorage.getItem("mypet-activity-questionnaire-completed") === "true",
  activityProfile: loadActivityProfile(),
  modelSelected: localStorage.getItem("mypet-model-selected") === "true",
  published: localStorage.getItem("mypet-published") === "true",
  deviceBound: localStorage.getItem("mypet-device-bound") === "true",
  selectedPlan: localStorage.getItem("mypet-selected-plan") || "",
  petMode: localStorage.getItem("mypet-pet-mode") || "regular",
  previewTrigger: "name",
  mediaIssue: "passed",
  uploadingAppearanceId: "",
  petMessage: "Hi! Tap my head or call my name.",
};

const routeMeta = {
  home: ["首页", "首页"],
  digitalProduct: ["首页", "数字互动形象"],
  serviceProduct: ["首页", "完整陪伴服务"],
  notifications: ["首页", "消息中心"],
  pets: ["首页旅程", "宠物概览"],
  profile: ["首页旅程", "宠物档案"],
  studio: ["数字宠物工作室", "工作室主轴"],
  materials: ["数字宠物工作室", "素材体检与档案"],
  appearanceSound: ["数字宠物工作室", "外观与声音"],
  postures: ["数字宠物工作室", "日常姿态素材"],
  upload: ["数字宠物工作室", "互动视频素材"],
  activityQuestionnaire: ["数字宠物工作室", "生活习惯问卷"],
  appearance: ["数字宠物工作室", "外观档案"],
  model: ["数字宠物工作室", "模型生成"],
  rig: ["数字宠物工作室", "自动绑骨"],
  behavior: ["数字宠物工作室", "行为与动作匹配"],
  preview: ["数字宠物工作室", "整体预览"],
  publish: ["数字宠物工作室", "发布数字形象"],
  agent: ["首页旅程", "智能体概览"],
  agentOwner: ["首页旅程", "主人互动"],
  agentHabits: ["首页旅程", "日常习惯"],
  agentStyle: ["首页旅程", "表现风格"],
  agentMemory: ["首页旅程", "记忆与隐私"],
  agentTest: ["首页旅程", "测试与发布"],
  interact: ["首页旅程", "数字宠物房间"],
  simulator: ["首页旅程", "互动模拟器"],
  habits: ["首页旅程", "自主习惯"],
  actions: ["首页旅程", "动作收藏"],
  history: ["首页旅程", "互动记录"],
  devices: ["首页旅程", "设备概览"],
  shop: ["首页旅程", "PetBox 商品"],
  deviceDetail: ["首页旅程", "商品详情"],
  bind: ["首页旅程", "扫码绑定"],
  network: ["首页旅程", "网络配置"],
  sync: ["首页旅程", "同步数字宠物"],
  control: ["首页旅程", "设备控制"],
  diagnostics: ["首页旅程", "设备诊断"],
  me: ["My Pet", "My Pet"],
  account: ["My Pet", "账号与家庭"],
  orders: ["My Pet", "订单与物流"],
  support: ["My Pet", "客服与售后"],
  privacy: ["My Pet", "通知与隐私"],
};

const tabRoutes = [
  ["home", "首页", "首"],
  ["me", "My Pet", "宠"],
];

const postureCatalog = [
  { id: "standing", name: "自然站立", requirement: "必需", guide: "全身侧面入镜，四肢与尾巴不要被遮挡", use: "校准体型、腿长和默认站姿" },
  { id: "lying", name: "趴下休息", requirement: "必需", guide: "记录胸腹贴地、前爪和头部的位置", use: "生成等待与安静陪伴动作" },
  { id: "sleeping", name: "睡觉姿态", requirement: "必需", guide: "拍摄最常见的侧睡、蜷睡或趴睡姿势", use: "生成夜间与长时间休息状态" },
  { id: "walking", name: "自然走路", requirement: "必需", guide: "从侧面拍摄连续行走 3–10 秒，保留完整四肢", use: "匹配步幅、速度与日常移动姿态" },
  { id: "running", name: "跑动姿态", requirement: "必需", guide: "在安全空间拍摄短距离跑动，镜头尽量跟随宠物", use: "匹配奔跑节奏和身体起伏" },
  { id: "jumping", name: "跳跃动作", requirement: "必需", guide: "拍摄一次完整起跳和落地，避免遮挡四肢", use: "生成轻跳、跃起和互动跳跃动作" },
  { id: "sitting", name: "平时坐姿", requirement: "可选", guide: "从侧前方拍摄，保留完整后腿与尾巴", use: "调整坐下后的身体重心" },
  { id: "stretching", name: "伸懒腰", requirement: "可选", guide: "上传一段 3–10 秒完整动作视频", use: "补充醒来后的自然变化" },
];

const corePostureIds = ["standing", "lying", "sleeping", "walking", "running", "jumping"];

const appearanceCatalog = [
  { id: "front", name: "正面照片", hint: "面部、胸口与双眼清晰", mark: "正" },
  { id: "side", name: "侧面照片", hint: "完整身体轮廓与四肢", mark: "侧" },
  { id: "back", name: "背面照片", hint: "背部、尾巴和后腿入镜", mark: "背" },
  { id: "detail", name: "花纹细节", hint: "脸部或特殊毛色标记", mark: "纹" },
];

const activityFrequencyCatalog = [
  { id: "walking", mark: "走", title: "自然走动", hint: "在家中或户外慢慢走动" },
  { id: "running", mark: "跑", title: "跑动玩耍", hint: "追逐、奔跑或兴奋活动" },
  { id: "jumping", mark: "跳", title: "跳跃", hint: "跳上沙发、扑跳或原地跃起" },
  { id: "sitting", mark: "坐", title: "坐下观察", hint: "坐着看主人或周围环境" },
  { id: "lying", mark: "趴", title: "趴下休息", hint: "清醒状态下安静趴着" },
  { id: "stretching", mark: "伸", title: "伸懒腰", hint: "醒来或活动前后的伸展" },
];

const frequencyOptions = [
  ["rarely", "几乎不"],
  ["sometimes", "偶尔"],
  ["daily", "每天 1–2 次"],
  ["often", "每天多次"],
];

function routePath(name) { return `#/${name}`; }
function go(name) { window.location.hash = routePath(name); }
function currentRoute() { return window.location.hash.replace(/^#\//, "") || "home"; }

function icon(text) { return `<span class="card-icon" aria-hidden="true">${text}</span>`; }
function badge(text, variant = "") { return `<span class="badge ${variant}">${text}</span>`; }
function routeButton(route, title, description, iconText = "·", tag = "") {
  return `<button class="card" type="button" data-route="${route}">${icon(iconText)}<strong>${title}</strong><small>${description}</small>${tag}</button>`;
}
function listRow(route, title, description = "", leading = "·", trailing = "›") {
  return `<button class="list-row" type="button" data-route="${route}">${icon(leading)}<span class="row-copy"><strong>${title}</strong>${description ? `<small>${description}</small>` : ""}</span><span class="chevron">${trailing}</span></button>`;
}
function topbar(title, subtitle = "", back = null, action = "") {
  return `<header class="topbar">${back ? `<button class="icon-button" type="button" data-route="${back}" aria-label="返回">←</button>` : ""}<div class="topbar-copy"><h1>${title}</h1>${subtitle ? `<p>${subtitle}</p>` : ""}</div>${action || (!back ? `<button class="icon-button" type="button" data-route="notifications" aria-label="消息中心">○</button>` : "")}</header>`;
}
function tabs(active) {
  return `<nav class="tabbar" aria-label="主导航">${tabRoutes.map(([route, label, mark]) => `<button class="tab-button ${active === route ? "active" : ""}" type="button" data-route="${route}"><i>${mark}</i><span>${label}</span></button>`).join("")}</nav>`;
}
function screen(content, activeTab = null, extraClass = "") {
  return `<section class="screen ${activeTab ? "" : "no-tabs"} ${extraClass}">${content}</section>${activeTab ? tabs(activeTab) : ""}`;
}
function petStage(label = "3D 数字宠物预览占位") {
  return `<div class="pet-stage" aria-label="${label}"><div class="pet-shape" aria-hidden="true"></div><span class="pet-label">${label}</span></div>`;
}
function progress(value, left, right) {
  return `<div class="progress-track" aria-label="完成进度 ${value}%"><div class="progress-bar" style="width:${value}%"></div></div><div class="progress-meta"><span>${left}</span><span>${right}</span></div>`;
}

function materialRecordCount() {
  return mediaUploadCount()
    + corePostureCount()
    + Number(appState.interactionUploaded)
    + Number(appState.activityQuestionnaireCompleted);
}

function optionSelected(value, expected) {
  return value === expected ? " selected" : "";
}

function frequencyQuestion(item) {
  const value = appState.activityProfile.frequencies[item.id] || "sometimes";
  return `<label class="frequency-question" for="frequency-${item.id}">
    <span class="question-mark" aria-hidden="true">${item.mark}</span>
    <span class="question-copy"><strong>${item.title}</strong><small>${item.hint}</small></span>
    <select id="frequency-${item.id}" data-frequency="${item.id}" aria-label="${item.title}的出现频率">
      ${frequencyOptions.map(([key, label]) => `<option value="${key}"${optionSelected(value, key)}>${label}</option>`).join("")}
    </select>
  </label>`;
}

function scheduleField(id, label, hint) {
  return `<label class="schedule-field" for="schedule-${id}">
    <span><strong>${label}</strong><small>${hint}</small></span>
    <input id="schedule-${id}" type="time" data-schedule="${id}" value="${appState.activityProfile[id]}" />
  </label>`;
}

function postureCard(item) {
  const completed = appState.postureUploads.includes(item.id);
  return `<article class="posture-card ${completed ? "complete" : ""}">
    <div class="pose-preview pose-${item.id}" aria-label="${item.name}拍摄姿态示意">
      <span class="pose-animal" aria-hidden="true"><i class="pose-head"></i><i class="pose-body"></i><i class="pose-legs"></i><i class="pose-tail"></i></span>
      <span class="pose-status">${completed ? "已添加" : item.requirement}</span>
    </div>
    <div class="posture-copy"><h3>${item.name}</h3><p>${item.guide}</p><small>用于：${item.use}</small></div>
    <button class="secondary-button" type="button" data-action="upload-posture" data-posture="${item.id}" data-posture-name="${item.name}">${completed ? "重新上传" : "上传照片或视频"}</button>
  </article>`;
}

function extraPoseUploadBanner() {
  const completed = appState.postureUploads.includes("extra");
  return `<section class="extra-pose-banner ${completed ? "complete" : ""}" aria-label="补充动作上传槽">
    <div class="extra-pose-banner-main">
      <span class="extra-pose-upload-icon" aria-hidden="true">${completed ? "✓" : "+"}</span>
      <div class="extra-pose-copy">
        <span>EXTRA POSES · 可选</span>
        <h3>${completed ? "补充动作素材已添加" : "上传它独有的小动作"}</h3>
        <p>${completed ? "可以继续添加或替换素材，让数字宠物的日常表现更像它。" : "坐姿 · 伸懒腰 · 打滚 · 握手 · 玩耍，可上传照片或 3–10 秒视频。"}</p>
      </div>
    </div>
    <div class="extra-pose-tags" aria-label="动作来源"><span>公共动作库：基础动作</span><span>你的素材：个性姿态</span></div>
    <button class="secondary-button extra-pose-button" type="button" data-action="upload-posture" data-posture="extra" data-posture-name="补充动作">${completed ? "继续添加素材" : "上传 Extra Poses"}</button>
  </section>`;
}

function corePostureCount() {
  return corePostureIds.filter((id) => appState.postureUploads.includes(id)).length;
}

function mediaUploadCount() {
  return appState.appearanceUploads.length + (appState.soundUploaded ? 1 : 0);
}

function completedMediaMessage() {
  const missing = 5 - mediaUploadCount();
  return missing > 0 ? `已保存，仍可补充 ${missing} 项外观或声音素材` : "外观与声音素材已准备完成";
}

function appearanceUploadCard(item) {
  const completed = appState.appearanceUploads.includes(item.id);
  const uploading = appState.uploadingAppearanceId === item.id;
  return `<button class="media-upload-tile ${completed ? "complete" : ""}" type="button" data-action="upload-appearance" data-appearance="${item.id}" data-appearance-name="${item.name}" ${uploading ? "disabled" : ""}>
    <span class="media-tile-icon" aria-hidden="true">${completed ? "✓" : item.mark}</span>
    <span class="media-tile-copy"><strong>${item.name}</strong><small>${uploading ? "上传中 · 68%" : completed ? "已添加 · 点击可重新选择" : item.hint}</small></span>
    <span class="media-tile-action">${uploading ? "检查中" : completed ? "更换" : "上传"}</span>
  </button>`;
}

function mediaReviewPanel() {
  const hasFront = appState.appearanceUploads.includes("front");
  const uploading = appState.uploadingAppearanceId === "front";
  const issues = {
    passed: ["检查通过", "宠物全身清晰 · 光线充足", "可以用于外观建模"],
    cropped: ["需要重新上传", "前爪未完整入镜", "请后退一些，让全身和四肢都在画面中"],
    format: ["文件格式不支持", "请使用 JPG、PNG、MP4 或 MOV", "选择其他文件后重试"],
    duration: ["视频过长", "建议裁剪至 3–20 秒", "保留动作开始和结束的完整片段"],
    duplicate: ["重复素材", "这份文件已在另一个上传槽中", "可换一张角度不同的照片"],
    network: ["上传已暂停", "网络连接中断", "连接恢复后可继续上传"],
  };
  const issue = issues[appState.mediaIssue] || issues.passed;
  return `<section class="media-review-card" aria-label="素材检查与纠错">
    <div class="media-review-heading"><strong>素材体检 · 正面照片</strong><span>${hasFront ? "已自动保存" : "上传前预览"}</span></div>
    <div class="media-review-body"><div class="media-review-thumb" aria-label="${hasFront ? "正面照片缩略图示意" : "拍摄示例"}">${hasFront ? '<img src="assets/golden-retriever-cutout.png" alt="宠物正面素材示意" />' : "＋"}</div><div><strong class="${appState.mediaIssue === "passed" ? "is-passed" : "is-error"}">${uploading ? "上传中 · 68%" : hasFront ? issue[0] : "拍摄示例"}</strong><p>${hasFront ? issue[1] : "自然光下拍摄，让头部、胸口与前爪入镜"}</p><small>${hasFront ? issue[2] : "建议：背景简洁，宠物独自入镜"}</small></div></div>
    ${uploading ? '<div class="media-review-progress"><span></span></div>' : ""}
    ${hasFront ? `<div class="media-review-actions"><button type="button" data-action="upload-appearance" data-appearance="front" data-appearance-name="正面照片">替换</button><button type="button" data-action="remove-appearance" data-appearance="front">删除</button>${appState.mediaIssue === "network" ? '<button type="button" data-action="media-issue" data-issue="passed">继续上传</button>' : ""}</div>` : `<div class="media-review-actions"><span>上传后显示进度、缩略图与检查结果</span></div>`}
    <details class="media-review-cases"><summary>查看异常状态示例</summary><div>${Object.entries(issues).filter(([key]) => key !== "passed").map(([key, value]) => `<button type="button" data-action="media-issue" data-issue="${key}">${value[0]}</button>`).join("")}<button type="button" data-action="media-issue" data-issue="passed">检查通过</button></div></details>
  </section>`;
}

function myPetContent() {
  const previewMode = appState.petMode === "preview";
  const actions = [
    ["name", "呼名", "Call name", "I heard you! I’ll look up and come closer.", "互动视频 · 呼名样本", "抬头 → 靠近 · 约 3.2 秒"],
    ["command", "口令", "Command", "I recognize that cue and respond the way you taught me.", "互动视频 · 特殊指令", "注意口令 → 做出对应回应"],
    ["approach", "靠近", "Come close", "I noticed you nearby. I’ll look up to greet you.", "互动视频 · 主人靠近", "转头 → 迎接主人"],
    ["touch", "触摸", "Touch", "I felt that! I’ll lean a little closer.", "触屏互动 · 通用反馈", "眨眼 → 轻轻靠近"],
  ];
  const selectedAction = actions.find(([key]) => key === appState.previewTrigger) || actions[0];

  return `<header class="my-pet-header">
      <div><span class="my-pet-kicker">YOUR DIGITAL COMPANION</span><h1>My Pet</h1></div>
      <span class="pet-online"><i></i>豆豆 · online</span>
    </header>
    <section class="my-pet-stage" aria-label="豆豆的数字互动空间">
      <span class="pet-mood"><i></i>Relaxing with you</span>
      <button class="pet-side-action pet-guide-button" type="button" data-action="open-pet-guide" aria-label="查看互动说明"><span aria-hidden="true">?</span></button>
      <button class="pet-side-action petbox-button" type="button" data-action="open-petbox" aria-label="连接 PetBox"><span aria-hidden="true">□</span></button>
      <button class="pet-touch-target" type="button" data-action="pet-touch" aria-label="触摸豆豆">
        <span class="digital-pet" aria-hidden="true"><i class="pet-ear left"></i><i class="pet-ear right"></i><i class="pet-head"><b class="eye left"></b><b class="eye right"></b><b class="nose"></b></i><i class="pet-body"></i><i class="pet-belly"></i><i class="pet-paw left"></i><i class="pet-paw right"></i><i class="pet-tail"></i></span>
      </button>
      <p class="pet-speech" aria-live="polite">“${appState.petMessage}”</p>
    </section>
    <div class="pet-mode-switch" role="group" aria-label="互动模式">
      <button class="${previewMode ? "" : "active"}" type="button" data-action="pet-mode" data-mode="regular"><span aria-hidden="true">♡</span>常规模式</button>
      <button class="${previewMode ? "active" : ""}" type="button" data-action="pet-mode" data-mode="preview"><span aria-hidden="true">▷</span>动作预览</button>
    </div>
    ${previewMode ? `<section class="pet-preview-panel"><div class="pet-action-preview" aria-label="互动触发预览">${actions.map(([key, cn, en, message], index) => `<button class="pet-action-chip ${key === appState.previewTrigger ? "selected" : ""}" type="button" data-action="pet-response" data-trigger="${key}"><i aria-hidden="true">${["♪", "▷", "⌁", "♡"][index]}</i><strong>${cn}</strong><small>${en}</small></button>`).join("")}</div><div class="pet-preview-result"><strong>预览：${selectedAction[1]}</strong><span>${selectedAction[5]}</span><small>回应来源：${selectedAction[4]}</small></div></section>` : `<section class="pet-regular-hint"><span aria-hidden="true">⌁</span><div><strong>直接和豆豆互动</strong><p>触摸屏幕中的它、说出名字，或靠近手机查看自然回应。</p></div></section>`}
    <div id="pet-guide-modal" class="pet-modal-backdrop" hidden>
      <section class="pet-modal guide-modal" role="dialog" aria-modal="true" aria-labelledby="pet-guide-title">
        <button class="pet-modal-close" type="button" data-action="close-pet-modal" aria-label="关闭互动说明">×</button>
        <span class="modal-kicker">HOW TO PLAY</span><h2 id="pet-guide-title">来和我玩吧</h2><p class="modal-intro">这是我听到你、看到你靠近时，可能做出的回应。</p>
        <ul class="pet-guide-list">
          <li><i>♪</i><span><strong>叫我的名字</strong><small>“我的耳朵会动一动，再抬头看看是不是你。”</small></span></li>
          <li><i>▷</i><span><strong>说出特殊指令</strong><small>“我会试着做出我们练习过的动作。”</small></span></li>
          <li><i>⌁</i><span><strong>慢慢靠近我</strong><small>“我会注意到你，再用自己的方式迎接你。”</small></span></li>
          <li><i>♡</i><span><strong>摸摸屏幕里的我</strong><small>“摸摸头或背部，我可能会眨眼、靠近或叫一声。”</small></span></li>
        </ul>
        <p class="pet-modal-note">“每次的反应可能会有一点点不同哦。”</p>
      </section>
    </div>
    <div id="petbox-modal" class="pet-modal-backdrop" hidden>
      <section class="pet-modal petbox-modal" role="dialog" aria-modal="true" aria-labelledby="petbox-modal-title">
        <button class="pet-modal-close" type="button" data-action="close-pet-modal" aria-label="关闭设备连接">×</button>
        <span class="modal-kicker">PETBOX</span><h2 id="petbox-modal-title">连接 PetBox</h2>
        <div class="petbox-device-card"><span class="device-cube" aria-hidden="true">□</span><div><strong>PetBox · Living Room</strong><small><i></i>${appState.deviceBound ? "已连接并在线" : "已发现，等待连接"}</small></div></div>
        <label class="petbox-setting"><span><strong>自动同步豆豆</strong><small>发布新版本后自动更新</small></span><input type="checkbox" checked /></label>
        <label class="petbox-setting"><span><strong>靠近感应</strong><small>主人靠近时唤醒互动</small></span><input type="checkbox" checked /></label>
        <button class="primary-button petbox-connect" type="button" data-action="connect-petbox">${appState.deviceBound ? "设备已连接" : "连接附近设备"}</button>
        <button class="secondary-button petbox-scan" type="button" data-route="bind">扫描设备二维码</button>
        <p class="petbox-helper">仅在配置时使用蓝牙与 Wi-Fi。</p>
      </section>
    </div>`;
}

function homeContent() {
  const planName = appState.selectedPlan === "complete" ? "完整陪伴服务" : "数字互动形象";
  return `${topbar("MyPet", "选择一种产品，按步骤完成创建")}
    <section class="product-intro" aria-labelledby="product-intro-title">
      <div class="intro-copy">
        <span class="soft-label">两种陪伴产品</span>
        <h2 id="product-intro-title">让熟悉的它，以新的方式陪在身边</h2>
        <p>选择产品后进入独立的制作界面，每次只完成一个步骤。</p>
      </div>
      <button class="product-card digital-product" type="button" data-route="digitalProduct">
        <div class="product-visual digital-visual">${petStage("数字互动形象")}</div>
        <span class="product-copy"><small>仅数字服务</small><strong>数字互动形象</strong><span>外观、动作、声音和智能体</span></span>
        <i>查看产品 ›</i>
      </button>
      <button class="product-card service-product" type="button" data-route="serviceProduct">
        <div class="product-visual box-visual"><span class="mini-box"><b>豆豆</b></span></div>
        <span class="product-copy"><small>完整陪伴服务</small><strong>数字形象 + PetBox</strong><span>从内容制作到实体设备启用</span></span>
        <i>查看产品 ›</i>
      </button>
    </section>
    ${appState.selectedPlan ? `<section class="continue-card"><span class="soft-label">正在进行</span><h2>${planName}</h2><p>下一步：填写宠物资料，再进入数字宠物工作室完成制作。</p><button class="primary-button accent" type="button" data-route="profile">继续创建</button></section>` : ""}`;
}

const renderers = {
  home: () => screen(homeContent(), "home", "home-screen"),

  digitalProduct: () => screen(`${topbar("数字互动形象", "让它在手机里回应你", "home")}<div class="product-detail-hero digital-detail"><span class="detail-kicker">DIGITAL COMPANION</span>${petStage("豆豆 · 数字互动形象预览")}<h2>一只会回应你的数字宠物</h2><p>根据你分类上传的照片、日常姿态、互动视频、声音与习惯问卷，生成外观、动作库和个体化智能体。</p><div class="detail-tags"><span>3D 形象</span><span>日常姿态</span><span>个体互动</span></div></div><div class="section-heading"><h2>制作顺序</h2><span>由工作室统一组织</span></div><ol class="service-steps"><li><b>1</b><span><strong>填写宠物资料</strong><small>建立基础档案</small></span></li><li><b>2</b><span><strong>进入数字宠物工作室</strong><small>完成素材体检、模型、绑骨、动作与发布</small></span></li><li><b>3</b><span><strong>设置宠物智能体</strong><small>主人互动、日常习惯和回应风格</small></span></li><li><b>4</b><span><strong>测试最终互动</strong><small>检查数字形象的动作与声音</small></span></li></ol><button class="primary-button accent" type="button" data-action="choose-plan" data-plan="digital">开始创建</button>`, null, "product-detail-screen"),

  serviceProduct: () => screen(`${topbar("完整陪伴服务", "数字形象与 PetBox 一起交付", "home")}<div class="product-detail-hero service-detail"><span class="detail-kicker">COMPLETE SERVICE</span><div class="large-box-visual"><span class="holo-pet">豆豆</span><span class="box-base">PETBOX</span></div><h2>把数字宠物带进真实空间</h2><p>包含数字互动形象制作、PetBox 全息投影盒，以及绑定、同步和设备控制服务。</p><div class="detail-tags"><span>数字形象</span><span>PetBox</span><span>启用服务</span></div></div><div class="section-heading"><h2>完整服务路径</h2><span>按界面依次完成</span></div><ol class="service-steps"><li><b>1</b><span><strong>创建数字宠物</strong><small>宠物资料、素材与形象制作</small></span></li><li><b>2</b><span><strong>配置互动智能体</strong><small>设置回应、习惯和动作</small></span></li><li><b>3</b><span><strong>购买并启用 PetBox</strong><small>购买、绑定、联网、同步和校准</small></span></li></ol><button class="primary-button accent" type="button" data-action="choose-plan" data-plan="complete">开始完整服务</button>`, null, "product-detail-screen"),

  notifications: () => screen(`${topbar("消息中心", "制作、互动和设备通知", "home")}<div class="list-card">${listRow("behavior", "需要确认一条互动反应", "今天 19:42 · 豆豆对呼名的回应已完成分析", "1")}${listRow("studio", "数字形象已进入动作匹配", "今天 18:10 · 无需操作", "2")}${listRow("devices", "欢迎了解 PetBox", "昨天 · 在设备中呈现并与豆豆互动", "3")}</div>`, null),

  pets: () => screen(`${topbar("宠物概览", "豆豆的资料、形象与智能体", "home")}<div class="hero-card accent"><div style="display:flex;align-items:center;gap:14px"><div class="brand-mark" style="width:58px;height:58px;margin:0;background:white">豆</div><div><h2 style="margin:0">豆豆</h2><p style="margin:3px 0 0">金毛犬 · 6 岁 · 陪伴模式</p></div></div></div><div class="section-heading"><h2>宠物资料</h2></div><div class="list-card">${listRow("profile", "宠物档案", "基础资料和使用情境", "档")}${listRow("studio", "数字宠物工作室", "素材、模型、绑骨、动作与发布", "工")}${listRow("agent", "宠物智能体", "主人互动、习惯、风格和记忆", "脑")}</div><div class="section-heading"><h2>版本与设置</h2></div><div class="list-card">${listRow("preview", "数字形象版本", appState.published ? "v1.0 已发布" : "草稿 · 等待确认", "版")}${listRow("privacy", "宠物数据设置", "授权、导出与删除", "设")}</div>`, "home"),

  profile: () => screen(`${topbar("宠物档案", "步骤 1/6 · 建立基础资料", appState.selectedPlan === "complete" ? "serviceProduct" : "digitalProduct")}<div class="form-card"><div class="field"><label>名字</label><input value="豆豆" /></div><div class="field"><label>物种</label><select><option>狗</option><option>猫</option></select></div><div class="field"><label>品种</label><input value="金毛寻回犬" /></div><div class="field"><label>生日或年龄</label><input value="2020 年 5 月 · 6 岁" /></div><div class="field"><label>使用情境</label><select><option>日常陪伴</option><option>纪念陪伴</option></select></div></div><div style="height:14px"></div><button class="primary-button" type="button" data-action="save-profile">保存并进入工作室</button>`, null),

  materials: () => {
    const completed = materialRecordCount();
    return screen(`${topbar("素材体检与档案", "数字宠物工作室 · 阶段 1/6", "studio", `<button class="icon-button" type="button" data-route="appearanceSound" aria-label="上传外观与声音素材">＋</button>`)}
      <div class="hero-card"><strong>体检进度</strong>${progress(Math.round(completed / 13 * 100), `${completed}/13 已完成`, "素材与问卷一起生成行为")}
        <p style="margin:10px 0 0">这里集中检查生成数字宠物所需的外观、声音、日常姿态、互动视频和生活习惯。</p>
      </div>
      <div class="section-heading"><h2>外观与声音</h2><span>${mediaUploadCount()}/5</span></div>
      <div class="list-card">${listRow("appearanceSound", "外观照片", `正面、侧面、背面与花纹 · ${appState.appearanceUploads.length}/4`, "照")}${listRow("appearanceSound", "宠物声音", appState.soundUploaded ? "叫声样本已添加 · 1/1" : "上传或录制清晰叫声 · 0/1", "声")}</div>
      <div class="section-heading"><h2>日常动作与姿态</h2><span>融入模型与动作设计</span></div>
      <div class="list-card">${listRow("postures", "站、趴、睡、走、跑与跳", `${corePostureCount()}/6 个核心姿态已添加`, "姿")}</div>
      <div class="section-heading"><h2>互动反馈</h2></div>
      <div class="list-card">${listRow("upload", "主人呼名", appState.interactionUploaded ? "互动视频已添加 · 1/3" : "主人呼叫后宠物的反应 · 0/3", "名")}${listRow("upload", "特殊指令", "选择具体指令并上传 · 0/2", "令")}${listRow("upload", "主人靠近", "拍摄主人靠近后的反应 · 0/2", "近")}</div>
      <div class="section-heading"><h2>生活习惯</h2><span>让实时活动更自然</span></div>
      <div class="list-card">${listRow("activityQuestionnaire", "动作频率与作息问卷", appState.activityQuestionnaireCompleted ? "已保存 · 可继续修改" : "待填写 · 约 3 分钟", "习", appState.activityQuestionnaireCompleted ? "✓" : "›")}</div>
      <div style="height:14px"></div><button class="primary-button accent" type="button" data-route="appearanceSound">开始体检并补充素材</button>`, null, "material-check-screen");
  },

  appearanceSound: () => {
    const completed = mediaUploadCount();
    return screen(`${topbar("外观与声音", "素材 1/4 · 建立外观与声音特征", "materials")}<section class="media-progress-card" aria-label="外观与声音素材完成度"><div><span>素材 1/4 · 外观与声音</span><strong>${completed}/5</strong></div>${progress(completed * 20, `${appState.appearanceUploads.length}/4 张外观照片`, appState.soundUploaded ? "声音已添加" : "还需声音样本")}</section><div class="section-heading"><h2>外观照片</h2><span>自然光 · 单只宠物入镜</span></div><div class="appearance-upload-grid">${appearanceCatalog.map(appearanceUploadCard).join("")}</div>${mediaReviewPanel()}<div class="section-heading"><h2>叫声样本</h2><span>${appState.soundUploaded ? "1/1" : "0/1"}</span></div><section class="sound-upload-card ${appState.soundUploaded ? "complete" : ""}"><div class="sound-symbol" aria-hidden="true">♪</div><div class="sound-copy"><strong>${appState.soundUploaded ? "豆豆的声音样本 01" : "宠物叫声或呼噜声"}</strong><small>${appState.soundUploaded ? "12 秒 · 环境声音清晰" : "上传或录制 5–30 秒，尽量避开电视和多人说话"}</small><div class="sound-wave" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div></div><div class="sound-actions"><button class="secondary-button upload-audio-button" type="button" data-action="upload-sound">${appState.soundUploaded ? "更换音频" : "上传音频"}</button><button class="secondary-button record-button" type="button" data-action="record-sound">录制声音</button></div></section><aside class="media-tip"><span class="media-tip-icon" aria-hidden="true">♪</span><div><strong>素材用途</strong><p>用于还原毛色、体型、花纹，以及互动时的声音反馈。</p></div></aside><button class="primary-button accent media-continue-button" type="button" data-action="save-media">保存并继续：日常姿态</button>`, null, "appearance-sound-screen");
  },

  upload: () => screen(`${topbar("互动素材", "素材 3/4 · 当前分类：主人呼名", "postures")}
    <div class="upload-box ${appState.interactionUploaded ? "complete" : ""}"><div class="upload-icon">${appState.interactionUploaded ? "✓" : "＋"}</div><h2>${appState.interactionUploaded ? "互动视频已添加" : "选择 3–20 秒视频"}</h2><p>${appState.interactionUploaded ? "12 秒 · 已标记呼名发生时刻，可继续填写生活习惯。" : "视频中只包含一次明确呼名。上传后标记呼名发生的时刻。"}</p><button class="secondary-button" type="button" data-action="select-interaction-video">${appState.interactionUploaded ? "重新选择" : "从相册选择"}</button></div>
    <div class="section-heading"><h2>拍摄要求</h2></div>
    <div class="list-card">${listRow("upload", "宠物完整入镜", "尽量保持镜头稳定", "1", "✓")}${listRow("upload", "先安静，再呼叫名字", "呼名后继续拍摄 3 秒", "2", "✓")}${listRow("upload", "避免多人同时发声", "便于识别触发时刻", "3", "✓")}</div>
    <div style="height:14px"></div><button class="primary-button accent" type="button" data-action="complete-materials">${appState.interactionUploaded ? "继续：生活习惯问卷" : "模拟上传并继续"}</button>`, null),

  activityQuestionnaire: () => screen(`${topbar("生活习惯问卷", "素材 4/4 · 让它的日常更像真实的它", "upload")}
    <section class="questionnaire-intro" aria-labelledby="questionnaire-title">
      <div class="questionnaire-intro-heading"><span class="questionnaire-kicker">约 3 分钟</span><span>${appState.activityQuestionnaireCompleted ? "已保存" : "草稿自动保留"}</span></div>
      <h2 id="questionnaire-title">补充豆豆平时怎么活动</h2>
      <p>素材告诉我们动作长什么样，问卷告诉我们这些动作什么时候、多久发生一次。</p>
      <div class="questionnaire-progress" aria-label="素材准备共四步，当前第四步"><i></i><i></i><i></i><i class="current"></i></div>
    </section>

    <section class="questionnaire-section" aria-labelledby="frequency-title">
      <div class="questionnaire-section-heading"><span>01</span><div><h2 id="frequency-title">动作出现频率</h2><p>选择最接近通常情况的一项</p></div></div>
      <div class="frequency-list">${activityFrequencyCatalog.map(frequencyQuestion).join("")}</div>
    </section>

    <section class="questionnaire-section" aria-labelledby="schedule-title">
      <div class="questionnaire-section-heading"><span>02</span><div><h2 id="schedule-title">一天中的作息</h2><p>时间不需要非常精确，按平时习惯填写</p></div></div>
      <div class="schedule-list">
        ${scheduleField("wakeTime", "通常醒来", "一天开始")}
        ${scheduleField("breakfastTime", "第一顿进食", "早餐或第一次喂食")}
        <div class="schedule-pair" role="group" aria-label="午间休息时间">
          <span><strong>午间休息</strong><small>常见的小睡时段</small></span>
          <label><span>开始</span><input type="time" data-schedule="napStart" value="${appState.activityProfile.napStart}" /></label>
          <label><span>结束</span><input type="time" data-schedule="napEnd" value="${appState.activityProfile.napEnd}" /></label>
        </div>
        <div class="schedule-pair" role="group" aria-label="傍晚活跃时间">
          <span><strong>最活跃时段</strong><small>散步、玩耍或互动较多</small></span>
          <label><span>开始</span><input type="time" data-schedule="activeStart" value="${appState.activityProfile.activeStart}" /></label>
          <label><span>结束</span><input type="time" data-schedule="activeEnd" value="${appState.activityProfile.activeEnd}" /></label>
        </div>
        ${scheduleField("sleepTime", "进入长时间睡眠", "夜间安静状态开始")}
      </div>
    </section>

    <aside class="questionnaire-note"><span aria-hidden="true">i</span><p><strong>这些信息会怎么使用？</strong> 系统会据此安排空闲、活跃和睡眠状态，并控制动作重复频率，减少机械感。</p></aside>
    <button class="primary-button accent questionnaire-submit" type="button" data-action="save-activity-questionnaire">保存问卷并开始生成</button>`, null, "questionnaire-screen"),

  postures: () => {
    const coreCount = corePostureCount();
    return screen(`${topbar("日常姿态素材", "素材 2/4 · 记录它平时最自然的样子", "appearanceSound")}<div class="hero-card posture-intro"><strong>这些素材会如何使用</strong><p>系统会参考身体比例、四肢位置、移动节奏和休息习惯，调整模型的默认姿势，并匹配更接近的站、趴、睡、走、跑与跳动作。</p>${progress(Math.round(coreCount / 6 * 100), `${coreCount}/6 个核心姿态`, coreCount === 6 ? "可以继续上传" : "还需补充")}</div><div class="section-heading"><h2>Core Poses</h2><span>建议照片 + 3–10 秒视频</span></div><div class="posture-list">${postureCatalog.slice(0, 6).map(postureCard).join("")}</div><div class="section-heading"><h2>Extra Poses</h2><span>可选 · 一个上传槽</span></div>${extraPoseUploadBanner()}<div class="posture-note"><strong>拍摄提示</strong><p>保持镜头稳定，让宠物完整入镜。走、跑、跳建议从侧面拍摄完整过程；睡觉姿态可以直接使用相册里的自然照片。</p></div><button class="primary-button accent" type="button" data-route="upload">保存并继续：互动素材</button>`, null, "postures-screen");
  },

  studio: () => {
    const materialReady = mediaUploadCount() === 5 && corePostureCount() === 6 && appState.interactionUploaded && appState.activityQuestionnaireCompleted;
    const progressValue = appState.published ? 100 : appState.modelSelected ? 52 : materialReady ? 28 : 12;
    return screen(`${topbar("数字宠物工作室", "创建主轴 · 素材、模型、动作与发布", "profile")}<div class="hero-card studio-overview"><div class="studio-status-line"><span><small>当前阶段</small><strong>${materialReady ? "模型生成" : "素材体检与档案"}</strong></span>${badge(appState.published ? "已发布" : "制作中", "accent")}</div>${progress(progressValue, `整体完成度 ${progressValue}%`, materialReady ? "下一步：模型生成" : "先补齐素材与问卷")}<p>所有数字形象制作任务都从这里进入，完成后再前往宠物智能体配置互动。</p></div><div class="section-heading"><h2>制作主轴</h2><span>按顺序完成</span></div><ol class="step-list studio-axis"><li class="step-item ${materialReady ? "complete" : "current"}"><span class="step-index">${materialReady ? "✓" : "1"}</span><button class="list-row" data-route="materials"><span class="row-copy"><strong>素材体检与生活习惯</strong><small>外观声音 ${mediaUploadCount()}/5 · 核心姿态 ${corePostureCount()}/6 · 问卷 ${appState.activityQuestionnaireCompleted ? "已完成" : "待填写"}</small></span><span>›</span></button></li><li class="step-item ${appState.modelSelected ? "complete" : ""}"><span class="step-index">2</span><button class="list-row" data-route="model"><span class="row-copy"><strong>模型生成</strong><small>${appState.modelSelected ? "已选择模型方案 B" : "根据素材生成候选模型"}</small></span><span>›</span></button></li><li class="step-item"><span class="step-index">3</span><button class="list-row" data-route="rig"><span class="row-copy"><strong>自动绑骨</strong><small>检查走、跑、跳、坐、趴和睡眠姿态</small></span><span>›</span></button></li><li class="step-item"><span class="step-index">4</span><button class="list-row" data-route="behavior"><span class="row-copy"><strong>行为与动作匹配</strong><small>结合视频与问卷生成日常节奏</small></span><span>›</span></button></li><li class="step-item"><span class="step-index">5</span><button class="list-row" data-route="preview"><span class="row-copy"><strong>整体预览</strong><small>检查外观、动作、姿态和声音</small></span><span>›</span></button></li><li class="step-item ${appState.published ? "complete" : ""}"><span class="step-index">${appState.published ? "✓" : "6"}</span><button class="list-row" data-route="publish"><span class="row-copy"><strong>发布数字形象</strong><small>${appState.published ? "豆豆 v1.0 已发布" : "发布后进入智能体设置"}</small></span><span>›</span></button></li></ol><button class="primary-button accent" type="button" data-route="${materialReady ? "model" : "materials"}">${materialReady ? "继续模型生成" : "进入素材体检与档案"}</button>`, null, "studio-main-screen");
  },

  appearance: () => screen(`${topbar("外观档案", "确认系统从照片中整理的特征", "studio")}<div class="hero-card">${petStage("外观转台预览")}<div class="button-row">${badge("中等偏瘦")}${badge("金色短毛")}${badge("垂耳")}</div></div><div class="section-heading"><h2>可编辑特征</h2></div><div class="list-card">${listRow("appearance", "毛色与花纹", "金色 · 胸口浅色", "毛")}${listRow("appearance", "耳朵", "自然下垂", "耳")}${listRow("appearance", "尾巴", "长尾 · 微微上扬", "尾")}${listRow("appearance", "体型", "中型 · 偏瘦", "体")}</div><div style="height:14px"></div><button class="primary-button" type="button" data-action="save">确认外观档案</button>`, null),

  model: () => screen(`${topbar("模型生成", "选择最像豆豆的一版", "studio")}<div class="card-grid"><button class="card" data-action="select-model">${petStage("方案 A")}<strong>方案 A</strong><small>脸型更圆</small></button><button class="card" data-action="select-model">${petStage("方案 B")}<strong>方案 B</strong><small>体型更接近</small></button></div><div class="section-heading"><h2>需要调整的位置</h2></div><div class="button-row"><button class="secondary-button" data-action="toast" data-message="已标记脸部">脸部</button><button class="secondary-button" data-action="toast" data-message="已标记耳朵">耳朵</button><button class="secondary-button" data-action="toast" data-message="已标记尾巴">尾巴</button></div><div style="height:14px"></div><button class="primary-button" data-action="select-model">确认所选模型</button>`, null),

  rig: () => screen(`${topbar("自动绑骨", "通过测试动作检查是否自然", "studio")}<div class="wireframe-stage">${petStage("测试动作：走路")}<div class="button-row"><button class="secondary-button" data-action="toast" data-message="切换到上一个测试动作">← 上一个</button><button class="secondary-button" data-action="toast" data-message="切换到下一个测试动作">下一个 →</button></div></div><div class="section-heading"><h2>这段动作看起来自然吗？</h2></div><div class="list-card">${listRow("studio", "动作正常", "确认后继续动作匹配", "✓")}${listRow("support", "某个部位不自然", "前腿、后腿、头、耳朵或尾巴", "!")}${listRow("support", "整体不自然", "提交人工复核", "×")}</div>`, null),

  behavior: () => screen(`${topbar("行为与动作匹配", "主人呼名 · 待确认", "studio")}<div class="wireframe-stage">${petStage("关键帧与动作序列预览")}<div class="button-row">${badge("抬头")}${badge("转向主人")}${badge("短距离靠近")}</div></div><div class="section-heading"><h2>系统识别结果</h2><span>置信度 87%</span></div><div class="hero-card"><h2>它先抬头看向你</h2><p>约 0.8 秒后站起，随后向拍摄者靠近。候选动作已匹配到标准狗骨架。</p><div class="button-row"><button class="primary-button accent" data-action="confirm-behavior">符合</button><button class="secondary-button" data-action="toast" data-message="已进入修改模式">修改</button><button class="secondary-button" data-action="toast" data-message="已标记为看不出来">看不出来</button></div></div>`, null),

  preview: () => screen(`${topbar("整体预览", "检查互动与日常状态", "studio")}<div class="wireframe-stage">${petStage("豆豆 · 实时预览")}<div class="trigger-grid"><button class="trigger-button" data-action="simulate" data-message="豆豆听到名字，抬头看向你">呼叫名字</button><button class="trigger-button" data-action="simulate" data-message="豆豆执行指令：坐下">特殊指令</button><button class="trigger-button" data-action="simulate" data-message="豆豆注意到你靠近">主人靠近</button></div></div><div class="section-heading"><h2>检查项目</h2></div><div class="list-card">${listRow("preview", "动作与等待时间", "3 个互动场景已通过", "动", "✓")}${listRow("postures", "日常姿态", "站立、趴下与睡觉已融入预览", "姿", "✓")}${listRow("preview", "声音", "使用豆豆的声音素材 01", "声", "✓")}${listRow("agentHabits", "自主习惯", "夜间安静模式待确认", "习", "!")}</div><div style="height:14px"></div><button class="primary-button" data-route="publish">预览满意，准备发布</button>`, null),

  publish: () => screen(`${topbar("发布数字形象", "生成 Web 与 PetBox 运行版本", "studio")}<div class="hero-card ${appState.published ? "accent" : ""}">${appState.published ? `<h2>豆豆 v1.0 已发布</h2><p>模型、动作和声音已保存。下一步设置豆豆如何回应主人。</p>` : `<h2>发布前确认</h2><p>外观模型 v3 · 标准狗骨架 v1 · 互动反应 3 项 · 自主习惯 5 项。</p>`}<div class="list-card">${listRow("preview", "Web 预览版本", "准备完成", "W", "✓")}${listRow("agent", "宠物智能体版本", "v0.9 · 等待发布", "A", "›")}${listRow("sync", "PetBox 运行包", appState.deviceBound ? "设备已绑定" : "尚未绑定设备", "P", "›")}</div></div><div style="height:14px"></div><button class="primary-button accent" data-action="publish">${appState.published ? "继续设置互动" : "确认发布 v1.0"}</button>`, null),

  agent: () => screen(`${topbar("宠物智能体", "步骤 5/6 · 设置如何理解和回应你", "publish")}<div class="hero-card accent"><div style="display:flex;justify-content:space-between">${badge("PetAgent v0.9", "dark")}${badge("草稿")}</div><h2 style="margin-top:14px">今天状态：观察</h2><p>已学会呼名、1 个特殊指令和主人靠近反应。</p><button class="primary-button" data-route="agentTest">测试它的反应</button></div><div class="section-heading"><h2>行为设置</h2></div><div class="list-card">${listRow("agentOwner", "主人互动", "呼名、特殊指令、靠近与触摸", "互")}${listRow("agentHabits", "日常习惯", "睡眠、活动和无人互动行为", "习")}${listRow("agentStyle", "表现风格", "活跃程度、反应速度和发声", "风")}${listRow("agentMemory", "记忆与隐私", "已确认反应、记录和传感器权限", "忆")}${listRow("agentTest", "测试与发布", "模拟事件并发布新版本", "测")}</div>`, null),

  agentOwner: () => screen(`${topbar("主人互动", "为每种事件配置豆豆的回应", "agent")}<div class="list-card">${listRow("behavior", "呼叫“豆豆”", "抬头 → 转向 → 靠近 · 已启用", "名")}${listRow("behavior", "指令“坐下”", "注视 → 坐下 · 已启用", "令")}${listRow("behavior", "主人靠近", "转头观察 → 摇尾 · 已启用", "近")}${listRow("behavior", "触摸头部", "轻微抬头 · 需要设备", "触")}</div><div class="section-heading"><h2>通用设置</h2></div><div class="form-card"><div class="field"><label>反应速度</label><input type="range" min="0" max="100" value="68" /><div class="range-labels"><span>慢热</span><span>迅速回应</span></div></div><div class="field"><label>重复互动冷却</label><select><option>8 秒</option><option>15 秒</option><option>30 秒</option></select></div></div><div style="height:14px"></div><button class="primary-button" data-action="save">保存主人互动</button>`, null),

  agentHabits: () => screen(`${topbar("日常习惯", "来源：主人问卷、姿态素材与确认记录", "agent")}<div class="form-card"><div class="field"><label>通常睡觉时间</label><input type="time" value="${appState.activityProfile.sleepTime}" /></div><div class="field"><label>通常醒来时间</label><input type="time" value="${appState.activityProfile.wakeTime}" /></div><div class="field"><label>最常见睡姿</label><select><option>蜷睡 · 使用已上传姿态</option><option>侧睡</option><option>趴睡</option></select></div><div class="field"><label>最活跃时段</label><select><option>${appState.activityProfile.activeStart}–${appState.activityProfile.activeEnd}</option><option>上午</option><option>中午</option></select></div><div class="field"><label>无人互动时</label><select><option>趴下观察，偶尔换姿势</option><option>保持站立并观察</option><option>缓慢走动</option><option>保持休息</option></select></div><div class="field"><label>夜间模式</label><select><option>安静，不主动发声</option><option>保持正常</option></select></div></div><div style="height:14px"></div><button class="secondary-button" style="width:100%;margin-bottom:10px" data-route="activityQuestionnaire">重新填写动作频率与作息</button><button class="primary-button" data-action="save">保存习惯</button>`, null),

  agentStyle: () => screen(`${topbar("表现风格", "只影响公共动作的概率与速度", "agent")}<div class="form-card">${[["活跃程度",35,"安静","活跃"],["回应速度",70,"慢热","迅速"],["靠近倾向",62,"独处","喜欢靠近"],["动作幅度",48,"克制","明显"],["发声频率",28,"较少","经常"]].map(([label,value,left,right]) => `<div class="field"><label>${label}</label><input type="range" min="0" max="100" value="${value}" /><div class="range-labels"><span>${left}</span><span>${right}</span></div></div>`).join("")}</div><div style="height:14px"></div><button class="primary-button" data-action="save">保存表现风格</button>`, null),

  agentMemory: () => screen(`${topbar("记忆与隐私", "查看、修改或删除保存的数据", "agent")}<div class="section-heading"><h2>长期确认记忆</h2><span>3 条</span></div><div class="list-card">${listRow("agentOwner", "呼名后通常会靠近", "来自 3 段视频 · 主人已确认", "1")}${listRow("agentHabits", "晚上十点半后进入休息", "来自习惯问卷", "2")}${listRow("agentOwner", "不使用连续高频叫声", "主人主动设置", "3")}</div><div class="section-heading"><h2>数据权限</h2></div><div class="list-card">${listRow("privacy", "云端互动记录", "已开启 · 保留 30 天", "云")}${listRow("privacy", "PetBox 麦克风", "只在唤醒后处理", "麦")}${listRow("privacy", "距离与触摸传感器", "已允许", "感")}</div><div style="height:14px"></div><button class="ghost-button" style="width:100%;color:var(--danger)" data-action="toast" data-message="短期互动记忆已清除">清除短期记忆</button>`, null),

  agentTest: () => screen(`${topbar("测试与发布", "模拟事件，检查智能体的动作计划", "agent")}<div class="wireframe-stage">${petStage("智能体测试场景")}<div class="trigger-grid"><button class="trigger-button" data-action="simulate" data-message="事件：主人呼名 → 播放回应动作">呼名</button><button class="trigger-button" data-action="simulate" data-message="事件：主人靠近 → 进入观察状态">靠近</button><button class="trigger-button" data-action="simulate" data-message="事件：睡眠时间 → 进入休息状态">睡眠</button><button class="trigger-button" data-action="simulate" data-message="事件：连续呼叫 → 冷却中">连续呼叫</button><button class="trigger-button" data-action="simulate" data-message="事件：设备离线 → 使用安全状态">设备离线</button><button class="trigger-button" data-action="simulate" data-message="事件：坐下 → 执行动作序列">指令</button></div></div><div class="section-heading"><h2>最近一次计划</h2></div><div class="hero-card"><p class="eyebrow">ACTION PLAN</p><strong>notice → head_raise → turn_to_owner</strong><p style="margin:7px 0 0">等待 0.8 秒 · 播放豆豆声音 01 · 冷却 8 秒</p></div><div style="height:14px"></div><button class="primary-button accent" data-action="publish-agent">发布 PetAgent v1.0</button>`, null),

  interact: () => screen(`${topbar("数字宠物房间", "步骤 6/6 · 测试最终互动效果", "agentTest")}<div class="wireframe-stage">${petStage("豆豆 · 空闲观察")}<div class="trigger-grid"><button class="trigger-button" data-action="simulate" data-message="豆豆听到名字，抬头看向你">呼叫名字</button><button class="trigger-button" data-action="simulate" data-message="豆豆执行了“坐下”">说“坐下”</button><button class="trigger-button" data-action="simulate" data-message="豆豆注意到你靠近">模拟靠近</button></div></div><div class="section-heading"><h2>更多互动</h2></div><div class="card-grid">${routeButton("simulator", "互动模拟器", "测试全部输入事件", "测")}${routeButton("habits", "自主习惯", "查看日常行为模式", "习")}${routeButton("actions", "动作收藏", "选择常用公共动作", "动")}${routeButton("history", "互动记录", "回看最近的回应", "记")}</div><div style="height:14px"></div><button class="primary-button accent" type="button" data-route="${appState.selectedPlan === "complete" ? "shop" : "home"}">${appState.selectedPlan === "complete" ? "下一步：选择 PetBox" : "完成创建并返回首页"}</button>`, "home"),

  simulator: () => screen(`${topbar("互动模拟器", "选择事件，查看智能体如何处理", "interact")}<div class="wireframe-stage">${petStage("事件模拟预览")}</div><div class="section-heading"><h2>主人事件</h2></div><div class="trigger-grid"><button class="trigger-button" data-action="simulate" data-message="owner.name_call → respond_to_name">呼名</button><button class="trigger-button" data-action="simulate" data-message="owner.command → command_sit">指令</button><button class="trigger-button" data-action="simulate" data-message="owner.approach → observe_owner">靠近</button><button class="trigger-button" data-action="simulate" data-message="owner.leave → return_idle">离开</button><button class="trigger-button" data-action="simulate" data-message="owner.touch_head → lift_head">摸头</button><button class="trigger-button" data-action="simulate" data-message="system.idle → autonomous_action">无互动</button></div>`, null),

  habits: () => screen(`${topbar("自主习惯", "无人互动时，豆豆也会自然变化", "interact")}<div class="list-card">${listRow("agentHabits", `${appState.activityProfile.wakeTime} · 醒来伸展`, "每天 · 低幅度", "晨")}${listRow("agentHabits", `${appState.activityProfile.napStart}–${appState.activityProfile.napEnd} · 午间休息`, "减少主动动作", "昼")}${listRow("agentHabits", `${appState.activityProfile.activeStart}–${appState.activityProfile.activeEnd} · 活跃时段`, "走动与玩耍增加", "夕")}${listRow("agentHabits", `${appState.activityProfile.sleepTime} · 进入睡眠`, "夜间安静模式", "夜")}</div><div class="section-heading"><h2>自然变化原则</h2></div><div class="hero-card"><p>系统会在同类动作中轮换，并控制频率与冷却，减少重复播放造成的机械感。</p><button class="secondary-button" data-route="agentHabits">编辑习惯时间</button></div>`, null),

  actions: () => screen(`${topbar("动作收藏", "从公共动作库中选择豆豆可以使用的动作", "interact")}<div class="card-grid">${["坐下","趴下","抬头","转头","摇尾","伸展","慢走","理毛"].map((name, i) => `<button class="card" data-action="toggle-action">${icon(i + 1)}<strong>${name}</strong><small>${i < 5 ? "已启用" : "点击加入"}</small></button>`).join("")}</div>`, null),

  history: () => screen(`${topbar("互动记录", "最近 7 天的主人事件与回应", "interact")}<div class="list-card">${listRow("history", "你呼叫了“豆豆”", "今天 20:06 · 抬头、转向、靠近", "名")}${listRow("history", "检测到主人靠近", "今天 19:48 · 转头观察、摇尾", "近")}${listRow("history", "你说“坐下”", "昨天 18:20 · 注视、坐下", "令")}${listRow("history", "进入休息时间", "昨天 22:31 · 趴下、闭眼", "夜")}</div>`, null),

  devices: () => screen(`${topbar("设备概览", appState.deviceBound ? "客厅 PetBox · 在线" : "将数字宠物带到 PetBox 中", "home")}<div class="hero-card ${appState.deviceBound ? "accent" : ""}"><div class="pet-stage"><div style="width:140px;height:110px;border:2px solid var(--ink);display:grid;place-items:center"><strong>PetBox</strong></div></div><h2>${appState.deviceBound ? "设备已连接" : "让豆豆在身边回应你"}</h2><p>${appState.deviceBound ? "当前已同步数字宠物 v1.0，网络和传感器正常。" : "透明反射显示、声音、距离与触摸感应，让数字宠物在盒子中陪伴你。"}</p><button class="primary-button" data-route="${appState.deviceBound ? "control" : "shop"}">${appState.deviceBound ? "控制设备" : "了解与购买 PetBox"}</button></div><div class="section-heading"><h2>设备功能</h2></div><div class="list-card">${listRow("bind", "绑定与启用", appState.deviceBound ? "客厅 PetBox 已绑定" : "扫码绑定新设备", "绑")}${listRow("sync", "同步数字宠物", appState.published ? "豆豆 v1.0 可同步" : "需要先发布数字形象", "同")}${listRow("control", "设备控制", "亮度、音量、画面与传感器", "控")}${listRow("diagnostics", "设备诊断", "网络、更新与售后", "诊")}</div>`, "home"),

  shop: () => screen(`${topbar("PetBox", "完整服务 · 选择投影盒", "interact")}<div class="hero-card">${petStage("PetBox 产品示意")}<h2>PetBox One</h2><p>适合桌面和床头使用，支持透明反射显示、扬声器、距离感应和顶部触摸。</p><div style="display:flex;justify-content:space-between;align-items:end"><strong style="font-size:24px">¥ 1,299</strong>${badge("概念样机")}</div></div><div class="section-heading"><h2>主要能力</h2></div><div class="list-card">${listRow("deviceDetail", "互动投影", "实时播放数字宠物模型与动作", "影")}${listRow("deviceDetail", "感知主人", "呼名、靠近和触摸", "感")}${listRow("deviceDetail", "隐私控制", "麦克风和传感器可单独关闭", "隐")}</div><div style="height:14px"></div><button class="primary-button accent" data-route="deviceDetail">查看商品详情</button>`, null),

  deviceDetail: () => screen(`${topbar("商品详情", "PetBox One", "shop")}<div class="hero-card">${petStage("设备尺寸与投影区域")}<h2>选择配置</h2><div class="form-card"><div class="field"><label>机身颜色</label><select><option>雾白</option><option>深灰</option></select></div><div class="field"><label>电源配件</label><select><option>标准电源</option><option>标准电源 + 移动底座</option></select></div></div></div><div style="height:14px"></div><button class="primary-button accent" data-action="order">加入订单 · ¥ 1,299</button>`, null),

  bind: () => screen(`${topbar("绑定 PetBox", "扫描设备底部二维码", "deviceDetail")}<div class="upload-box"><div style="width:170px;height:170px;display:grid;place-items:center;margin:0 auto 16px;border:2px dashed var(--ink);background:#eef1f1;font-weight:800">相机扫描区域</div><h2>将二维码放入框内</h2><p>原型中点击按钮模拟扫描成功。</p><button class="primary-button" data-action="bind">模拟扫码绑定</button></div>`, null),

  network: () => screen(`${topbar("网络配置", "为客厅 PetBox 连接 Wi-Fi", "bind")}<div class="form-card"><div class="field"><label>Wi-Fi</label><select><option>MyHome_5G</option><option>MyHome_2.4G</option></select></div><div class="field"><label>密码</label><input type="password" value="12345678" /></div></div><div style="height:14px"></div><button class="primary-button accent" data-action="network">连接网络</button>`, null),

  sync: () => screen(`${topbar("同步数字宠物", "选择要发送到 PetBox 的版本", "network")}<div class="hero-card">${petStage("豆豆 v1.0")}<div style="display:flex;justify-content:space-between"><div><strong>豆豆 v1.0</strong><p style="margin:4px 0 0">模型 v3 · PetAgent v1.0</p></div>${badge(appState.published ? "可同步" : "未发布", appState.published ? "accent" : "")}</div></div><div class="section-heading"><h2>同步内容</h2></div><div class="list-card">${listRow("sync", "模型与纹理", "38 MB", "模", "✓")}${listRow("sync", "动作与声音", "25 个动作 · 3 段声音", "动", "✓")}${listRow("sync", "智能体配置", "呼名、指令、靠近和习惯", "脑", "✓")}</div><div style="height:14px"></div><button class="primary-button accent" data-action="sync">开始同步到 PetBox</button>`, null),

  control: () => screen(`${topbar("设备控制", appState.deviceBound ? "客厅 PetBox · 在线" : "演示模式 · 尚未绑定", "sync")}<div class="form-card"><div class="field"><label>投影亮度</label><input type="range" min="0" max="100" value="72" /><div class="range-labels"><span>暗</span><span>亮</span></div></div><div class="field"><label>音量</label><input type="range" min="0" max="100" value="38" /><div class="range-labels"><span>静音</span><span>响亮</span></div></div><div class="field"><label>画面方向</label><select><option>正向</option><option>水平翻转</option></select></div><div class="field"><label>夜间模式</label><select><option>22:30 自动开启</option><option>关闭</option></select></div></div><div class="section-heading"><h2>传感器</h2></div><div class="list-card">${listRow("privacy", "麦克风", "仅在本地唤醒后处理", "麦", "开")}${listRow("privacy", "距离传感器", "检测主人靠近", "距", "开")}${listRow("privacy", "顶部触摸", "触发摸头回应", "触", "开")}</div><div style="height:14px"></div><button class="primary-button" data-action="save">保存设备设置</button>`, null),

  diagnostics: () => screen(`${topbar("设备诊断", "检查连接、版本和传感器", "control")}<div class="list-card">${listRow("diagnostics", "网络连接", "延迟 28 ms", "网", "正常")}${listRow("diagnostics", "运行版本", "PetBox Runtime 0.8.1", "版", "最新")}${listRow("diagnostics", "麦克风", "唤醒测试通过", "麦", "正常")}${listRow("diagnostics", "距离与触摸", "传感器自检通过", "感", "正常")}</div><div style="height:14px"></div><button class="secondary-button" style="width:100%" data-action="toast" data-message="已完成设备自检">重新运行自检</button><div style="height:10px"></div><button class="ghost-button" style="width:100%" data-route="support">联系售后</button>`, null),

  me: () => screen(myPetContent(), "me", "my-pet-screen"),

  account: () => screen(`${topbar("账号与家庭", "管理个人资料和共享成员", "me")}<div class="list-card">${listRow("account", "个人资料", "豆豆的主人 · 138****0000", "我")}${listRow("account", "家庭成员", "1 位成员可以查看和互动", "家")}</div><div class="section-heading"><h2>家庭共享</h2></div><div class="empty-state"><strong>邀请家人一起陪伴</strong><p>家人可以查看豆豆、使用 App 互动，并根据权限控制 PetBox。</p><button class="secondary-button" data-action="toast" data-message="邀请链接已复制">复制邀请链接</button></div>`, null),

  orders: () => screen(`${topbar("订单与物流", "设备、配件和售后订单", "me")}<div class="list-card">${listRow("deviceDetail", "PetBox One · 概念订单", "待确认 · ¥1,299", "盒")}</div><div class="section-heading"><h2>订单状态</h2></div><div class="step-list"><div class="step-item complete"><span class="step-index">✓</span><div class="step-copy"><strong>提交订单</strong><small>原型数据</small></div></div><div class="step-item current"><span class="step-index">2</span><div class="step-copy"><strong>等待确认</strong><small>此 Demo 不进行真实支付</small></div></div><div class="step-item"><span class="step-index">3</span><div class="step-copy"><strong>发货与物流</strong><small>等待订单确认</small></div></div></div>`, null),

  support: () => screen(`${topbar("客服与售后", "选择需要帮助的内容", "me")}<div class="card-grid">${routeButton("support", "制作问题", "模型、绑骨、动作或发布", "制")}${routeButton("support", "设备问题", "绑定、网络或传感器", "设")}${routeButton("support", "订单问题", "购买、物流与退换", "单")}${routeButton("support", "数据问题", "授权、导出或删除", "数")}</div><div class="section-heading"><h2>最近工单</h2></div><div class="empty-state"><strong>暂无处理中工单</strong><p>创建问题后，可以在这里查看回复与处理进度。</p><button class="secondary-button" data-action="toast" data-message="已创建演示工单">创建演示工单</button></div>`, null),

  privacy: () => screen(`${topbar("通知与隐私", "管理应用、云端和设备权限", "me")}<div class="section-heading"><h2>通知</h2></div><div class="list-card">${listRow("privacy", "制作进度通知", "完成、失败或需要选择时提醒", "制", "开")}${listRow("privacy", "设备状态通知", "离线、更新和故障提醒", "设", "开")}${listRow("privacy", "互动摘要", "每天一次", "互", "开")}</div><div class="section-heading"><h2>数据</h2></div><div class="list-card">${listRow("agentMemory", "宠物记忆与互动记录", "查看与删除已保存内容", "忆")}${listRow("privacy", "下载我的数据", "素材、问卷和确认记录", "下")}${listRow("privacy", "删除宠物或账号", "需要再次验证身份", "删")}</div>`, null),
};

function render() {
  const name = renderers[currentRoute()] ? currentRoute() : "home";
  document.getElementById("app").innerHTML = renderers[name]();
  document.getElementById("app").scrollTop = 0;
  document.getElementById("current-page").textContent = routeMeta[name]?.[1] || name;
  document.getElementById("current-route").textContent = routePath(name);
  renderRouteList(name);
  document.title = `${routeMeta[name]?.[1] || "MyPet"} · MyPet 原型`;
}

function renderRouteList(active) {
  const groups = Object.entries(routeMeta).reduce((result, [key, [group, label]]) => {
    (result[group] ||= []).push([key, label]);
    return result;
  }, {});
  document.getElementById("route-list").innerHTML = Object.entries(groups).map(([group, routes]) => `<section class="route-group"><h3>${group}</h3><div class="route-links">${routes.map(([key, label]) => `<button type="button" class="route-link ${key === active ? "active" : ""}" data-route="${key}">${label}</button>`).join("")}</div></section>`).join("");
}

let toastTimer;
function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 1800);
}

function persist() {
  localStorage.setItem("mypet-upload-count", String(appState.uploadCount));
  localStorage.setItem("mypet-appearance-uploads", appState.appearanceUploads.join(","));
  localStorage.setItem("mypet-sound-uploaded", String(appState.soundUploaded));
  localStorage.setItem("mypet-posture-uploads", appState.postureUploads.join(","));
  localStorage.setItem("mypet-interaction-uploaded", String(appState.interactionUploaded));
  localStorage.setItem("mypet-activity-questionnaire-completed", String(appState.activityQuestionnaireCompleted));
  localStorage.setItem("mypet-activity-profile", JSON.stringify(appState.activityProfile));
  localStorage.setItem("mypet-model-selected", String(appState.modelSelected));
  localStorage.setItem("mypet-published", String(appState.published));
  localStorage.setItem("mypet-device-bound", String(appState.deviceBound));
  localStorage.setItem("mypet-selected-plan", appState.selectedPlan);
  localStorage.setItem("mypet-pet-mode", appState.petMode);
}

document.addEventListener("click", (event) => {
  const routeTarget = event.target.closest("[data-route]");
  if (routeTarget) { go(routeTarget.dataset.route); return; }
  const actionTarget = event.target.closest("[data-action]");
  if (!actionTarget) return;
  const action = actionTarget.dataset.action;
  if (action === "toggle-debug") {
    const panel = document.getElementById("debug-panel");
    panel.hidden = !panel.hidden;
    actionTarget.textContent = panel.hidden ? "显示调试面板" : "隐藏调试面板";
  } else if (action === "back") {
    history.back();
  } else if (action === "reset") {
    localStorage.removeItem("mypet-upload-count");
    localStorage.removeItem("mypet-appearance-uploads");
    localStorage.removeItem("mypet-sound-uploaded");
    localStorage.removeItem("mypet-posture-uploads");
    localStorage.removeItem("mypet-interaction-uploaded");
    localStorage.removeItem("mypet-activity-questionnaire-completed");
    localStorage.removeItem("mypet-activity-profile");
    localStorage.removeItem("mypet-model-selected");
    localStorage.removeItem("mypet-published");
    localStorage.removeItem("mypet-device-bound");
    localStorage.removeItem("mypet-selected-plan");
    localStorage.removeItem("mypet-pet-mode");
    Object.assign(appState, { uploadCount: 6, appearanceUploads: [], soundUploaded: false, postureUploads: [], interactionUploaded: false, activityQuestionnaireCompleted: false, activityProfile: { ...defaultActivityProfile, frequencies: { ...defaultActivityProfile.frequencies } }, modelSelected: false, published: false, deviceBound: false, selectedPlan: "", petMode: "regular", petMessage: "Hi! Tap my head or call my name." });
    showToast("原型状态已重置");
    go("home");
    render();
  } else if (action === "choose-plan") {
    appState.selectedPlan = actionTarget.dataset.plan === "complete" ? "complete" : "digital";
    persist();
    showToast(appState.selectedPlan === "complete" ? "已选择完整陪伴服务" : "已选择数字互动形象");
    setTimeout(() => go("profile"), 350);
  } else if (action === "save-profile") {
    showToast("宠物资料已保存");
    setTimeout(() => go("studio"), 350);
  } else if (action === "select-interaction-video") {
    appState.uploadCount = Math.min(10, appState.uploadCount + 1);
    appState.interactionUploaded = true;
    persist();
    showToast("互动视频已上传并标记呼名时刻");
    render();
  } else if (action === "complete-materials") {
    if (!appState.interactionUploaded) {
      appState.uploadCount = Math.min(10, appState.uploadCount + 1);
      appState.interactionUploaded = true;
      persist();
      showToast("互动视频已模拟上传");
    }
    setTimeout(() => go("activityQuestionnaire"), 350);
  } else if (action === "save-activity-questionnaire") {
    const questionnaire = actionTarget.closest(".questionnaire-screen");
    const frequencies = { ...appState.activityProfile.frequencies };
    questionnaire?.querySelectorAll("[data-frequency]").forEach((field) => { frequencies[field.dataset.frequency] = field.value; });
    const schedule = {};
    questionnaire?.querySelectorAll("[data-schedule]").forEach((field) => { schedule[field.dataset.schedule] = field.value; });
    appState.activityProfile = { ...appState.activityProfile, ...schedule, frequencies };
    appState.activityQuestionnaireCompleted = true;
    persist();
    showToast("生活习惯问卷已保存，开始生成豆豆的活动节奏");
    setTimeout(() => go("studio"), 500);
  } else if (action === "upload-appearance") {
    const appearanceId = actionTarget.dataset.appearance;
    const appearanceName = actionTarget.dataset.appearanceName;
    appState.mediaIssue = "passed";
    appState.uploadingAppearanceId = appearanceId;
    render();
    setTimeout(() => {
      appState.uploadingAppearanceId = "";
      if (!appState.appearanceUploads.includes(appearanceId)) appState.appearanceUploads.push(appearanceId);
      persist();
      showToast(`“${appearanceName}”已上传并通过模拟检查`);
      render();
    }, 700);
  } else if (action === "remove-appearance") {
    appState.appearanceUploads = appState.appearanceUploads.filter((id) => id !== actionTarget.dataset.appearance);
    appState.mediaIssue = "passed";
    persist();
    showToast("已删除该素材，草稿已自动保存");
    render();
  } else if (action === "media-issue") {
    appState.mediaIssue = actionTarget.dataset.issue || "passed";
    render();
  } else if (action === "upload-sound") {
    appState.soundUploaded = true;
    persist();
    showToast("已添加 12 秒声音样本");
    render();
  } else if (action === "record-sound") {
    appState.soundUploaded = true;
    persist();
    showToast("模拟录音完成：声音样本 01");
    render();
  } else if (action === "save-media") {
    persist();
    showToast(completedMediaMessage());
    setTimeout(() => go("postures"), 450);
  } else if (action === "upload-posture") {
    const postureId = actionTarget.dataset.posture;
    const postureName = actionTarget.dataset.postureName;
    if (!appState.postureUploads.includes(postureId)) appState.postureUploads.push(postureId);
    persist();
    showToast(`已添加“${postureName}”姿态素材`);
    render();
  } else if (action === "select-model") {
    appState.modelSelected = true;
    persist();
    showToast("已选择模型方案 B");
    setTimeout(() => go("studio"), 500);
  } else if (action === "confirm-behavior") {
    showToast("已确认：这个反应符合豆豆");
    setTimeout(() => go("studio"), 500);
  } else if (action === "publish") {
    appState.published = true;
    persist();
    showToast("豆豆 v1.0 发布成功，继续设置互动");
    setTimeout(() => go("agent"), 450);
  } else if (action === "bind") {
    appState.deviceBound = true;
    persist();
    showToast("已识别 PetBox：PBX-DEMO-001");
    setTimeout(() => go("network"), 500);
  } else if (action === "network") {
    showToast("Wi-Fi 连接成功");
    setTimeout(() => go("sync"), 500);
  } else if (action === "sync") {
    showToast(appState.published ? "同步完成，豆豆已进入 PetBox" : "请先发布数字形象");
    if (appState.published) setTimeout(() => go("control"), 450);
  } else if (action === "order") {
    showToast("概念订单已创建，不会产生真实支付");
    setTimeout(() => go("bind"), 450);
  } else if (action === "save") {
    showToast("设置已保存");
  } else if (action === "pet-mode") {
    appState.petMode = actionTarget.dataset.mode === "preview" ? "preview" : "regular";
    persist();
    render();
  } else if (action === "pet-touch") {
    appState.petMessage = "I felt that! I’ll lean a little closer.";
    render();
    showToast("豆豆轻轻靠近了你");
  } else if (action === "pet-response") {
    appState.previewTrigger = actionTarget.dataset.trigger || "name";
    const responseByTrigger = { name: "I heard you! I’ll look up and come closer.", command: "I recognize that cue and respond the way you taught me.", approach: "I noticed you nearby. I’ll look up to greet you.", touch: "I felt that! I’ll lean a little closer." };
    appState.petMessage = responseByTrigger[appState.previewTrigger] || "I’m listening.";
    render();
    showToast("已预览豆豆的互动反馈");
  } else if (action === "open-pet-guide" || action === "open-petbox") {
    const modalId = action === "open-pet-guide" ? "pet-guide-modal" : "petbox-modal";
    const modal = document.getElementById(modalId);
    if (modal) {
      modal.hidden = false;
      document.getElementById("app").classList.add("modal-open");
      modal.querySelector(".pet-modal-close")?.focus();
    }
  } else if (action === "close-pet-modal") {
    const modal = actionTarget.closest(".pet-modal-backdrop");
    if (modal) modal.hidden = true;
    document.getElementById("app").classList.remove("modal-open");
  } else if (action === "connect-petbox") {
    appState.deviceBound = true;
    persist();
    showToast("PetBox 已连接，正在同步豆豆");
    setTimeout(() => render(), 450);
  } else if (action === "publish-agent") {
    showToast("PetAgent v1.0 已发布，进入互动测试");
    setTimeout(() => go("interact"), 450);
  } else if (action === "simulate") {
    showToast(actionTarget.dataset.message || "互动事件已触发");
  } else if (action === "toggle-action") {
    actionTarget.classList.toggle("selected");
    const small = actionTarget.querySelector("small");
    const enabled = small.textContent !== "已启用";
    small.textContent = enabled ? "已启用" : "点击加入";
    showToast(enabled ? "动作已加入豆豆的动作库" : "动作已停用");
  } else if (action === "toast") {
    showToast(actionTarget.dataset.message || "操作完成");
  }
});

window.addEventListener("hashchange", render);
window.addEventListener("DOMContentLoaded", () => {
  if (!window.location.hash) window.location.hash = routePath("home");
  render();
});





