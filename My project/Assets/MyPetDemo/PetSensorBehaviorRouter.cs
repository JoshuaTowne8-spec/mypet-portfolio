using System;
using System.Collections.Generic;
using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Converts normalized sensor events into the existing unified behavior queue.
    /// A short grace period lets a gateway/LLM plan win; local rules are the offline fallback.
    /// </summary>
    public sealed class PetSensorBehaviorRouter : MonoBehaviour
    {
        private sealed class PendingRule
        {
            public PetExperienceDemo.InteractionEvent interaction;
            public PetSensorHub.SensorEvent sensorEvent;
            public float executeAt;
            public int acceptedPlanSnapshot;
            public int id;
        }

        public PetSensorHub sensors;
        public PetExperienceDemo experience;
        public PetLLMActionBridge llmBridge;
        public bool localRulesEnabled = true;
        public bool waitForGatewayPlan = true;
        [Min(0f)] public float gatewayGraceSeconds = .65f;
        [Min(.1f)] public float repeatedEventCooldown = 1.2f;

        public string LastLocalRule { get; private set; } = "waiting";

        private readonly List<PendingRule> pending = new List<PendingRule>();
        private readonly Dictionary<PetExperienceDemo.InteractionEvent, float> lastDispatched =
            new Dictionary<PetExperienceDemo.InteractionEvent, float>();
        private int nextId;
        private bool subscribed;

        private void Awake() => ResolveReferences();

        private void OnEnable()
        {
            ResolveReferences();
            Subscribe();
        }

        private void Start()
        {
            ResolveReferences();
            Subscribe();
        }

        private void ResolveReferences()
        {
            if (sensors == null) sensors = GetComponent<PetSensorHub>();
            if (experience == null) experience = GetComponent<PetExperienceDemo>();
            if (llmBridge == null) llmBridge = GetComponent<PetLLMActionBridge>();
        }

        private void Subscribe()
        {
            if (subscribed || sensors == null) return;
            sensors.NormalizedEvent += OnSensorEvent;
            subscribed = true;
        }

        private void OnSensorEvent(PetSensorHub.SensorEvent sensorEvent)
        {
            if (!localRulesEnabled || !TryMap(sensorEvent.kind, out var interaction)) return;
            int snapshot = llmBridge != null ? llmBridge.AcceptedPlans : 0;
            // This list is only a short grace-period fallback. Keeping older
            // fallbacks would replay history after the owner has already moved on.
            pending.Clear();
            pending.Add(new PendingRule
            {
                interaction = interaction,
                sensorEvent = sensorEvent,
                executeAt = Time.unscaledTime + (waitForGatewayPlan ? gatewayGraceSeconds : 0f),
                acceptedPlanSnapshot = snapshot,
                id = ++nextId
            });
        }

        private void Update()
        {
            if (!localRulesEnabled || experience == null || experience.coordinator == null) return;
            for (int i = pending.Count - 1; i >= 0; i--)
            {
                PendingRule rule = pending[i];
                if (Time.unscaledTime < rule.executeAt) continue;
                pending.RemoveAt(i);

                if (waitForGatewayPlan && llmBridge != null &&
                    llmBridge.AcceptedPlans > rule.acceptedPlanSnapshot)
                    continue;

                if (lastDispatched.TryGetValue(rule.interaction, out float lastAt) &&
                    Time.unscaledTime - lastAt < repeatedEventCooldown)
                    continue;

                string source = "本地传感器 · " + rule.sensorEvent.kind;
                bool accepted = experience.coordinator.Submit(rule.interaction, source,
                    Mathf.Clamp01(Mathf.Max(.55f, rule.sensorEvent.value)),
                    "sensor-local-" + rule.id, 1.25f);
                if (!accepted) continue;
                lastDispatched[rule.interaction] = Time.unscaledTime;
                LastLocalRule = rule.sensorEvent.kind + " → " + rule.interaction;
                Debug.Log("MYPET_LOCAL_SENSOR_RULE " + LastLocalRule);
            }
        }

        private static bool TryMap(PetSensorHub.SensorEventKind kind,
            out PetExperienceDemo.InteractionEvent interaction)
        {
            switch (kind)
            {
                case PetSensorHub.SensorEventKind.TouchStart:
                    interaction = PetExperienceDemo.InteractionEvent.ShortTouch;
                    return true;
                case PetSensorHub.SensorEventKind.TouchHold:
                    interaction = PetExperienceDemo.InteractionEvent.LongTouch;
                    return true;
                case PetSensorHub.SensorEventKind.OwnerApproaching:
                case PetSensorHub.SensorEventKind.OwnerNear:
                    interaction = PetExperienceDemo.InteractionEvent.Approach;
                    return true;
                case PetSensorHub.SensorEventKind.OwnerLeaving:
                    interaction = PetExperienceDemo.InteractionEvent.Leave;
                    return true;
                case PetSensorHub.SensorEventKind.LoudSound:
                    interaction = PetExperienceDemo.InteractionEvent.SuddenSound;
                    return true;
                case PetSensorHub.SensorEventKind.SoundDetected:
                    interaction = PetExperienceDemo.InteractionEvent.UnknownSpeech;
                    return true;
                default:
                    interaction = default;
                    return false;
            }
        }

        private void OnDisable()
        {
            if (subscribed && sensors != null) sensors.NormalizedEvent -= OnSensorEvent;
            subscribed = false;
            pending.Clear();
        }
    }
}
