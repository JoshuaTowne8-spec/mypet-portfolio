using System;
using System.Collections.Generic;
using System.Net;
using System.Net.Sockets;
using System.Text;
using UnityEngine;
using E = MyPetDemo.PetExperienceDemo.InteractionEvent;

namespace MyPetDemo
{
    // One semantic inbox for UI, hardware gateway, schedule and model candidates.
    public sealed class PetDecisionCoordinator : MonoBehaviour
    {
        private sealed class InputEvent
        {
            public E kind;
            public string source, id;
            public int priority;
            public float expires, received;
        }
        public PetRuntimeProfile profile;
        public bool previewTime;
        public float previewHour = 18f;
        [Min(.25f)] public float realtimeEventLifetime = 1.25f;
        [Range(1, 8)] public int maxRealtimePending = 4;
        public string LastDecision { get; private set; } = "等待互动";
        public int CurrentPriority { get; private set; } = 6;
        public int PendingCount => pending.Count;
        public float Hour => previewTime ? previewHour : (float)DateTime.Now.TimeOfDay.TotalHours;
        public CatTimeBlock TimeBlock => profile.At(Hour);
        private PetExperienceDemo experience;
        private PetEmotionModel emotion;
        private PetLocomotionController locomotion;
        private readonly List<InputEvent> pending = new List<InputEvent>();
        private readonly HashSet<string> ids = new HashSet<string>();
        private readonly Queue<string> idOrder = new Queue<string>();
        private float protectedUntil, lastExternalAt, nextBaseAt, nextContextAt;
        private E current;
        private double cancelBarrier;
        private InputEvent landingStop;
        private bool settings;
        private string saveStatus = "修改立即生效；保存后下次启动保留";
        private UdpClient contextSocket;

