using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Receives semantic, allow-listed action plans from the local sensor/LLM gateway.
    /// The gateway never controls Animator states, transforms, bones, or arbitrary code.
    /// </summary>
    public sealed class PetLLMActionBridge : MonoBehaviour
    {
        [Serializable]
        private sealed class ActionPlan
        {
            public string type;
            public string requestId;
            public string action;
            public string reason;
            public float intensity = .5f;
            public int priority = -1;
            public float validSeconds = 4f;
            public float confidence = 1f;
            public double occurredAt;
            public string eventName;
            public int cooldownMs = 1500;
            public bool hasOwnerTarget;
            public bool ownerDetected;
            public float faceX;
            public float faceY;
            public float faceConfidence = 1f;
        }

        public PetExperienceDemo experience;
        public Pet14DemoController pet;
        public PetSensorHub sensors;

        [Header("Local gateway")]
        public bool listenForPlans = true;
        public int actionPort = 27843;
        public bool loopbackOnly = true;
        public bool takeOverAutonomy = false;
        public bool showStatus = true;
        [Min(.25f)] public float minimumActionInterval = .75f;

        public int AcceptedPlans { get; private set; }
        public int RejectedPlans { get; private set; }
        public string LastAction { get; private set; } = "waiting";
        public string LastReason { get; private set; } = "等待本地网关";
        public bool IsListening => receiverRunning;

        private UdpClient udp;
        private Thread receiverThread;
        private volatile bool receiverRunning;
        private readonly ConcurrentQueue<string> queue = new ConcurrentQueue<string>();
        private readonly HashSet<string> recentIds = new HashSet<string>(StringComparer.Ordinal);
        private readonly Queue<string> recentIdOrder = new Queue<string>();
        private GUIStyle statusStyle;

        private static readonly Dictionary<string, PetExperienceDemo.InteractionEvent> Actions =
            new Dictionary<string, PetExperienceDemo.InteractionEvent>(StringComparer.OrdinalIgnoreCase)
            {
                { "natural_stand", PetExperienceDemo.InteractionEvent.NaturalStand },
                { "lie_down", PetExperienceDemo.InteractionEvent.LieDown },
                { "sleep", PetExperienceDemo.InteractionEvent.Sleep },
                { "walk", PetExperienceDemo.InteractionEvent.Walk },
                { "run", PetExperienceDemo.InteractionEvent.Run },
                { "jump", PetExperienceDemo.InteractionEvent.Jump },
                { "name_response", PetExperienceDemo.InteractionEvent.CallName },
                { "approach_listening", PetExperienceDemo.InteractionEvent.Beckon },
                { "welcome_home", PetExperienceDemo.InteractionEvent.WelcomeHome },
                { "quiet_companion", PetExperienceDemo.InteractionEvent.QuietCompanion },
                { "tired_sleep", PetExperienceDemo.InteractionEvent.TiredToSleep },
                { "peek_checkin", PetExperienceDemo.InteractionEvent.PeekCheckIn },
                { "special_moment", PetExperienceDemo.InteractionEvent.SpecialMoment },
                { "eat", PetExperienceDemo.InteractionEvent.Eat },
                { "drink", PetExperienceDemo.InteractionEvent.Drink },
                { "wake", PetExperienceDemo.InteractionEvent.Wake },
                { "sit_observe", PetExperienceDemo.InteractionEvent.SitObserve },
                { "sit_relaxed", PetExperienceDemo.InteractionEvent.SitRelaxed },
                { "lie_awake", PetExperienceDemo.InteractionEvent.LieAwake },
                { "side_rest", PetExperienceDemo.InteractionEvent.SideRest },
                { "lie_to_sit", PetExperienceDemo.InteractionEvent.LieToSit },
                { "sit_to_sleep", PetExperienceDemo.InteractionEvent.SitToSleep },
                { "sleep_to_lie", PetExperienceDemo.InteractionEvent.SleepToLie },
                { "look_left", PetExperienceDemo.InteractionEvent.LookLeft },
                { "look_right", PetExperienceDemo.InteractionEvent.LookRight },
                { "look_up", PetExperienceDemo.InteractionEvent.LookUp },
                { "look_down", PetExperienceDemo.InteractionEvent.LookDown },
                { "look_left_up", PetExperienceDemo.InteractionEvent.LookLeftUp },
                { "look_left_down", PetExperienceDemo.InteractionEvent.LookLeftDown },
                { "look_right_up", PetExperienceDemo.InteractionEvent.LookRightUp },
                { "look_right_down", PetExperienceDemo.InteractionEvent.LookRightDown },
                { "look_neutral", PetExperienceDemo.InteractionEvent.LookNeutral },
                { "walk_back", PetExperienceDemo.InteractionEvent.WalkBack },
                { "slow_curve_left", PetExperienceDemo.InteractionEvent.SlowCurveLeft },
                { "slow_curve_right", PetExperienceDemo.InteractionEvent.SlowCurveRight },
                { "walk_curve_left", PetExperienceDemo.InteractionEvent.WalkCurveLeft },
                { "walk_curve_right", PetExperienceDemo.InteractionEvent.WalkCurveRight },
                { "trot_left", PetExperienceDemo.InteractionEvent.TrotLeft },
                { "trot_right", PetExperienceDemo.InteractionEvent.TrotRight },
                { "run_left", PetExperienceDemo.InteractionEvent.RunLeft },
                { "run_right", PetExperienceDemo.InteractionEvent.RunRight },
                { "sneak_left", PetExperienceDemo.InteractionEvent.SneakLeft },
                { "sneak_right", PetExperienceDemo.InteractionEvent.SneakRight },
                { "sprint", PetExperienceDemo.InteractionEvent.Sprint },
                { "sprint_left", PetExperienceDemo.InteractionEvent.SprintLeft },
                { "sprint_right", PetExperienceDemo.InteractionEvent.SprintRight },
                { "moving_turn_left", PetExperienceDemo.InteractionEvent.MovingTurnLeft },
                { "moving_turn_right", PetExperienceDemo.InteractionEvent.MovingTurnRight },
                { "jump_up", PetExperienceDemo.InteractionEvent.JumpUp },
                { "jump_down", PetExperienceDemo.InteractionEvent.JumpDown },
                { "running_jump", PetExperienceDemo.InteractionEvent.RunningJump },
                { "trotting_jump", PetExperienceDemo.InteractionEvent.TrottingJump },
                { "long_jump", PetExperienceDemo.InteractionEvent.LongJump },
                { "eat_alternate", PetExperienceDemo.InteractionEvent.EatAlternate },
                { "stand_eat_one", PetExperienceDemo.InteractionEvent.StandEatOne },
                { "stand_eat_two", PetExperienceDemo.InteractionEvent.StandEatTwo },
                { "stand_drink", PetExperienceDemo.InteractionEvent.StandDrink },
                { "urinate", PetExperienceDemo.InteractionEvent.Urinate },
                { "stop", PetExperienceDemo.InteractionEvent.OpenPalm }
            };

        private void Start()
        {
            if (experience == null) experience = GetComponent<PetExperienceDemo>();
            if (pet == null) pet = GetComponent<Pet14DemoController>();
            if (sensors == null) sensors = GetComponent<PetSensorHub>();

            string[] arguments = Environment.GetCommandLineArgs();
            for (int i = 0; i < arguments.Length; i++)
            {
                if (arguments[i] == "--no-llm-actions") listenForPlans = false;
                if (arguments[i] == "--llm-actions") listenForPlans = true;
                if (arguments[i] == "--llm-action-port" && i + 1 < arguments.Length &&
                    int.TryParse(arguments[i + 1], out int port))
                    actionPort = Mathf.Clamp(port, 1024, 65535);
            }
            if (listenForPlans) StartReceiver();
        }

        private void Update()
        {
            ActionPlan selected = null;
            while (queue.TryDequeue(out string json))
            {
                try
                {
                    ActionPlan candidate = JsonUtility.FromJson<ActionPlan>(json);
                    if (candidate == null || !string.Equals(candidate.type, "action_plan",
                        StringComparison.OrdinalIgnoreCase))
                    {
                        RejectedPlans++;
                        continue;
                    }
                    int candidatePriority = candidate.priority < 0 ? 6 : candidate.priority;
                    int selectedPriority = selected == null || selected.priority < 0 ? 6 : selected.priority;
                    if (selected == null || candidatePriority < selectedPriority ||
                        (candidatePriority == selectedPriority && candidate.occurredAt >= selected.occurredAt))
                        selected = candidate;
                }
                catch (Exception exception)
                {
                    RejectedPlans++;
                    LastReason = "非法计划：" + exception.Message;
                }
            }
            // Apply at most one current plan per frame. Older/lower-priority
            // packets drained above are intentionally discarded, not queued.
            if (selected != null) ApplyPlan(selected);
        }

        private void ApplyPlan(ActionPlan plan)
        {
            if (plan == null || !string.Equals(plan.type, "action_plan", StringComparison.OrdinalIgnoreCase))
            {
                RejectedPlans++;
                return;
            }

            if (plan.hasOwnerTarget && sensors != null)
                sensors.SubmitFaceTarget(plan.ownerDetected, plan.faceX, plan.faceY,
                    plan.faceConfidence, "LLM gateway");

            string action = (plan.action ?? string.Empty).Trim().ToLowerInvariant();
            if (action == "no_op")
            {
                LastAction = action;
                LastReason = string.IsNullOrWhiteSpace(plan.reason) ? "保持当前行为" : plan.reason;
                return;
            }

            if (action == "direction_attention")
                action = plan.faceX < 0f ? "turn_left" : "turn_right";

            if (!string.IsNullOrWhiteSpace(plan.requestId))
            {
                if (recentIds.Contains(plan.requestId))
                {
                    RejectedPlans++;
                    return;
                }
                recentIds.Add(plan.requestId);
                recentIdOrder.Enqueue(plan.requestId);
                while (recentIdOrder.Count > 64) recentIds.Remove(recentIdOrder.Dequeue());
            }

            if (experience == null || experience.coordinator == null) { RejectedPlans++; return; }
            // A stale model response must never override a newer user interaction.
            float remaining = plan.validSeconds;
            if (plan.occurredAt > 0) remaining -= (float)(DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() / 1000.0 - plan.occurredAt);
            if (remaining <= 0f) { RejectedPlans++; LastReason = "计划已过期"; return; }
            PetExperienceDemo.InteractionEvent interaction;
            if (action == "turn_left" || action == "turn_right")
                interaction = action == "turn_left" ? PetExperienceDemo.InteractionEvent.PointLeft : PetExperienceDemo.InteractionEvent.PointRight;
            else if (!Actions.TryGetValue(action, out interaction)) {
                RejectedPlans++; LastReason = "不在动作白名单：" + action; return;
            }
            if (plan.eventName == "sudden_sound") interaction = PetExperienceDemo.InteractionEvent.SuddenSound;
            if (plan.eventName == "touch") interaction = PetExperienceDemo.InteractionEvent.ShortTouch;
            if (plan.eventName == "double_touch") interaction = PetExperienceDemo.InteractionEvent.DoubleTouch;
            if (plan.eventName == "owner_left") interaction = PetExperienceDemo.InteractionEvent.Leave;
            bool accepted = experience.coordinator.Submit(interaction, "网关 · " + (plan.eventName ?? action),
                plan.confidence, plan.requestId, remaining, plan.priority, plan.occurredAt);
            if (!accepted) { RejectedPlans++; return; }
            AcceptedPlans++;
            LastAction = action;
            LastReason = "已进入统一仲裁：" + plan.reason;
            Debug.Log("MYPET_LLM_PLAN_ACCEPTED action=" + action + " reason=" + LastReason);
        }

        private void StartReceiver()
        {
            if (receiverRunning) return;
            try
            {
                IPAddress address = loopbackOnly ? IPAddress.Loopback : IPAddress.Any;
                udp = new UdpClient(new IPEndPoint(address, actionPort));
                udp.Client.ReceiveTimeout = 500;
                receiverRunning = true;
                receiverThread = new Thread(ReceiveLoop)
                {
                    IsBackground = true,
                    Name = "MyPet LLM Action UDP"
                };
                receiverThread.Start();
                Debug.Log("MyPet LLM action bridge listening on " + address + ":" + actionPort);
            }
            catch (Exception exception)
            {
                receiverRunning = false;
                LastReason = "动作端口启动失败：" + exception.Message;
                Debug.LogWarning(LastReason);
            }
        }

        private void ReceiveLoop()
        {
            var remote = new IPEndPoint(IPAddress.Any, 0);
            while (receiverRunning)
            {
                try
                {
                    byte[] bytes = udp.Receive(ref remote);
                    if (bytes.Length <= 8192) queue.Enqueue(Encoding.UTF8.GetString(bytes));
                }
                catch (SocketException) { }
                catch (ObjectDisposedException) { break; }
                catch { RejectedPlans++; }
            }
        }

        private void OnGUI()
        {
            if (!showStatus) return;
            if (statusStyle == null)
                statusStyle = new GUIStyle(GUI.skin.box) { alignment = TextAnchor.MiddleLeft, fontSize = 12 };
            string text = (receiverRunning ? "LLM Bridge ● " : "LLM Bridge ○ ") +
                          LastAction + "  |  " + LastReason +
                          "  |  接受 " + AcceptedPlans + " / 拒绝 " + RejectedPlans;
            GUI.Box(new Rect(14, Screen.height - 38, Mathf.Min(Screen.width - 28, 860), 26), text, statusStyle);
        }

        private void StopReceiver()
        {
            receiverRunning = false;
            try { udp?.Close(); } catch { }
            udp = null;
            receiverThread = null;
        }

        private void OnDisable() => StopReceiver();
        private void OnApplicationQuit() => StopReceiver();
    }
}
