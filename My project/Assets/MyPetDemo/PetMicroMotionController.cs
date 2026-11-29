using System;
using System.Collections.Generic;
using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Procedural animation layer evaluated after the imported Animalia clips.
    /// The current target mesh has no eyeball, eyelid, ear, jaw or tongue weights,
    /// so this controller deliberately excludes blinking/eye motion and uses safe
    /// head-and-body silhouettes for mouth-related actions.
    /// </summary>
    [DefaultExecutionOrder(200)]
    public sealed class PetMicroMotionController : MonoBehaviour
    {
        public enum MicroAction
        {
            None,
            LickMuzzle,
            LickPaw,
            ShakeFur,
            Yawn
        }

        public Animator animator;
        public Pet14DemoController pet;
        public PetEmotionModel emotion;
        public bool ambientEnabled = true;
        public bool breathingEnabled = true;
        public bool tailEnabled = true;
        public bool headScanEnabled = true;
        public bool automaticCareActions = true;

        public MicroAction CurrentAction { get; private set; }
        public string CurrentActionLabel => ActionLabel(CurrentAction);

        private readonly Dictionary<string, Transform> bones = new Dictionary<string, Transform>();
        private Transform chest;
        private Transform spine2;
        private Transform neck2;
        private Transform neck4;
        private Transform head;
        private Transform jaw;
        private Transform leftFront1;
        private Transform leftFront2;
        private Transform leftFront3;
        private Transform leftFrontAnkle;
        private Transform[] tail;
        private float actionStarted;
        private float actionDuration;
        private float nextCareActionAt;
        private float scanSeed;

        private void Start()
        {
            if (pet == null) pet = GetComponent<Pet14DemoController>();
            if (emotion == null) emotion = GetComponent<PetEmotionModel>();
            if (animator == null && pet != null) animator = pet.animator;
            ResolveBones();
            scanSeed = UnityEngine.Random.Range(0f, 100f);
            nextCareActionAt = Time.time + UnityEngine.Random.Range(18f, 30f);
        }

        private void Update()
        {
            if (CurrentAction != MicroAction.None && Time.time >= actionStarted + actionDuration)
                CurrentAction = MicroAction.None;

            if (!automaticCareActions || CurrentAction != MicroAction.None || Time.time < nextCareActionAt)
                return;

            bool quietPose = pet == null || pet.CurrentMotionIndex == 0 || pet.CurrentMotionIndex == 14 ||
                             pet.CurrentMotionIndex == 15;
            if (quietPose && UnityEngine.Random.value < .72f)
            {
                var choices = new[] { MicroAction.LickMuzzle, MicroAction.LickPaw, MicroAction.ShakeFur };
                Trigger(choices[UnityEngine.Random.Range(0, choices.Length)]);
            }
            nextCareActionAt = Time.time + UnityEngine.Random.Range(22f, 40f);
        }

        private void LateUpdate()
        {
            if (animator == null) return;
            ApplyAmbient();
            ApplyCurrentAction();
        }

        public void TriggerLickMuzzle() => Trigger(MicroAction.LickMuzzle);
        public void TriggerLickPaw() => Trigger(MicroAction.LickPaw);
        public void TriggerShakeFur() => Trigger(MicroAction.ShakeFur);
        public void TriggerYawn() => Trigger(MicroAction.Yawn);

        public void Trigger(MicroAction action)
        {
            if (action == MicroAction.None) return;
            CurrentAction = action;
            actionStarted = Time.time;
            actionDuration = action == MicroAction.LickMuzzle ? 1.35f :
                action == MicroAction.LickPaw ? 2.8f :
                action == MicroAction.ShakeFur ? 1.15f : 2.7f;
            nextCareActionAt = Time.time + actionDuration + UnityEngine.Random.Range(20f, 36f);
        }

        private void ResolveBones()
        {
            bones.Clear();
            if (animator == null) return;
            foreach (var transform in animator.GetComponentsInChildren<Transform>(true))
                if (!bones.ContainsKey(transform.name)) bones.Add(transform.name, transform);
            bones.TryGetValue("RigChest", out chest);
            bones.TryGetValue("RigSpine2", out spine2);
            bones.TryGetValue("RigNeck2", out neck2);
            bones.TryGetValue("RigNeck4", out neck4);
            bones.TryGetValue("RigHead", out head);
            bones.TryGetValue("RigJaw1", out jaw);
            bones.TryGetValue("RigLFLeg1", out leftFront1);
            bones.TryGetValue("RigLFLeg2", out leftFront2);
            bones.TryGetValue("RigLFLeg3", out leftFront3);
            bones.TryGetValue("RigLFLegAnkle", out leftFrontAnkle);
            tail = new Transform[6];
            for (int i = 0; i < tail.Length; i++) bones.TryGetValue("RigTail" + (i + 1), out tail[i]);
        }

        private void ApplyAmbient()
        {
            if (!ambientEnabled) return;
            float activity = emotion != null ? emotion.AmbientActivity : .5f;
            bool sleeping = emotion != null && emotion.IsSleeping;
            float breathSpeed = sleeping ? 1.05f : 1.7f;
            float breath = Mathf.Sin(Time.time * breathSpeed * Mathf.PI * 2f);
            if (breathingEnabled)
            {
                Rotate(spine2, new Vector3(0f, breath * .28f, breath * .16f));
                Rotate(chest, new Vector3(breath * .32f, 0f, -breath * .22f));
            }

            bool quietPose = pet == null || pet.CurrentMotionIndex == 0 || pet.CurrentMotionIndex == 2 ||
                             pet.CurrentMotionIndex == 14 || pet.CurrentMotionIndex == 15;
            if (tailEnabled && tail != null && quietPose)
            {
                float tailActivity = emotion != null ? emotion.TailActivity : .35f;
                for (int i = 0; i < tail.Length; i++)
                {
                    float wave = Mathf.Sin(Time.time * Mathf.Lerp(.7f, 1.8f, tailActivity) + i * .52f);
                    float tip = (i + 1f) / tail.Length;
                    Rotate(tail[i], new Vector3(0f, wave * tailActivity * tip * 1.8f,
                        wave * tailActivity * tip * 2.4f));
                }
            }

            if (headScanEnabled && quietPose && CurrentAction == MicroAction.None && !sleeping)
            {
                float slow = Mathf.PerlinNoise(scanSeed, Time.time * .055f) * 2f - 1f;
                float nod = Mathf.PerlinNoise(scanSeed + 13f, Time.time * .045f) * 2f - 1f;
                Rotate(neck4, new Vector3(nod * 1.1f * activity, slow * 1.8f * activity, 0f));
                Rotate(head, new Vector3(nod * .7f * activity, slow * 1.2f * activity, 0f));
            }
        }

        private void ApplyCurrentAction()
        {
            if (CurrentAction == MicroAction.None) return;
            float t = Mathf.Clamp01((Time.time - actionStarted) / Mathf.Max(.01f, actionDuration));
            float envelope = Mathf.Sin(t * Mathf.PI);
            switch (CurrentAction)
            {
                case MicroAction.LickMuzzle:
                    float lick = Mathf.Sin(t * Mathf.PI * 6f) * envelope;
                    Rotate(neck4, new Vector3(5f * envelope, 2.8f * lick, -2f * envelope));
                    Rotate(head, new Vector3(7f * envelope, 4.5f * lick, 2.2f * lick));
                    Rotate(jaw, new Vector3(5f * Mathf.Max(0f, lick), 0f, 0f));
                    break;
                case MicroAction.LickPaw:
                    float pawLick = Mathf.Sin(t * Mathf.PI * 8f) * envelope;
                    Rotate(chest, new Vector3(3f * envelope, 0f, 2f * envelope));
                    Rotate(neck2, new Vector3(8f * envelope, -5f * envelope, 0f));
                    Rotate(neck4, new Vector3(14f * envelope, -8f * envelope, 3f * pawLick));
                    Rotate(head, new Vector3(10f * envelope, -5f * envelope, 4f * pawLick));
                    Rotate(leftFront1, new Vector3(-18f * envelope, 5f * envelope, -4f * envelope));
                    Rotate(leftFront2, new Vector3(28f * envelope, 0f, 0f));
                    Rotate(leftFront3, new Vector3(-22f * envelope, 0f, 0f));
                    Rotate(leftFrontAnkle, new Vector3(10f * envelope, 0f, 0f));
                    break;
                case MicroAction.ShakeFur:
                    float shake = Mathf.Sin(t * Mathf.PI * 18f) * envelope;
                    Rotate(spine2, new Vector3(0f, shake * 4f, shake * 2.2f));
                    Rotate(chest, new Vector3(0f, -shake * 5f, shake * 2.8f));
                    Rotate(neck2, new Vector3(0f, shake * 6f, -shake * 3f));
                    Rotate(neck4, new Vector3(0f, -shake * 8f, shake * 4f));
                    Rotate(head, new Vector3(0f, shake * 10f, -shake * 6f));
                    for (int i = 0; i < tail.Length; i++)
                        Rotate(tail[i], new Vector3(0f, shake * (i + 1) * .8f, -shake * (i + 1) * .45f));
                    break;
                case MicroAction.Yawn:
                    float open = Mathf.SmoothStep(0f, 1f, Mathf.Sin(t * Mathf.PI));
                    Rotate(chest, new Vector3(-3f * open, 0f, 0f));
                    Rotate(neck2, new Vector3(-8f * open, 0f, 0f));
                    Rotate(neck4, new Vector3(-13f * open, 0f, 0f));
                    Rotate(head, new Vector3(-10f * open, 0f, 0f));
                    Rotate(jaw, new Vector3(14f * open, 0f, 0f));
                    break;
            }
        }

        private static void Rotate(Transform bone, Vector3 localEuler)
        {
            if (bone == null) return;
            bone.localRotation *= Quaternion.Euler(localEuler);
        }

        private static string ActionLabel(MicroAction action)
        {
            switch (action)
            {
                case MicroAction.LickMuzzle: return "舔嘴（无舌头代理）";
                case MicroAction.LickPaw: return "舔爪（轮廓动作）";
                case MicroAction.ShakeFur: return "抖毛";
                case MicroAction.Yawn: return "伸展哈欠（无张嘴代理）";
                default: return "无";
            }
        }
    }
}