        private void Awake()
        {
            profile = PetRuntimeProfile.Load();
            experience = GetComponent<PetExperienceDemo>();
            emotion = GetComponent<PetEmotionModel>();
            locomotion = GetComponent<PetLocomotionController>();
            lastExternalAt = Time.unscaledTime;
            nextBaseAt = Time.unscaledTime + 4f;
            contextSocket = new UdpClient();
        }
        public static int Priority(E kind, string source = "")
        {
            if (kind == E.OpenPalm) return 0;
            if (source.StartsWith("自主") || source == "作息调度") return 5;
            if (source == "鼠标视线目标") return 4;
            switch (kind) {
                case E.Walk: case E.Run: case E.Jump: case E.Sleep: case E.Wake:
                case E.LieDown: case E.NaturalStand: case E.Eat: case E.Drink:
                case E.PointLeft: case E.PointRight:
                case E.SitObserve: case E.SitRelaxed: case E.LieAwake: case E.SideRest:
                case E.LieToSit: case E.SitToSleep: case E.SleepToLie:
                case E.WalkBack: case E.SlowCurveLeft: case E.SlowCurveRight:
                case E.WalkCurveLeft: case E.WalkCurveRight: case E.TrotLeft: case E.TrotRight:
                case E.RunLeft: case E.RunRight: case E.SneakLeft: case E.SneakRight:
                case E.Sprint: case E.SprintLeft: case E.SprintRight:
                case E.MovingTurnLeft: case E.MovingTurnRight:
                case E.JumpUp: case E.JumpDown: case E.RunningJump: case E.TrottingJump: case E.LongJump:
                case E.EatAlternate: case E.StandEatOne: case E.StandEatTwo: case E.StandDrink:
                case E.Urinate: return 1;
                case E.CallName: case E.Beckon: case E.Wave: return 2;
                case E.ShortTouch: case E.LongTouch: case E.DoubleTouch:
                case E.RepeatedTouch: case E.UnknownSpeech: return 3;
                case E.SuddenSound: return 2;
                case E.Approach: case E.Leave: case E.WelcomeHome: case E.HandApproach:
                case E.HandWithdraw:
                case E.LookLeft: case E.LookRight: case E.LookUp: case E.LookDown:
                case E.LookLeftUp: case E.LookLeftDown: case E.LookRightUp: case E.LookRightDown:
                case E.LookNeutral: return 4;
                default: return 6;
            }
        }
        public bool Submit(E kind, string source, float confidence = 1f, string id = null, float validSeconds = 4f, int priority = -1, double occurredAt = 0)
        {
            if (occurredAt > 0 && occurredAt <= cancelBarrier && kind != E.OpenPalm) return false;
            if (float.IsNaN(confidence) || confidence < profile.minimumConfidence || validSeconds <= 0f) return false;
            if (!string.IsNullOrEmpty(id)) {
                if (!ids.Add(id)) return false;
                idOrder.Enqueue(id);
                while (idOrder.Count > 128) ids.Remove(idOrder.Dequeue());
            }
            int rank = priority < 0 ? Priority(kind, source) : Mathf.Clamp(priority, 0, 6);
            if (kind == E.OpenPalm) rank = 0;
            if (rank == 0) {
                pending.Clear();
                cancelBarrier = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() / 1000.0;
                var stop = new InputEvent {kind = kind, source = source, priority = 0};
                experience.CancelPendingSequence();
                if (current == E.Jump && Time.unscaledTime < protectedUntil) {
                    landingStop = stop;
                    LastDecision = "P0 · 已取消后续计划，等待本次跳跃落地";
                } else Accept(stop);
                return true;
            }
            float now = Time.unscaledTime;
            bool realtime = rank < 5 && !source.StartsWith("自主") && source != "作息调度";
            if (realtime)
            {
                // New live input supersedes queued work of equal or lower
                // importance. Higher-priority events may remain briefly, but all
                // live events expire before they can become a historical backlog.
                pending.RemoveAll(e => e.expires <= now || e.priority >= rank);
                validSeconds = Mathf.Min(validSeconds, realtimeEventLifetime);
                if (pending.Count >= maxRealtimePending) return false;
            }
            else
            {
                foreach (var input in pending)
                    if (input.kind == kind && now - input.received < .2f) return false;
                if (pending.Count >= maxRealtimePending) return false;
            }
            pending.Add(new InputEvent {kind = kind, source = source, id = id, priority = rank,
                received = now, expires = now + Mathf.Clamp(validSeconds, .1f, 15f)});
            return true;
        }
        private void Update()
        {
            if (experience == null) return;
            var sensors = experience.sensors;
            if (sensors != null && sensors.LastPacketSource == "udp") {
                bool present = (sensors.FaceFresh && sensors.faceConfidence >= profile.minimumConfidence) ||
                    (sensors.TofFresh && sensors.tofDistanceMeters < 1.6f);
                experience.ObservePresence(present);
            }
            if (emotion != null) {
                emotion.friendliness = profile.friendliness; emotion.playfulness = profile.playfulness;
                emotion.calmness = profile.calmness; emotion.sensitivity = profile.sensitivity;
                emotion.independence = profile.independence;
            }
            pending.RemoveAll(e => e.expires < Time.unscaledTime);
            pending.Sort((a, b) => {
                int c = a.priority.CompareTo(b.priority);
                // At equal priority the newest observation is the truthful one.
                return c != 0 ? c : b.received.CompareTo(a.received);
            });
            if (landingStop != null && Time.unscaledTime >= protectedUntil) {
                var stop = landingStop; landingStop = null; Accept(stop);
            }
            if (pending.Count > 0 && landingStop == null) {
                var input = pending[0];
                int motion = experience.pet != null ? experience.pet.CurrentMotionIndex : -1;
                bool jumping = (motion == 5 || (motion >= 47 && motion <= 51)) && Time.unscaledTime < protectedUntil;
                bool busy = Time.unscaledTime < protectedUntil || experience.HasPendingSequence || (locomotion != null && locomotion.IsMoving);
                if (landingStop == null && !jumping && (!busy || input.priority < CurrentPriority ||
                    (current == E.CallName && input.kind == E.CallName && Time.unscaledTime >= protectedUntil))) {
                    pending.RemoveAt(0);
                    // Approach + name: retain physical presence, produce a single attention response.
                    if (input.kind == E.CallName || input.kind == E.Beckon)
                        pending.RemoveAll(e => e.kind == E.Approach || e.kind == E.WelcomeHome);
                    Accept(input);
                }
            }
            if (experience.autonomyEnabled && !experience.storyEnabled && pending.Count == 0 &&
                !experience.HasPendingSequence && (locomotion == null || !locomotion.IsMoving) &&
                Time.unscaledTime >= protectedUntil && Time.unscaledTime >= nextBaseAt &&
                Time.unscaledTime - lastExternalAt >= profile.idleSeconds) SelectBase();
            if (Time.unscaledTime >= nextContextAt) { nextContextAt = Time.unscaledTime + .5f; SendContext(); }
        }
        private void Accept(InputEvent input)
        {
            current = input.kind; CurrentPriority = input.priority;
            if (input.priority < 5) lastExternalAt = Time.unscaledTime;
            float hold = input.kind == E.OpenPalm ? 1.5f : IsJump(input.kind) ? 2.5f : 2f;
            protectedUntil = Time.unscaledTime + hold;
            nextBaseAt = Time.unscaledTime + profile.idleSeconds;
            LastDecision = "P" + input.priority + " · " + input.kind + " · " + input.source;
            E selected = input.kind;
            if ((selected == E.DoubleTouch || selected == E.RepeatedTouch) &&
                (experience.IsAsleep || profile.playfulness < .3f || (emotion != null && (emotion.energy < .2f || emotion.disturbance > .65f))))
                selected = E.ShortTouch;
            experience.ExecuteInteraction(selected, input.source);
        }
        private static bool IsJump(E kind)
        {
            return kind == E.Jump || kind == E.JumpUp || kind == E.JumpDown ||
                   kind == E.RunningJump || kind == E.TrottingJump || kind == E.LongJump;
        }
        private void SelectBase()
        {
            nextBaseAt = Time.unscaledTime + profile.idleSeconds;
            var block = TimeBlock;
            bool tired = emotion != null && emotion.energy < .2f;
            // Polyphasic naps: each hour has a sleep portion and a quiet waking portion.
            bool nap = Mathf.Repeat(Hour * 60f, 60f) / 60f < block.sleepBias;
            if (tired || nap) {
                if (!experience.IsAsleep) Submit(E.TiredToSleep, "作息调度", priority: 5);
            } else if (experience.IsAsleep) {
                Submit(E.Wake, "作息调度", priority: 5);
            } else if (block.activity > .6f && profile.playfulness > .45f && (emotion == null || emotion.energy > .4f)) {
                Submit(experience.PersonPresent && profile.friendliness > profile.independence
                    ? E.PeekCheckIn : E.NaturalStand, "作息调度", priority: 6);
            } else if (experience.state != PetExperienceDemo.ExperienceState.Resting)
                Submit(E.LieDown, "作息调度", priority: 5);
        }
        public void ResetDecision()
        { pending.Clear(); landingStop = null; protectedUntil = 0f; CurrentPriority = 6; lastExternalAt = Time.unscaledTime; nextBaseAt = lastExternalAt + 4f; }
        private void SendContext()
        {
            try {
                string json = "{\"type\":\"runtime_context\",\"context\":" + JsonUtility.ToJson(new RuntimeContext {
                    state = experience.state.ToString(), sleeping = experience.IsAsleep, priority = CurrentPriority,
                    motion = experience.pet != null ? experience.pet.CurrentMotionLabel : "", energy = emotion != null ? emotion.energy : .7f,
                    disturbance = emotion != null ? emotion.disturbance : 0f, hour = Hour, timeBlock = TimeBlock.label,
                    profile = profile }) + "}";
                byte[] bytes = Encoding.UTF8.GetBytes(json);
                contextSocket.Send(bytes, bytes.Length, new IPEndPoint(IPAddress.Loopback, 27844));
            } catch (SocketException) { }
        }
        [Serializable] private sealed class RuntimeContext {
            public string state, motion, timeBlock; public bool sleeping;
            public int priority; public float energy, disturbance, hour; public PetRuntimeProfile profile;
        }
        public void DrawSettings(GUIStyle labelStyle)
        {
            settings = GUILayout.Toggle(settings, "展开猫咪作息与性格调节", GUI.skin.button);
            GUILayout.Label("时段：" + TimeBlock.label + " · " + Hour.ToString("00.0") + "时", labelStyle);
            GUILayout.Label(LastDecision + " · 等待 " + pending.Count, labelStyle);
            if (!settings) return;
            previewTime = GUILayout.Toggle(previewTime, "使用预览时间（不修改系统时间）");
            if (previewTime) previewHour = Slider("预览小时", previewHour, 0f, 23.99f);
            profile.friendliness = Slider("亲人程度", profile.friendliness);
            profile.playfulness = Slider("玩耍倾向", profile.playfulness);
            profile.calmness = Slider("平静程度", profile.calmness);
            profile.sensitivity = Slider("敏感程度", profile.sensitivity);
            profile.independence = Slider("独立程度", profile.independence);
            profile.idleSeconds = Slider("互动后恢复作息（秒）", profile.idleSeconds, 8f, 120f);
            if (emotion != null) {
                emotion.energy = Slider("当前精力", emotion.energy);
                emotion.disturbance = Slider("当前打扰程度", emotion.disturbance);
            }
            foreach (var block in profile.day) {
                GUILayout.Label(block.startHour + ":00–" + block.endHour + ":00 " + block.label, labelStyle);
                if (block.endHour != 24) block.endHour = Mathf.RoundToInt(Slider("结束小时", block.endHour, block.startHour + 1, 23));
                block.activity = Slider("活跃倾向", block.activity);
                block.sleepBias = Slider("睡眠倾向", block.sleepBias);
            }
            profile.Validate();
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("保存设置")) {
                try { profile.Save(); saveStatus = "设置已保存"; }
                catch (Exception e) { saveStatus = "保存失败：" + e.Message; }
            }
            if (GUILayout.Button("恢复默认设置")) { profile = new PetRuntimeProfile(); saveStatus = "已恢复默认；点击保存可覆盖原设置"; }
            GUILayout.EndHorizontal();
            GUILayout.Label(saveStatus, labelStyle);
            GUILayout.Label("配置文件：" + PetRuntimeProfile.SavePath, labelStyle);
        }
        private static float Slider(string label, float value, float min = 0f, float max = 1f)
        { GUILayout.Label(label + "  " + value.ToString("0.00")); return GUILayout.HorizontalSlider(value, min, max); }
        private void OnDestroy() { contextSocket?.Close(); }
    }
}
