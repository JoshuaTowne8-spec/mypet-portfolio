using System;
using System.Collections.Generic;
using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// A hardware-free experience layer for the digital pet prototype. Keyboard,
    /// mouse and on-screen controls produce semantic interaction events. The same
    /// Dispatch entry point can later be called by camera, microphone and ESP32
    /// adapters without changing the animation/behaviour choreography.
    /// </summary>
    public sealed class PetExperienceDemo : MonoBehaviour
    {
        public enum ExperienceState
        {
            Away,
            Idle,
            Alert,
            Listening,
            Following,
            Greeting,
            Engaged,
            Playing,
            Resting,
            Sleeping
        }

        public enum InteractionEvent
        {
            Approach,
            Leave,
            CallName,
            SuddenSound,
            UnknownSpeech,
            ShortTouch,
            LongTouch,
            DoubleTouch,
            RepeatedTouch,
            Wave,
            Beckon,
            OpenPalm,
            PointLeft,
            PointRight,
            HandApproach,
            HandWithdraw,
            NaturalStand,
            LieDown,
            Sleep,
            Walk,
            Run,
            Jump,
            WelcomeHome,
            QuietCompanion,
            TiredToSleep,
            PeekCheckIn,
            SpecialMoment,
            Eat,
            Drink,
            LickMuzzle,
            LickPaw,
            ShakeFur,
            Yawn,
            Wake,
            SitObserve,
            SitRelaxed,
            LieAwake,
            SideRest,
            LieToSit,
            SitToSleep,
            SleepToLie,
            LookLeft,
            LookRight,
            LookUp,
            LookDown,
            LookLeftUp,
            LookLeftDown,
            LookRightUp,
            LookRightDown,
            LookNeutral,
            WalkBack,
            SlowCurveLeft,
            SlowCurveRight,
            WalkCurveLeft,
            WalkCurveRight,
            TrotLeft,
            TrotRight,
            RunLeft,
            RunRight,
            SneakLeft,
            SneakRight,
            Sprint,
            SprintLeft,
            SprintRight,
            MovingTurnLeft,
            MovingTurnRight,
            JumpUp,
            JumpDown,
            RunningJump,
            TrottingJump,
            LongJump,
            EatAlternate,
            StandEatOne,
            StandEatTwo,
            StandDrink,
            Urinate
        }

        private struct ScheduledMotion
        {
            public float at;
            public int motion;
            public ExperienceState state;
            public string response;
        }

        public Pet14DemoController pet;
        public PetSensorHub sensors;
        public PetBehaviorBrain sensorBrain;
        public PetEmotionModel emotion;
        public PetMicroMotionController microMotion;
        public PetLocomotionController locomotion;
        public PetDecisionCoordinator coordinator;
        public PetOwnerTargetProvider ownerTarget;
        public bool IsAsleep => asleep;
        public bool PersonPresent => personPresent;
        public bool HasPendingSequence => scheduled.Count > 0 || wakeCommandAt >= 0f;
        public void CancelPendingSequence() { ClearSequence(); }
        public bool autonomyEnabled = true;
        public bool storyEnabled;
        [Header("Presentation / debug input")]
        public bool enableMouseInput = false;
        public bool showControlPanel = false;
        public ExperienceState state = ExperienceState.Idle;

        private readonly List<ScheduledMotion> scheduled = new List<ScheduledMotion>();
        private readonly Queue<string> log = new Queue<string>();
        private GUIStyle titleStyle;
        private GUIStyle headingStyle;
        private GUIStyle bodyStyle;
        private GUIStyle strongStyle;
        private Vector2 panelScroll;
        private string perceived = "用户在附近，环境平静";
        private string interpreted = "保持自然待机";
        private string response = "自然站立，轻微观察";
        private string source = "Demo 初始化";
        private bool personPresent = true;
        private bool asleep;
        private InteractionEvent wakeCommand;
        private string wakeSource;
        private float wakeCommandAt = -1f;
        private float awaySince = -100f;
        private float lastInteractionAt;
        private float nextAutonomyAt;
        private float nextStoryAt;
        private int storyStep;
        private int recentNameCalls;
        private float nameWindowUntil;
        private float mouseDownAt;
        private Vector2 mouseDownPosition;
        private bool mouseCandidate;
        private Vector3 pendingGroundPoint;
        private bool hasGroundPoint;
        private float pendingSingleClickAt = -1f;
        private float lastClickAt = -10f;
        private float gazeDwellAt;
        private int gazeZone;
        private int actedGazeZone;
        private Vector3 initialPetPosition;
        private Quaternion initialPetRotation;

        private static readonly InteractionEvent[] Story =
        {
            InteractionEvent.Leave,
            InteractionEvent.Approach,
            InteractionEvent.CallName,
            InteractionEvent.PointLeft,
            InteractionEvent.Wave,
            InteractionEvent.ShortTouch,
            InteractionEvent.QuietCompanion,
            InteractionEvent.TiredToSleep,
            InteractionEvent.Wake,
            InteractionEvent.SpecialMoment
        };

        private void Start()
        {
            if (coordinator == null) coordinator = GetComponent<PetDecisionCoordinator>();
            if (coordinator == null) coordinator = gameObject.AddComponent<PetDecisionCoordinator>();
            if (pet == null) pet = GetComponent<Pet14DemoController>();
            if (sensors == null) sensors = GetComponent<PetSensorHub>();
            if (sensorBrain == null) sensorBrain = GetComponent<PetBehaviorBrain>();
            if (emotion == null) emotion = GetComponent<PetEmotionModel>();
            if (microMotion == null) microMotion = GetComponent<PetMicroMotionController>();
            if (locomotion == null) locomotion = GetComponent<PetLocomotionController>();
            if (sensorBrain != null)
            {
                sensorBrain.fsmEnabled = false;
                sensorBrain.simulatedSensorStory = false;
                sensorBrain.showDebugPanel = false;
            }
            if (pet != null)
            {
                pet.externalBehaviorControllerActive = true;
                pet.automaticMode = false;
                pet.showLegacyPanel = false;
                pet.acceptLegacyShortcuts = false;
                pet.Play(0, false);
                if (pet.animator != null)
                {
                    initialPetPosition = pet.animator.transform.position;
                    initialPetRotation = pet.animator.transform.rotation;
                }
            }
            foreach (string argument in Environment.GetCommandLineArgs())
                if (argument == "--experience-story") storyEnabled = true;
            lastInteractionAt = Time.time;
            nextAutonomyAt = Time.time + 12f;
            nextStoryAt = Time.time + 2f;
            AddLog(enableMouseInput
                ? "体验 Demo 已启动：鼠标调试输入已启用"
                : "体验 Demo 已启动：纯输出模式，鼠标调试输入已关闭");
        }

        private void Update()
        {
            HandleKeyboard();
            if (enableMouseInput)
            {
                HandleMouseTouch();
                UpdateMouseGaze();
            }
            UpdateSchedule();
            // The coordinator owns autonomous schedule decisions.
            if (coordinator == null) UpdateAutonomy();
            UpdateStory();
        }

        private void HandleKeyboard()
        {
            if (Input.GetKeyDown(KeyCode.A)) Dispatch(InteractionEvent.Approach, "键盘 A");
            if (Input.GetKeyDown(KeyCode.L)) Dispatch(InteractionEvent.Leave, "键盘 L");
            if (Input.GetKeyDown(KeyCode.N)) Dispatch(InteractionEvent.CallName, "键盘 N");
            if (Input.GetKeyDown(KeyCode.V)) Dispatch(InteractionEvent.SuddenSound, "键盘 V");
            if (Input.GetKeyDown(KeyCode.U)) Dispatch(InteractionEvent.UnknownSpeech, "键盘 U");
            if (Input.GetKeyDown(KeyCode.Alpha1)) Dispatch(InteractionEvent.Wave, "键盘 1");
            if (Input.GetKeyDown(KeyCode.Alpha2)) Dispatch(InteractionEvent.Beckon, "键盘 2");
            if (Input.GetKeyDown(KeyCode.Alpha3)) Dispatch(InteractionEvent.OpenPalm, "键盘 3");
            if (Input.GetKeyDown(KeyCode.Alpha4)) Dispatch(InteractionEvent.PointLeft, "键盘 4");
            if (Input.GetKeyDown(KeyCode.Alpha5)) Dispatch(InteractionEvent.PointRight, "键盘 5");
            if (Input.GetKeyDown(KeyCode.Alpha6)) Dispatch(InteractionEvent.HandApproach, "键盘 6");
            if (Input.GetKeyDown(KeyCode.Alpha7)) Dispatch(InteractionEvent.HandWithdraw, "键盘 7");
            if (Input.GetKeyDown(KeyCode.Q)) Dispatch(InteractionEvent.QuietCompanion, "键盘 Q");
            if (Input.GetKeyDown(KeyCode.Z)) Dispatch(InteractionEvent.TiredToSleep, "键盘 Z");
            if (Input.GetKeyDown(KeyCode.X)) Dispatch(InteractionEvent.Wake, "键盘 X");
            if (Input.GetKeyDown(KeyCode.M)) Dispatch(InteractionEvent.SpecialMoment, "键盘 M");
            if (Input.GetKeyDown(KeyCode.R)) ResetExperience();
            if (Input.GetKeyDown(KeyCode.F1)) ToggleStory();
        }

        private bool IsPetInteractionArea(Vector2 point)
        {
            float panelWidth = Mathf.Min(430f, Screen.width * .42f);
            return point.x > 24f && point.x < Screen.width - panelWidth - 30f &&
                   point.y > Screen.height * .12f && point.y < Screen.height * .9f;
        }

        private void HandleMouseTouch()
        {
            if (Input.GetMouseButtonDown(1) && coordinator != null && locomotion != null && Camera.main != null)
            {
                Ray ray = Camera.main.ScreenPointToRay(Input.mousePosition);
                if (locomotion.groundCollider != null && locomotion.groundCollider.Raycast(ray, out RaycastHit hit, 100f))
                {
                    pendingGroundPoint = hit.point; hasGroundPoint = true;
                    Dispatch(Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift)
                        ? InteractionEvent.Run : InteractionEvent.Walk, "鼠标右键地面目标");
                }
            }
            if (Input.GetMouseButtonDown(1) && coordinator == null && locomotion != null &&
                locomotion.MoveToScreenPoint(Input.mousePosition,
                    Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift),
                    () => Play(0, ExperienceState.Idle, "抵达鼠标指定位置并自然停止")))
            {
                ClearSequence();
                state = ExperienceState.Following;
                source = "鼠标右键地面目标";
                perceived = "用户在地面指定了新的移动位置";
                interpreted = "先转向目标，再根据距离行走或跑动";
                response = "转向、移动、减速并在目标附近停止";
                lastInteractionAt = Time.time;
                AddLog("ClickMove → " + response);
            }

            if (Input.GetMouseButtonDown(0) && IsPetInteractionArea(Input.mousePosition))
            {
                mouseCandidate = true;
                mouseDownAt = Time.unscaledTime;
                mouseDownPosition = Input.mousePosition;
            }
            if (mouseCandidate && Input.GetMouseButton(0) &&
                Vector2.Distance(mouseDownPosition, (Vector2)Input.mousePosition) > 16f)
                mouseCandidate = false;

            if (Input.GetMouseButtonUp(0) && mouseCandidate)
            {
                mouseCandidate = false;
                float held = Time.unscaledTime - mouseDownAt;
                if (held >= (coordinator != null ? coordinator.profile.longTouchSeconds : .75f))
                {
                    pendingSingleClickAt = -1f;
                    Dispatch(InteractionEvent.LongTouch, "鼠标长按");
                }
                else if (Time.unscaledTime - lastClickAt <= (coordinator != null ? coordinator.profile.doubleTouchSeconds : .55f))
                {
                    pendingSingleClickAt = -1f;
                    lastClickAt = -10f;
                    Dispatch(InteractionEvent.DoubleTouch, "鼠标双击");
                }
                else
                {
                    lastClickAt = Time.unscaledTime;
                    pendingSingleClickAt = Time.unscaledTime + (coordinator != null ? coordinator.profile.doubleTouchSeconds : .55f) + .02f;
                }
            }
            if (pendingSingleClickAt > 0f && Time.unscaledTime >= pendingSingleClickAt)
            {
                pendingSingleClickAt = -1f;
                Dispatch(InteractionEvent.ShortTouch, "鼠标单击");
            }
        }

        private void UpdateMouseGaze()
        {
            // Settings and buttons are not gaze requests to the animal.
            float controlsWidth = Mathf.Min(430f, Screen.width * .42f);
            if (Input.mousePosition.x >= Screen.width - controlsWidth - 30f) return;
            if (!personPresent || asleep || Screen.width <= 0 || (coordinator != null && coordinator.CurrentPriority < 4)) return;
            float normalized = Input.mousePosition.x / Screen.width;
            int zone = normalized < .34f ? -1 : normalized > .66f ? 1 : 0;
            if (zone != gazeZone)
            {
                gazeZone = zone;
                gazeDwellAt = Time.unscaledTime;
                actedGazeZone = 0;
            }
            if (zone != 0 && zone != actedGazeZone && Time.unscaledTime - gazeDwellAt > 1.15f)
            {
                actedGazeZone = zone;
                Dispatch(zone < 0 ? InteractionEvent.PointLeft : InteractionEvent.PointRight, "鼠标视线目标");
            }
        }

        private void UpdateSchedule()
        {
            if (wakeCommandAt >= 0f && Time.time >= wakeCommandAt)
            {
                var command = wakeCommand; var commandSource = wakeSource;
                wakeCommandAt = -1f;
                ExecuteInteraction(command, commandSource);
            }
            int newestDue = -1;
            float newestDueAt = float.NegativeInfinity;
            for (int i = 0; i < scheduled.Count; i++)
            {
                if (scheduled[i].at <= Time.time && scheduled[i].at >= newestDueAt)
                {
                    newestDue = i;
                    newestDueAt = scheduled[i].at;
                }
            }
            if (newestDue >= 0)
            {
                ScheduledMotion item = scheduled[newestDue];
                // If several sequence steps became overdue during a stall, jump
                // to the newest state instead of playing every stale step at once.
                scheduled.RemoveAll(entry => entry.at <= Time.time);
                if (item.state == ExperienceState.Sleeping) asleep = true;
                if (emotion != null) emotion.Synchronize(asleep, personPresent);
                Play(item.motion, item.state, item.response, false);
            }
        }

        private void UpdateAutonomy()
        {
            if (!autonomyEnabled || storyEnabled || Time.time < nextAutonomyAt) return;
            float quietFor = Time.time - lastInteractionAt;
            if (!personPresent)
            {
                if (!asleep && quietFor > 28f)
                    Dispatch(InteractionEvent.TiredToSleep, "自主作息");
                else
                    ScheduleNextAutonomy(8f);
                return;
            }
            if (asleep)
            {
                ScheduleNextAutonomy(10f);
                return;
            }
            if (quietFor > 24f)
                Dispatch(InteractionEvent.QuietCompanion, "自主陪伴");
            else if (quietFor > 11f)
                Dispatch(InteractionEvent.PeekCheckIn, "自主探头确认");
            else
                ScheduleNextAutonomy(7f);
        }

        private void UpdateStory()
        {
            if (!storyEnabled || Time.time < nextStoryAt) return;
            Dispatch(Story[storyStep++ % Story.Length], "自动体验流程");
            nextStoryAt = Time.time + 5.2f;
        }

        private void ScheduleNextAutonomy(float seconds)
        {
            nextAutonomyAt = Time.time + seconds;
        }

        private void QueueMotion(float delay, int motion, ExperienceState nextState, string nextResponse)
        {
            scheduled.Add(new ScheduledMotion
            {
                at = Time.time + delay,
                motion = motion,
                state = nextState,
                response = nextResponse
            });
        }

        private void ClearSequence()
        {
            scheduled.Clear();
            wakeCommandAt = -1f;
        }

        private void Play(int motion, ExperienceState nextState, string nextResponse, bool logIt = true)
        {
            state = nextState;
            response = nextResponse;
            if (pet != null)
            {
                pet.SetExternalBehaviorMessage(nextState + " · " + nextResponse);
                pet.Play(motion, false);
            }
            if (logIt) AddLog(nextState + " — " + nextResponse);
        }

        private void PlayCalmStandingPose(ExperienceState nextState, string nextResponse)
        {
            // Natural Stand is the default calm pose. Keep the long Relaxed
            // Stand clip as a rare variation so it no longer reads as repeated
            // scratching during normal resting behaviour.
            int motion = UnityEngine.Random.value < .08f ? 14 : 0;
            Play(motion, nextState, nextResponse);
        }

        private static bool IsTravelEvent(InteractionEvent interaction)
        {
            return interaction == InteractionEvent.Approach || interaction == InteractionEvent.Beckon ||
                   interaction == InteractionEvent.Walk || interaction == InteractionEvent.Run ||
                   interaction == InteractionEvent.WelcomeHome || interaction == InteractionEvent.QuietCompanion ||
                   interaction == InteractionEvent.OpenPalm;
        }

        private void BeginTravelToUser(bool run, float stopDistance, ExperienceState movingState,
            string movingResponse, Action onArrived, int fallbackMotion, bool followTrackedOwner = true)
        {
            state = movingState;
            response = movingResponse;
            if (pet != null) pet.SetExternalBehaviorMessage(movingState + " · " + movingResponse);
            if (locomotion != null && locomotion.userTarget != null)
            {
                Vector3 destination = followTrackedOwner
                    ? locomotion.userTarget.position
                    : locomotion.WindowFrontDestination();
                if (followTrackedOwner && ownerTarget != null &&
                    ownerTarget.TryGetGroundNavigationTarget(locomotion.actorRoot, out Vector3 trackedOwner))
                    destination = trackedOwner;
                locomotion.MoveTo(destination, run, stopDistance, onArrived);
                AddLog(movingState + " — " + movingResponse);
            }
            else
            {
                Play(fallbackMotion, movingState, movingResponse);
            }
        }

        private void BeginRelativeTravel(bool run, float distance, string movingResponse)
        {
            ExperienceState movingState = run ? ExperienceState.Playing : ExperienceState.Engaged;
            state = movingState;
            response = movingResponse;
            if (pet != null) pet.SetExternalBehaviorMessage(movingState + " · " + movingResponse);
            if (locomotion != null && locomotion.actorRoot != null)
            {
                Vector3 destination = locomotion.actorRoot.position + locomotion.VisualForward * distance;
                locomotion.MoveTo(destination, run, .14f,
                    () => Play(0, ExperienceState.Idle, "减速停止并恢复自然站立"));
                AddLog(movingState + " — " + movingResponse);
            }
            else Play(run ? 4 : 3, movingState, movingResponse);
        }

        private void ReturnToHomeAfterOwnerLeaves()
        {
            if (locomotion == null || locomotion.actorRoot == null)
            {
                PlayCalmStandingPose(ExperienceState.Resting, "用户离开后直接恢复自然站立待机");
                return;
            }

            Vector3 current = locomotion.actorRoot.position;
            Vector3 offset = initialPetPosition - current;
            offset.y = 0f;
            if (offset.magnitude <= .12f)
            {
                RestoreFrontAfterOwnerLeaves();
                return;
            }

            state = ExperienceState.Away;
            response = "主人离开，短距离退回中心休息区";
            if (pet != null) pet.SetExternalBehaviorMessage(response);
            locomotion.MoveTo(initialPetPosition, false, .10f,
                () =>
                {
                    RestoreFrontAfterOwnerLeaves();
                });
            AddLog(ExperienceState.Away + " — " + response);
        }

        private void RestoreFrontAfterOwnerLeaves()
        {
            if (locomotion == null || locomotion.actorRoot == null)
            {
                PlayCalmStandingPose(ExperienceState.Resting, "没有主人时面向窗口并自然待机");
                return;
            }

            Vector3 desiredForward = initialPetRotation * Vector3.left;
            desiredForward.y = 0f;
            float remaining = Vector3.SignedAngle(locomotion.VisualForward,
                desiredForward.normalized, Vector3.up);
            if (Mathf.Abs(remaining) <= 6f)
            {
                locomotion.actorRoot.rotation = initialPetRotation;
                PlayCalmStandingPose(ExperienceState.Resting, "退回中心后转身面向窗口");
                return;
            }

            var turn = GetComponent<PetGroundTurnController>();
            float step = Mathf.Clamp(remaining, -90f, 90f);
            if (turn == null || !turn.RequestCommandTurn(step, RestoreFrontAfterOwnerLeaves))
            {
                locomotion.actorRoot.rotation = initialPetRotation;
                PlayCalmStandingPose(ExperienceState.Resting, "退回中心后恢复正面待机");
            }
        }

        public void Dispatch(InteractionEvent interaction, string inputSource = "屏幕按钮")
        {
            if (coordinator != null) coordinator.Submit(interaction, inputSource);
            else ExecuteInteraction(interaction, inputSource);
        }

        public void ExecuteInteraction(InteractionEvent interaction, string inputSource)
        {
            // A sleeping body wakes before executing a full-body command.
            if (asleep && (PetDecisionCoordinator.Priority(interaction, inputSource) == 1 ||
                interaction == InteractionEvent.Beckon || interaction == InteractionEvent.Approach || interaction == InteractionEvent.WelcomeHome) &&
                interaction != InteractionEvent.Sleep && interaction != InteractionEvent.Wake &&
                interaction != InteractionEvent.LieDown && interaction != InteractionEvent.SitToSleep &&
                interaction != InteractionEvent.SleepToLie && interaction != InteractionEvent.LieAwake &&
                interaction != InteractionEvent.SideRest)
            {
                ClearSequence();
                if (locomotion != null) locomotion.CancelNavigation(false);
                asleep = false;
                Play(23, ExperienceState.Alert, "先醒来并起身，再执行指令");
                wakeCommand = interaction; wakeSource = inputSource;
                wakeCommandAt = Time.time + 2.8f;
                if (emotion != null) emotion.Synchronize(false, personPresent);
                return;
            }
            wakeCommandAt = -1f;
            bool interruptedSleep = asleep;
            source = inputSource;
            lastInteractionAt = Time.time;
            nextAutonomyAt = Time.time + 12f;
            ClearSequence();
            if (locomotion != null && interaction != InteractionEvent.OpenPalm)
                locomotion.CancelNavigation(false);
            if (interaction != InteractionEvent.Leave && inputSource != "作息调度" &&
                !inputSource.StartsWith("自主") && PetDecisionCoordinator.Priority(interaction, inputSource) <= 3)
                personPresent = true;
            if (emotion != null) emotion.Register(interaction);

            if (interruptedSleep && (interaction == InteractionEvent.ShortTouch || interaction == InteractionEvent.LongTouch))
            {
                state = ExperienceState.Sleeping;
                response = "睡眠中收到轻触，保持睡姿并记录安抚反馈";
                if (pet != null) pet.SetExternalBehaviorMessage(response);
                if (emotion != null) emotion.Synchronize(true, personPresent);
                AddLog(interaction + " → " + response);
                return;
            }
            switch (interaction)
            {
                case InteractionEvent.Approach:
                    bool returning = awaySince > 0f && Time.time - awaySince > 5f;
                    personPresent = true;
                    asleep = false;
                    perceived = "检测到用户从远处进入近距离";
                    interpreted = returning ? "熟悉的人再次回来，完成简短欢迎后进入日常互动" : "有人靠近，短距离响应后进入日常互动";
                    BeginTravelToUser(returning, returning ? .24f : .28f,
                        returning ? ExperienceState.Greeting : ExperienceState.Following,
                        returning ? "向画面前方短距离迎接，接近后减速" : "向前小幅靠近主人",
                        () =>
                        {
                            if (returning)
                                Play(9, ExperienceState.Greeting, "抵达主人附近并完成欢迎");
                            else Play(0, ExperienceState.Idle, "抵达后进入自然交互状态");
                        }, returning ? 9 : 0, false);
                    break;
                case InteractionEvent.Leave:
                    personPresent = false;
                    awaySince = Time.time;
                    perceived = "视觉目标消失，距离快速增加";
                    interpreted = "用户离开；短暂跟随后恢复自主状态";
                    ReturnToHomeAfterOwnerLeaves();
                    break;
                case InteractionEvent.CallName:
                    if (Time.time > nameWindowUntil) recentNameCalls = 0;
                    recentNameCalls++;
                    nameWindowUntil = Time.time + 6f;
                    perceived = "麦克风识别到宠物名字（第 " + recentNameCalls + " 次）";
                    interpreted = recentNameCalls == 1 ? "先用耳朵和眼睛回应" :
                        recentNameCalls == 2 ? "持续呼叫，增加转头幅度" : "连续呼叫，转身并靠近倾听";
                    int nameMotion = recentNameCalls == 1 ? 6 : recentNameCalls == 2 ? 7 : 8;
                    string nameResponse = recentNameCalls == 1 ? "听到名字并集中注意" :
                        recentNameCalls == 2 ? "更明显地看向用户" : "完整转向用户并准备互动";
                    Play(nameMotion, ExperienceState.Listening, nameResponse);
                    break;
                case InteractionEvent.SuddenSound:
                    perceived = "检测到突发高音量声音";
                    interpreted = "先警觉，再寻找声源";
                    if (interruptedSleep)
                    {
                        asleep = false;
                        Play(23, ExperienceState.Alert, "被声音唤醒，先坐起确认环境");
                    }
                    else
                        Play(15, ExperienceState.Alert, "身体收紧并快速注意环境");
                    break;
                case InteractionEvent.UnknownSpeech:
                    perceived = "检测到语音，但未识别为名字或指令";
                    interpreted = "保持好奇，短暂观察而不是无反应";
                    Play(12, ExperienceState.Listening, "探头、观察并等待更多信息");
                    break;
                case InteractionEvent.ShortTouch:
                    perceived = "检测到一次短触摸";
                    interpreted = "友好接触，轻微放松";
                    PlayCalmStandingPose(ExperienceState.Engaged, "保持自然站姿并接受触摸");
                    break;
                case InteractionEvent.LongTouch:
                    perceived = "检测到持续触摸";
                    interpreted = "持续安抚，进入更稳定的陪伴状态";
                    Play(10, ExperienceState.Resting, "安静靠近并长时间陪伴");
                    break;
                case InteractionEvent.DoubleTouch:
                    perceived = "检测到快速双击触摸";
                    interpreted = "明确的玩耍邀请";
                    Play(13, ExperienceState.Playing, "给出更活跃的互动回应");
                    break;
                case InteractionEvent.RepeatedTouch:
                    perceived = "短时间内检测到多次触摸";
                    interpreted = "用户持续邀请互动，提高兴奋度";
                    Play(5, ExperienceState.Playing, "兴奋地跳起回应");
                    break;
                case InteractionEvent.Wave:
                    perceived = "摄像头识别到挥手";
                    interpreted = "远距离问候";
                    Play(6, ExperienceState.Engaged, "抬头并回应用户的问候");
                    break;
                case InteractionEvent.Beckon:
                    perceived = "摄像头识别到招手靠近";
                    interpreted = "用户希望宠物靠近并倾听";
                    BeginTravelToUser(false, .24f, ExperienceState.Following,
                        "响应招手：向画面前方短距离靠近",
                        () => Play(0, ExperienceState.Idle, "短距离靠近后进入自然交互状态"), 0, false);
                    break;
                case InteractionEvent.OpenPalm:
                    if (interruptedSleep) {
                        state = ExperienceState.Sleeping;
                        response = "已取消后续行为，保留当前睡姿";
                        if (emotion != null) emotion.Synchronize(true, personPresent);
                        break;
                    }
                    perceived = "摄像头识别到张开手掌/停止手势";
                    interpreted = "停止当前主动行为并保持原地";
                    if (locomotion != null && locomotion.IsMoving)
                    {
                        state = ExperienceState.Idle;
                        response = "正在减速停止并稳定站立";
                        locomotion.RequestStop(() => Play(0, ExperienceState.Idle, "停止并稳定站立，等待下一步"));
                    }
                    else Play(0, ExperienceState.Idle, "停止并稳定站立，等待下一步");
                    break;
                case InteractionEvent.PointLeft:
                case InteractionEvent.PointRight:
                    bool left = interaction == InteractionEvent.PointLeft;
                    perceived = left ? "目标或手势出现在用户左侧" : "目标或手势出现在用户右侧";
                    interpreted = "先用注意力跟随，必要时调整身体朝向";
                    if (sensors != null) sensors.SubmitFaceTarget(true, left ? -.7f : .7f, 0f, .96f, inputSource);
                    Play(left ? 19 : 20, ExperienceState.Following, left ? "向左转身跟随目标" : "向右转身跟随目标");
                    break;
                case InteractionEvent.HandApproach:
                    perceived = "手部快速靠近宠物";
                    interpreted = "潜在接触，先查看并保持警觉";
                    Play(15, ExperienceState.Alert, "注意靠近的手，等待是否发生触摸");
                    break;
                case InteractionEvent.HandWithdraw:
                    perceived = "手部从近距离撤回";
                    interpreted = "接触结束，短暂追踪后放松";
                    PlayCalmStandingPose(ExperienceState.Idle, "手部撤回后直接恢复自然交互");
                    break;
                case InteractionEvent.NaturalStand:
                    perceived = "用户选择日常状态";
                    interpreted = "回到默认待机";
                    Play(0, ExperienceState.Idle, "自然站立并保持轻微注意");
                    break;
                case InteractionEvent.LieDown:
                    perceived = "用户选择休息";
                    interpreted = "进入安静的趴下姿势";
                    Play(10, ExperienceState.Resting, "先坐下并调整重心");
                    QueueMotion(1.8f, 1, ExperienceState.Resting, "从坐姿平滑进入趴下休息");
                    break;
                case InteractionEvent.Sleep:
                    asleep = false;
                    perceived = "用户选择睡眠状态";
                    interpreted = "先调整姿势，再降低注意力进入睡眠";
                    Play(10, ExperienceState.Resting, "先坐下并放松身体");
                    QueueMotion(1.8f, 1, ExperienceState.Resting, "从坐姿进入趴下");
                    QueueMotion(4.0f, 2, ExperienceState.Sleeping, "调整完成并进入稳定睡眠");
                    break;
                case InteractionEvent.Walk:
                    if (inputSource == "鼠标右键地面目标" && hasGroundPoint && locomotion != null) {
                        hasGroundPoint = false; state = ExperienceState.Following;
                        locomotion.MoveTo(pendingGroundPoint, false, .14f,
                            () => Play(0, ExperienceState.Idle, "抵达指定位置")); break;
                    }
                    perceived = "用户选择日常移动";
                    interpreted = "以自然速度移动";
                    BeginRelativeTravel(false, .40f, "按主人命令短距离行走，抵达后减速停止");
                    break;
                case InteractionEvent.Run:
                    if (inputSource == "鼠标右键地面目标" && hasGroundPoint && locomotion != null) {
                        hasGroundPoint = false; state = ExperienceState.Following;
                        locomotion.MoveTo(pendingGroundPoint, true, .14f,
                            () => Play(0, ExperienceState.Idle, "抵达指定位置")); break;
                    }
                    perceived = "用户选择快速移动";
                    interpreted = "以更高精力回应";
                    BeginRelativeTravel(true, .55f, "按主人命令短距离跑动，接近目标时降回行走");
                    break;
                case InteractionEvent.Jump:
                    perceived = "用户发出跳跃/玩耍请求";
                    interpreted = "短促高兴反应";
                    Play(5, ExperienceState.Playing, "原地跳跃");
                    break;
                case InteractionEvent.WelcomeHome:
                    perceived = "系统确认主人回家";
                    interpreted = "触发主动迎接情境";
                    BeginTravelToUser(true, .22f, ExperienceState.Greeting,
                        "向画面中央前方短距离迎接主人",
                        () =>
                        {
                            Play(9, ExperienceState.Greeting, "抵达主人附近并完成欢迎动作");
                        }, 9, false);
                    break;
                case InteractionEvent.QuietCompanion:
                    perceived = "较长时间没有强互动";
                    interpreted = "用户正在专注，留在原地进行低打扰陪伴";
                    Play(10, ExperienceState.Resting, "不再向前行走，在原位安静坐下陪伴");
                    break;
                case InteractionEvent.TiredToSleep:
                    perceived = "作息时间与低精力条件满足";
                    interpreted = "从疲倦逐步进入睡眠";
                    asleep = false;
                    Play(11, ExperienceState.Resting, "疲倦地伸展并准备休息");
                    QueueMotion(2.7f, 1, ExperienceState.Resting, "调整身体并趴下");
                    QueueMotion(5.0f, 2, ExperienceState.Sleeping, "完成姿势调整并进入稳定睡眠");
                    break;
                case InteractionEvent.PeekCheckIn:
                    perceived = "长时间没有互动";
                    interpreted = "低打扰地确认用户状态";
                    Play(12, ExperienceState.Listening, "短暂探头查看主人");
                    break;
                case InteractionEvent.SpecialMoment:
                    perceived = "生日、节日或天气等特殊事件";
                    interpreted = "触发一次低频、可记忆的特别回应";
                    Play(13, ExperienceState.Playing, "给出特殊情境互动");
                    break;
                case InteractionEvent.Eat:
                    perceived = "检测到喂食事件";
                    interpreted = "进入进食行为";
                    Play(21, ExperienceState.Engaged, "低头进食");
                    break;
                case InteractionEvent.Drink:
                    perceived = "检测到饮水事件";
                    interpreted = "进入饮水行为";
                    Play(22, ExperienceState.Engaged, "低头饮水");
                    break;
                case InteractionEvent.LickMuzzle:
                    perceived = "自主清洁行为被触发";
                    interpreted = "短暂整理嘴部并保持环境注意";
                    response = "头颈做出舔嘴轮廓；当前模型没有独立舌头";
                    state = ExperienceState.Idle;
                    if (microMotion != null) microMotion.TriggerLickMuzzle();
                    break;
                case InteractionEvent.LickPaw:
                    perceived = "自主清洁行为被触发";
                    interpreted = "抬起前爪并低头清洁";
                    response = "抬前爪、低头并连续轻点爪部";
                    state = ExperienceState.Resting;
                    if (microMotion != null) microMotion.TriggerLickPaw();
                    break;
                case InteractionEvent.ShakeFur:
                    perceived = "自主整理被毛";
                    interpreted = "快速协调脊柱、头部和尾巴";
                    response = "完成一次全身抖毛";
                    state = ExperienceState.Idle;
                    if (microMotion != null) microMotion.TriggerShakeFur();
                    break;
                case InteractionEvent.Yawn:
                    perceived = "精力下降或进入休息前状态";
                    interpreted = "伸展颈部并完成一次哈欠轮廓";
                    response = "伸展式哈欠；下颌权重修复前不强行张嘴";
                    state = ExperienceState.Resting;
                    if (microMotion != null) microMotion.TriggerYawn();
                    break;
                case InteractionEvent.Wake:
                    asleep = false;
                    perceived = "检测到唤醒条件或白天开始";
                    interpreted = "从睡眠平滑恢复清醒";
                    Play(23, ExperienceState.Alert, "醒来、坐起并恢复站立");
                    break;
                case InteractionEvent.SitObserve:
                    asleep = false;
                    perceived = "环境中出现值得持续观察的目标";
                    interpreted = "保持端坐并集中注意";
                    Play(24, ExperienceState.Listening, "端坐观察周围和主人");
                    break;
                case InteractionEvent.SitRelaxed:
                    asleep = false;
                    perceived = "环境稳定且没有紧急互动";
                    interpreted = "采用低消耗的放松坐姿";
                    Play(25, ExperienceState.Resting, "放松坐下并保持陪伴");
                    break;
                case InteractionEvent.LieAwake:
                    asleep = false;
                    perceived = "休息条件满足，但仍需要保持清醒";
                    interpreted = "趴卧休息并保留环境注意";
                    Play(26, ExperienceState.Resting, "保持清醒的趴卧状态");
                    break;
                case InteractionEvent.SideRest:
                    asleep = false;
                    perceived = "长时间安静且安全";
                    interpreted = "进入更放松的侧卧休息";
                    Play(27, ExperienceState.Resting, "侧卧放松，降低活动水平");
                    break;
                case InteractionEvent.LieToSit:
                    asleep = false;
                    perceived = "休息中检测到新的关注目标";
                    interpreted = "从趴卧状态坐起观察";
                    Play(28, ExperienceState.Alert, "从趴卧平滑坐起");
                    break;
                case InteractionEvent.SitToSleep:
                    asleep = true;
                    perceived = "坐姿下精力继续下降";
                    interpreted = "从坐姿直接蜷缩入睡";
                    Play(29, ExperienceState.Sleeping, "坐下后逐渐蜷缩进入睡眠");
                    break;
                case InteractionEvent.SleepToLie:
                    asleep = false;
                    perceived = "睡眠结束但尚未需要站起";
                    interpreted = "先恢复为清醒趴卧";
                    Play(30, ExperienceState.Resting, "从睡眠缓慢恢复为清醒趴卧");
                    break;
                case InteractionEvent.LookLeft:
                case InteractionEvent.LookRight:
                case InteractionEvent.LookUp:
                case InteractionEvent.LookDown:
                case InteractionEvent.LookLeftUp:
                case InteractionEvent.LookLeftDown:
                case InteractionEvent.LookRightUp:
                case InteractionEvent.LookRightDown:
                case InteractionEvent.LookNeutral:
                    float lookX = 0f, lookY = 0f;
                    if (interaction == InteractionEvent.LookLeft || interaction == InteractionEvent.LookLeftUp ||
                        interaction == InteractionEvent.LookLeftDown) lookX = -.75f;
                    if (interaction == InteractionEvent.LookRight || interaction == InteractionEvent.LookRightUp ||
                        interaction == InteractionEvent.LookRightDown) lookX = .75f;
                    if (interaction == InteractionEvent.LookUp || interaction == InteractionEvent.LookLeftUp ||
                        interaction == InteractionEvent.LookRightUp) lookY = .72f;
                    if (interaction == InteractionEvent.LookDown || interaction == InteractionEvent.LookLeftDown ||
                        interaction == InteractionEvent.LookRightDown) lookY = -.62f;
                    perceived = "目标位于观察区域 " + interaction;
                    interpreted = "使用程序化头颈附加层保持身体姿态并定向注视";
                    if (sensors != null) sensors.SubmitFaceTarget(true, lookX, lookY, .98f, inputSource);
                    if (ownerTarget != null) ownerTarget.SetOwnerObservation(true, new Vector2(lookX, lookY));
                    Play(15, ExperienceState.Listening, "保持警觉站姿并看向目标方向");
                    break;
                case InteractionEvent.WalkBack:
                case InteractionEvent.SlowCurveLeft:
                case InteractionEvent.SlowCurveRight:
                case InteractionEvent.WalkCurveLeft:
                case InteractionEvent.WalkCurveRight:
                case InteractionEvent.TrotLeft:
                case InteractionEvent.TrotRight:
                case InteractionEvent.RunLeft:
                case InteractionEvent.RunRight:
                case InteractionEvent.SneakLeft:
                case InteractionEvent.SneakRight:
                case InteractionEvent.Sprint:
                case InteractionEvent.SprintLeft:
                case InteractionEvent.SprintRight:
                    int directionalMotion = 31 + ((int)interaction - (int)InteractionEvent.WalkBack);
                    asleep = false;
                    perceived = "收到方向与速度组合移动请求";
                    interpreted = "选择对应的后退、弧线或快速移动循环";
                    Play(directionalMotion, ExperienceState.Following, "执行 " + interaction + " 移动动作");
                    QueueMotion(interaction == InteractionEvent.Sprint || interaction == InteractionEvent.SprintLeft ||
                        interaction == InteractionEvent.SprintRight ? 1.6f : 2.4f,
                        0, ExperienceState.Idle, "完成方向移动后恢复自然站立");
                    break;
                case InteractionEvent.MovingTurnLeft:
                case InteractionEvent.MovingTurnRight:
                    asleep = false;
                    perceived = "移动过程中需要改变行进方向";
                    interpreted = "使用带位移轨迹的九十度转向";
                    Play(interaction == InteractionEvent.MovingTurnLeft ? 45 : 46,
                        ExperienceState.Following,
                        interaction == InteractionEvent.MovingTurnLeft ? "移动中向左转弯" : "移动中向右转弯");
                    break;
                case InteractionEvent.JumpUp:
                case InteractionEvent.JumpDown:
                case InteractionEvent.RunningJump:
                case InteractionEvent.TrottingJump:
                case InteractionEvent.LongJump:
                    int jumpMotion = 47 + ((int)interaction - (int)InteractionEvent.JumpUp);
                    asleep = false;
                    perceived = "检测到带空间方向的跳跃请求";
                    interpreted = "选择对应起跳、空中与落地动作";
                    Play(jumpMotion, ExperienceState.Playing, "执行 " + interaction + " 跳跃动作");
                    break;
                case InteractionEvent.EatAlternate:
                    perceived = "进食持续一段时间";
                    interpreted = "切换进食循环，减少机械重复";
                    Play(52, ExperienceState.Engaged, "切换到第二种进食动作");
                    break;
                case InteractionEvent.StandEatOne:
                case InteractionEvent.StandEatTwo:
                    perceived = "食物位于较高或不同位置";
                    interpreted = "采用站姿进食变化";
                    Play(interaction == InteractionEvent.StandEatOne ? 53 : 54,
                        ExperienceState.Engaged, "站立状态下进行食物互动");
                    break;
                case InteractionEvent.StandDrink:
                    perceived = "检测到站姿饮水场景";
                    interpreted = "采用另一种饮水姿态";
                    Play(55, ExperienceState.Engaged, "站立状态下饮水");
                    break;
                case InteractionEvent.Urinate:
                    asleep = false;
                    perceived = "生理排泄需求达到触发条件";
                    interpreted = "进入低频、私密的生活行为";
                    Play(56, ExperienceState.Engaged, "完成一次自然排泄动作");
                    break;
            }

            if (emotion != null) emotion.Synchronize(asleep, personPresent);
            if (sensors != null && !inputSource.StartsWith("网关"))
            {
                if (interaction == InteractionEvent.Approach)
                {
                    sensors.SubmitToF(.75f, inputSource);
                    sensors.SubmitFaceTarget(true, 0f, 0f, .96f, inputSource);
                }
                else if (interaction == InteractionEvent.Leave) sensors.ClearPresence(inputSource);
                else if (interaction == InteractionEvent.CallName)
                    sensors.SubmitMicrophone(.82f, true, .98f, inputSource);
                else if (interaction == InteractionEvent.SuddenSound)
                    sensors.SubmitMicrophone(.93f, false, 0f, inputSource);
                else if (interaction == InteractionEvent.ShortTouch || interaction == InteractionEvent.LongTouch ||
                         interaction == InteractionEvent.DoubleTouch || interaction == InteractionEvent.RepeatedTouch)
                    sensors.SubmitTouch("body", interaction == InteractionEvent.ShortTouch ? .55f : .92f, inputSource);
            }
            AddLog(interaction + " → " + response);
        }

        public void ObservePresence(bool present)
        {
            if (personPresent && !present) awaySince = Time.time;
            personPresent = present;
            if (emotion != null) emotion.Synchronize(asleep, personPresent);
        }

        private void ResetExperience()
        {
            ClearSequence();
            if (coordinator != null) coordinator.ResetDecision();
            personPresent = true;
            asleep = false;
            awaySince = -100f;
            recentNameCalls = 0;
            storyEnabled = false;
            if (emotion != null) emotion.ResetSession();
            if (locomotion != null) locomotion.ResetPosition(initialPetPosition, initialPetRotation);
            perceived = "体验状态已复位";
            interpreted = "回到默认自然待机";
            source = "键盘 R / 复位按钮";
            Play(0, ExperienceState.Idle, "自然站立，等待互动");
            lastInteractionAt = Time.time;
            ScheduleNextAutonomy(12f);
        }

        private void ToggleStory()
        {
            storyEnabled = !storyEnabled;
            storyStep = 0;
            nextStoryAt = Time.time + .5f;
            AddLog(storyEnabled ? "自动体验流程已开启" : "自动体验流程已暂停");
        }

        private void AddLog(string message)
        {
            log.Enqueue(DateTime.Now.ToString("HH:mm:ss") + "  " + message);
            while (log.Count > 6) log.Dequeue();
        }

        private bool EventButton(string label, InteractionEvent interaction, float height = 29f)
        {
            if (!GUILayout.Button(label, GUILayout.Height(height))) return false;
            Dispatch(interaction);
            return true;
        }

        private void BeginButtonRow()
        {
            GUILayout.BeginHorizontal();
        }

        private void EndButtonRow()
        {
            GUILayout.EndHorizontal();
        }

        private void OnGUI()
        {
            if (!showControlPanel || pet == null) return;
            if (titleStyle == null)
            {
                titleStyle = new GUIStyle(GUI.skin.label) { fontSize = 21, fontStyle = FontStyle.Bold };
                headingStyle = new GUIStyle(GUI.skin.label) { fontSize = 15, fontStyle = FontStyle.Bold };
                bodyStyle = new GUIStyle(GUI.skin.label) { fontSize = 12, wordWrap = true };
                strongStyle = new GUIStyle(GUI.skin.label) { fontSize = 13, fontStyle = FontStyle.Bold, wordWrap = true };
            }

            float panelWidth = Mathf.Min(430f, Screen.width * .42f);
            GUILayout.BeginArea(new Rect(Screen.width - panelWidth - 14f, 14f, panelWidth, Screen.height - 28f), GUI.skin.box);
            panelScroll = GUILayout.BeginScrollView(panelScroll);
            GUILayout.Label("MyPet · 可交互体验 Demo", titleStyle);
            GUILayout.Label("输入模拟 → 事件理解 → 连续动作反应", bodyStyle);

            GUILayout.BeginVertical(GUI.skin.box);
            GUILayout.Label("当前状态：" + state + "   动作：" + pet.CurrentMotionLabel, strongStyle);
            GUILayout.Label("输入来源：" + source, bodyStyle);
            GUILayout.Label("感知：" + perceived, bodyStyle);
            GUILayout.Label("理解：" + interpreted, bodyStyle);
            GUILayout.Label("回应：" + response, bodyStyle);
            if (emotion != null)
            {
                GUILayout.Label("持续情绪：" + emotion.MoodLabel, strongStyle);
                GUILayout.Label(string.Format("精力 {0:0}% · 兴奋 {1:0}% · 注意 {2:0}% · 亲密 {3:0}% · 好奇 {4:0}% · 被打扰 {5:0}%",
                    emotion.energy * 100f, emotion.excitement * 100f, emotion.attention * 100f,
                    emotion.affinity * 100f, emotion.curiosity * 100f, emotion.disturbance * 100f), bodyStyle);
            }
            if (microMotion != null && microMotion.CurrentAction != PetMicroMotionController.MicroAction.None)
                GUILayout.Label("微动作：" + microMotion.CurrentActionLabel, bodyStyle);
            if (locomotion != null)
                GUILayout.Label("移动：" + locomotion.StatusLabel, bodyStyle);
            GUILayout.EndVertical();

            BeginButtonRow();
            if (GUILayout.Button(storyEnabled ? "■ 暂停一键演示" : "▶ 一键自动演示", GUILayout.Height(34))) ToggleStory();
            if (GUILayout.Button(autonomyEnabled ? "● 自主陪伴" : "○ 自主陪伴", GUILayout.Height(34)))
                autonomyEnabled = !autonomyEnabled;
            if (GUILayout.Button("复位", GUILayout.Height(34))) ResetExperience();
            EndButtonRow();

            if (coordinator != null) coordinator.DrawSettings(bodyStyle);

            GUILayout.Label("存在与声音", headingStyle);
            BeginButtonRow();
            EventButton("A 靠近", InteractionEvent.Approach);
            EventButton("L 离开", InteractionEvent.Leave);
            EventButton("N 呼叫名字", InteractionEvent.CallName);
            EndButtonRow();
            BeginButtonRow();
            EventButton("V 突发声音", InteractionEvent.SuddenSound);
            EventButton("U 未识别语音", InteractionEvent.UnknownSpeech);
            EventButton("欢迎回家", InteractionEvent.WelcomeHome);
            EndButtonRow();

            GUILayout.Label("触摸（也可在模型区域单击/长按/双击）", headingStyle);
            BeginButtonRow();
            EventButton("短触摸", InteractionEvent.ShortTouch);
            EventButton("长触摸", InteractionEvent.LongTouch);
            EventButton("双触摸", InteractionEvent.DoubleTouch);
            EventButton("连续触摸", InteractionEvent.RepeatedTouch);
            EndButtonRow();

            GUILayout.Label("手势与视线", headingStyle);
            BeginButtonRow();
            EventButton("1 挥手", InteractionEvent.Wave);
            EventButton("2 招手", InteractionEvent.Beckon);
            EventButton("3 停止", InteractionEvent.OpenPalm);
            EndButtonRow();
            BeginButtonRow();
            EventButton("4 指左", InteractionEvent.PointLeft);
            EventButton("5 指右", InteractionEvent.PointRight);
            EventButton("6 手靠近", InteractionEvent.HandApproach);
            EventButton("7 手撤回", InteractionEvent.HandWithdraw);
            EndButtonRow();
            GUILayout.Label("鼠标位置模拟主人视线目标；中键拖动调整视窗、滚轮缩放、C 复位视窗；右键地面指定行走位置，Shift+右键跑动。", bodyStyle);

            GUILayout.Label("14 项标准体验动作", headingStyle);
            BeginButtonRow();
            EventButton("站立", InteractionEvent.NaturalStand);
            EventButton("趴下", InteractionEvent.LieDown);
            EventButton("睡眠", InteractionEvent.Sleep);
            EventButton("行走", InteractionEvent.Walk);
            EventButton("跑动", InteractionEvent.Run);
            EventButton("跳跃", InteractionEvent.Jump);
            EndButtonRow();
            BeginButtonRow();
            EventButton("名字反应", InteractionEvent.CallName);
            EventButton("方向注意", InteractionEvent.PointLeft);
            EventButton("靠近倾听", InteractionEvent.Beckon);
            EndButtonRow();
            BeginButtonRow();
            EventButton("欢迎", InteractionEvent.WelcomeHome);
            EventButton("Q 安静陪伴", InteractionEvent.QuietCompanion);
            EventButton("Z 疲倦入睡", InteractionEvent.TiredToSleep);
            EventButton("探头查看", InteractionEvent.PeekCheckIn);
            EventButton("M 特殊时刻", InteractionEvent.SpecialMoment);
            EndButtonRow();

            GUILayout.Label("补充生活行为", headingStyle);
            BeginButtonRow();
            EventButton("进食", InteractionEvent.Eat);
            EventButton("饮水", InteractionEvent.Drink);
            EventButton("X 唤醒", InteractionEvent.Wake);
            EndButtonRow();

            GUILayout.Label("扩展姿态与转换", headingStyle);
            BeginButtonRow();
            EventButton("端坐观察", InteractionEvent.SitObserve);
            EventButton("放松坐姿", InteractionEvent.SitRelaxed);
            EventButton("清醒趴卧", InteractionEvent.LieAwake);
            EventButton("侧卧休息", InteractionEvent.SideRest);
            EndButtonRow();
            BeginButtonRow();
            EventButton("卧→坐", InteractionEvent.LieToSit);
            EventButton("坐→睡", InteractionEvent.SitToSleep);
            EventButton("睡→卧", InteractionEvent.SleepToLie);
            EndButtonRow();

            GUILayout.Label("八方向观察", headingStyle);
            BeginButtonRow();
            EventButton("左上", InteractionEvent.LookLeftUp);
            EventButton("上", InteractionEvent.LookUp);
            EventButton("右上", InteractionEvent.LookRightUp);
            EndButtonRow();
            BeginButtonRow();
            EventButton("左", InteractionEvent.LookLeft);
            EventButton("居中", InteractionEvent.LookNeutral);
            EventButton("右", InteractionEvent.LookRight);
            EndButtonRow();
            BeginButtonRow();
            EventButton("左下", InteractionEvent.LookLeftDown);
            EventButton("下", InteractionEvent.LookDown);
            EventButton("右下", InteractionEvent.LookRightDown);
            EndButtonRow();

            GUILayout.Label("扩展移动", headingStyle);
            BeginButtonRow();
            EventButton("后退", InteractionEvent.WalkBack);
            EventButton("慢走左弧", InteractionEvent.SlowCurveLeft);
            EventButton("慢走右弧", InteractionEvent.SlowCurveRight);
            EndButtonRow();
            BeginButtonRow();
            EventButton("行走左弧", InteractionEvent.WalkCurveLeft);
            EventButton("行走右弧", InteractionEvent.WalkCurveRight);
            EventButton("移动左转", InteractionEvent.MovingTurnLeft);
            EventButton("移动右转", InteractionEvent.MovingTurnRight);
            EndButtonRow();
            BeginButtonRow();
            EventButton("小跑左", InteractionEvent.TrotLeft);
            EventButton("小跑右", InteractionEvent.TrotRight);
            EventButton("跑动左", InteractionEvent.RunLeft);
            EventButton("跑动右", InteractionEvent.RunRight);
            EndButtonRow();
            BeginButtonRow();
            EventButton("潜行左", InteractionEvent.SneakLeft);
            EventButton("潜行右", InteractionEvent.SneakRight);
            EventButton("冲刺", InteractionEvent.Sprint);
            EndButtonRow();
            BeginButtonRow();
            EventButton("冲刺左", InteractionEvent.SprintLeft);
            EventButton("冲刺右", InteractionEvent.SprintRight);
            EndButtonRow();

            GUILayout.Label("空间跳跃", headingStyle);
            BeginButtonRow();
            EventButton("向上跳", InteractionEvent.JumpUp);
            EventButton("向下跳", InteractionEvent.JumpDown);
            EventButton("奔跑跳", InteractionEvent.RunningJump);
            EventButton("小跑跳", InteractionEvent.TrottingJump);
            EventButton("长距离跳", InteractionEvent.LongJump);
            EndButtonRow();

            GUILayout.Label("生活行为变化", headingStyle);
            BeginButtonRow();
            EventButton("进食变化", InteractionEvent.EatAlternate);
            EventButton("站立进食 1", InteractionEvent.StandEatOne);
            EventButton("站立进食 2", InteractionEvent.StandEatTwo);
            EventButton("站立饮水", InteractionEvent.StandDrink);
            EventButton("排泄", InteractionEvent.Urinate);
            EndButtonRow();

            GUILayout.Label("最近事件", headingStyle);
            foreach (string line in log) GUILayout.Label(line, bodyStyle);
            GUILayout.Space(4f);
            GUILayout.Label("快捷键：A/L 靠近离开 · N 呼名 · 1–7 手势 · Q 陪伴 · Z/X 睡眠唤醒 · M 特殊 · 中键调整视窗/滚轮缩放/C 复位 · 右键移动/Shift+右键跑动 · F1 自动演示 · R 复位", bodyStyle);
            GUILayout.EndScrollView();
            GUILayout.EndArea();

            if (personPresent)
            {
                float markerX = Mathf.Clamp(Input.mousePosition.x, 20f, Screen.width - panelWidth - 35f);
                float markerY = Mathf.Clamp(Screen.height - Input.mousePosition.y, 50f, Screen.height - 40f);
                GUI.Box(new Rect(markerX - 35f, markerY - 14f, 70f, 28f), "关注目标");
            }

            GUILayout.BeginArea(new Rect(14f, 14f, Mathf.Min(330f, Screen.width * .28f), 126f), GUI.skin.box);
            GUILayout.Label("体验覆盖", headingStyle);
            GUILayout.Label("存在 · 注视 · 语音 · 触摸 · 手势 · 陪伴 · 作息 · 主动行为", bodyStyle);
            GUILayout.Label("当前输入为键盘/鼠标模拟；后续硬件只需调用同一事件入口。", bodyStyle);
            GUILayout.EndArea();
        }
    }
}
