using System;
using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Animalia turn clips are in-place. This component rotates the character root
    /// over the same clip duration so a turn is real relative to the Pet Box floor.
    /// </summary>
    [DefaultExecutionOrder(70)]
    public sealed class PetGroundTurnController : MonoBehaviour
    {
        public Pet14DemoController pet;
        public PetLocomotionController locomotion;
        public Transform actorRoot;
        public int turnLeftMotion = 19;
        public int turnRightMotion = 20;
        public float manualTurnDegrees = 90f;
        public float maxPivotCorrection = .16f;

        public bool IsTurning { get; private set; }
        public bool LastTurnWasAttention { get; private set; }
        public event Action TurnSettled;

        private Quaternion startRotation;
        private Quaternion targetRotation;
        private Vector3 startPosition;
        private float signedTurnDegrees;
        private float turnStartedAt;
        private float turnDuration;
        private bool suppressMotionEvent;
        private readonly Transform[] paws = new Transform[4];
        private int supportPhase = -1;
        private Vector3 supportAnchor;
        private Action completionCallback;

        private static readonly float[] LeftTimes = { 0f, .04f, .12f, .26f, .40f, .54f, .68f, .82f, 1f };
        private static readonly float[] LeftProgress = { 0f, .01f, .10f, .32f, .54f, .74f, .90f, 1f, 1f };
        private static readonly float[] RightTimes = { 0f, .04f, .12f, .27f, .42f, .56f, .70f, .84f, 1f };
        private static readonly float[] RightProgress = { 0f, .01f, .11f, .34f, .57f, .77f, .92f, 1f, 1f };

        private void Awake()
        {
            if (pet == null) pet = GetComponent<Pet14DemoController>();
            if (locomotion == null) locomotion = GetComponent<PetLocomotionController>();
            if (actorRoot == null && pet != null && pet.animator != null)
                actorRoot = pet.animator.transform;
            ResolvePaws();
        }

        private void OnEnable()
        {
            if (pet == null) pet = GetComponent<Pet14DemoController>();
            if (pet != null) pet.MotionPlayed += OnMotionPlayed;
        }

        private void OnDisable()
        {
            if (pet != null) pet.MotionPlayed -= OnMotionPlayed;
        }

        private void LateUpdate()
        {
            if (!IsTurning || actorRoot == null) return;
            if (locomotion != null && locomotion.IsMoving)
            {
                IsTurning = false;
                return;
            }

            float t = Mathf.Clamp01((Time.time - turnStartedAt) / Mathf.Max(.05f, turnDuration));
            int phase = SupportPhase(t);
            Transform support = SupportPaw(phase, signedTurnDegrees < 0f);
            if (phase != supportPhase)
            {
                supportPhase = phase;
                if (support != null) supportAnchor = support.position;
            }

            float progress = EvaluateFootSyncedProgress(t, signedTurnDegrees < 0f);
            actorRoot.rotation = Quaternion.AngleAxis(signedTurnDegrees * progress, Vector3.up) * startRotation;
            ApplySupportPawCorrection(support);
            if (t < 1f) return;

            actorRoot.rotation = targetRotation;
            IsTurning = false;
            Debug.Log(string.Format("PET_GROUND_TURN_SETTLED rotationY={0:0.0}",
                actorRoot.eulerAngles.y));
            TurnSettled?.Invoke();
            Action completed = completionCallback;
            completionCallback = null;
            completed?.Invoke();
        }

        public void RequestAttentionTurn(float signedDegrees)
        {
            if (actorRoot == null || pet == null || IsTurning) return;
            float amount = Mathf.Clamp(Mathf.Abs(signedDegrees), 25f, 60f);
            int motion = signedDegrees < 0f ? turnLeftMotion : turnRightMotion;
            LastTurnWasAttention = true;
            suppressMotionEvent = true;
            pet.Play(motion, false);
            BeginTurn(Mathf.Sign(signedDegrees) * amount, MotionDuration(motion));
        }

        public bool RequestCommandTurn(float signedDegrees, Action onSettled = null)
        {
            if (actorRoot == null || pet == null || IsTurning) return false;
            if (Mathf.Abs(signedDegrees) < 2f)
            {
                onSettled?.Invoke();
                return true;
            }
            float amount = Mathf.Sign(signedDegrees) * Mathf.Clamp(Mathf.Abs(signedDegrees), 10f, 90f);
            int motion = amount < 0f ? turnLeftMotion : turnRightMotion;
            LastTurnWasAttention = false;
            suppressMotionEvent = true;
            pet.Play(motion, false);
            BeginTurn(amount, MotionDuration(motion), onSettled);
            return true;
        }

        private void OnMotionPlayed(int index, Pet14DemoController.Motion motion)
        {
            if (suppressMotionEvent)
            {
                suppressMotionEvent = false;
                return;
            }
            if (locomotion != null && locomotion.IsMoving) return;
            if (index != turnLeftMotion && index != turnRightMotion) return;
            LastTurnWasAttention = false;
            float signed = index == turnLeftMotion ? -manualTurnDegrees : manualTurnDegrees;
            BeginTurn(signed, motion != null && motion.clip != null ? motion.clip.length : 1.6f);
        }

        private void BeginTurn(float signedDegrees, float duration, Action onSettled = null)
        {
            startRotation = actorRoot.rotation;
            startPosition = actorRoot.position;
            signedTurnDegrees = signedDegrees;
            targetRotation = Quaternion.AngleAxis(signedDegrees, Vector3.up) * startRotation;
            turnStartedAt = Time.time;
            turnDuration = Mathf.Max(.35f, duration);
            completionCallback = onSettled;
            supportPhase = -1;
            IsTurning = true;
            Debug.Log(string.Format("PET_GROUND_TURN_BEGIN degrees={0:0.0} duration={1:0.00} profile=foot-synced",
                signedDegrees, turnDuration));
        }

        private void ResolvePaws()
        {
            if (actorRoot == null) return;
            string[] names = { "RigLFLegAnkle", "RigRFLegAnkle", "RigLBLegAnkle", "RigRBLegAnkle" };
            Transform[] all = actorRoot.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < names.Length; i++)
                foreach (Transform candidate in all)
                    if (candidate.name == names[i])
                    {
                        paws[i] = candidate;
                        break;
                    }
        }

        private Transform SupportPaw(int phase, bool leftTurn)
        {
            // Sampled Animalia contact order. Left: RF -> RB -> LF -> RF.
            // Right is the mirrored sequence: LF -> LB -> RF -> LF.
            int[] left = { 1, 3, 0, 1 };
            int[] right = { 0, 2, 1, 0 };
            int index = (leftTurn ? left : right)[Mathf.Clamp(phase, 0, 3)];
            return paws[index];
        }

        private static int SupportPhase(float t)
        {
            if (t < .27f) return 0;
            if (t < .48f) return 1;
            if (t < .70f) return 2;
            return 3;
        }

        private void ApplySupportPawCorrection(Transform support)
        {
            if (support == null) return;
            Vector3 correction = supportAnchor - support.position;
            correction.y = 0f;
            actorRoot.position += Vector3.ClampMagnitude(correction, .035f);
            Vector3 offset = actorRoot.position - startPosition;
            offset.y = 0f;
            if (offset.magnitude > maxPivotCorrection)
            {
                Vector3 vertical = Vector3.up * (actorRoot.position.y - startPosition.y);
                actorRoot.position = startPosition + Vector3.ClampMagnitude(offset, maxPivotCorrection) + vertical;
            }
        }

        private static float EvaluateFootSyncedProgress(float t, bool leftTurn)
        {
            float[] times = leftTurn ? LeftTimes : RightTimes;
            float[] values = leftTurn ? LeftProgress : RightProgress;
            for (int i = 1; i < times.Length; i++)
            {
                if (t > times[i]) continue;
                float u = Mathf.InverseLerp(times[i - 1], times[i], t);
                u = u * u * (3f - 2f * u);
                return Mathf.Lerp(values[i - 1], values[i], u);
            }
            return 1f;
        }

        private float MotionDuration(int index)
        {
            if (pet.motions == null || index < 0 || index >= pet.motions.Length ||
                pet.motions[index].clip == null) return 1.6f;
            return pet.motions[index].clip.length;
        }
    }
}
