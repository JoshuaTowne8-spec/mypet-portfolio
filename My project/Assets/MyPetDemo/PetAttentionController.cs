using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Adds owner tracking or quiet random looking after Animator evaluation. The
    /// motion policy prevents procedural head motion from fighting authored clips.
    /// </summary>
    [DefaultExecutionOrder(240)]
    public sealed class PetAttentionController : MonoBehaviour
    {
        public enum AttentionMode
        {
            Locked,
            OwnerTracking,
            RandomLook
        }

        [Header("References")]
        public Animator animator;
        public Pet14DemoController pet;
        public PetLocomotionController locomotion;
        public PetGroundTurnController groundTurn;
        public PetMicroMotionController microMotion;
        public PetOwnerTargetProvider ownerProvider;
        public PetBoxFrameController petBox;
        public Transform actorRoot;
        public Transform ownerLookTarget;

        [Header("Resolved Animalia bones")]
        public Transform neckLower;
        public Transform neckUpper;
        public Transform head;

        [Header("Limits")]
        public Vector3 modelForwardAxis = Vector3.left;
        public float maxYaw = 44f;
        public float maxLookUp = 32f;
        public float maxLookDown = 27f;
        public float trackingSpeed = 5f;
        public float blendSpeed = 3.5f;

        [Header("Bone distribution")]
        [Range(0f, 1f)] public float lowerNeckWeight = .20f;
        [Range(0f, 1f)] public float upperNeckWeight = .35f;
        [Range(0f, 1f)] public float headWeight = .45f;

        [Header("Natural random look")]
        public Vector2 randomInterval = new Vector2(3f, 10f);
        public Vector2 randomHold = new Vector2(.8f, 2.5f);
        public float randomYaw = 18f;
        public float randomPitch = 8f;

        [Header("Standing body follow")]
        public bool allowStandingBodyTurn = true;
        public float bodyTurnThreshold = 35f;
        public float bodyTurnHold = 1.2f;
        public float bodyTurnCooldown = 3f;
        public float manualTurnGrace = 6f;
        public float maxBodyYawFromWindow = 60f;
        public bool keepCameraTrackedBodyFacingWindow = true;
        public float frontReturnThreshold = 28f;

        public AttentionMode Mode { get; private set; } = AttentionMode.Locked;
        public float BlendWeight => blendWeight;

        private Vector3 calibratedHeadForwardLocal = Vector3.forward;
        private Vector3 smoothedDirection;
        private float blendWeight;
        private float nextRandomAt;
        private float randomUntil;
        private float randomYawTarget;
        private float randomPitchTarget;
        private bool randomActive;
        private float excessiveYawSince = -1f;
        private float nextBodyTurnAt;
        private PetOwnerTargetProvider.TrackingTarget lastTrackingTarget =
            PetOwnerTargetProvider.TrackingTarget.None;

        private void Start()
        {
            ResolveReferencesAndBones();
            if (groundTurn != null) groundTurn.TurnSettled += OnTurnSettled;
            if (head != null && actorRoot != null)
            {
                Vector3 visualForward = actorRoot.TransformDirection(modelForwardAxis).normalized;
                calibratedHeadForwardLocal = head.InverseTransformDirection(visualForward).normalized;
                smoothedDirection = visualForward;
            }
            ScheduleRandomLook();
            Debug.Log(string.Format("PET_ATTENTION_READY neckLower={0} neckUpper={1} head={2}",
                neckLower != null, neckUpper != null, head != null));
        }

        private void OnDestroy()
        {
            if (groundTurn != null) groundTurn.TurnSettled -= OnTurnSettled;
        }

        private void OnTurnSettled()
        {
            if (groundTurn != null && !groundTurn.LastTurnWasAttention)
                nextBodyTurnAt = Time.time + manualTurnGrace;
        }

        private void Update()
        {
            AttentionMode desiredMode = EvaluateMode();
            PetOwnerTargetProvider.TrackingTarget trackingTarget = ownerProvider != null
                ? ownerProvider.ActiveTarget
                : PetOwnerTargetProvider.TrackingTarget.None;
            if (desiredMode == AttentionMode.OwnerTracking &&
                (Mode != AttentionMode.OwnerTracking || trackingTarget != lastTrackingTarget))
                ResetSmoothedDirectionToOwner();
            Mode = desiredMode;
            lastTrackingTarget = trackingTarget;
            float targetBlend = desiredMode == AttentionMode.Locked ? 0f : 1f;
            blendWeight = Mathf.MoveTowards(blendWeight, targetBlend, blendSpeed * Time.deltaTime);

            if (desiredMode == AttentionMode.RandomLook) UpdateRandomLook();
            UpdateStandingBodyFollow(desiredMode);
        }

        private void LateUpdate()
        {
            if (animator == null || actorRoot == null || head == null || blendWeight <= .001f) return;

            Vector3 desiredDirection;
            if (Mode == AttentionMode.OwnerTracking && ownerLookTarget != null)
            {
                desiredDirection = ownerLookTarget.position - head.position;
                if (desiredDirection.sqrMagnitude < .0001f) return;
                desiredDirection.Normalize();
            }
            else if (Mode == AttentionMode.RandomLook)
            {
                desiredDirection = DirectionFromBodyAngles(randomYawTarget, randomPitchTarget);
            }
            else return;

            desiredDirection = ClampDirection(desiredDirection);
            float smooth = 1f - Mathf.Exp(-trackingSpeed * Time.deltaTime);
            smoothedDirection = Vector3.Slerp(smoothedDirection, desiredDirection, smooth).normalized;

            ApplyBone(neckLower, lowerNeckWeight * blendWeight);
            ApplyBone(neckUpper, upperNeckWeight * blendWeight);
            ApplyBone(head, headWeight * blendWeight);
        }

        private void ResolveReferencesAndBones()
        {
            if (pet == null) pet = GetComponent<Pet14DemoController>();
            if (locomotion == null) locomotion = GetComponent<PetLocomotionController>();
            if (groundTurn == null) groundTurn = GetComponent<PetGroundTurnController>();
            if (microMotion == null) microMotion = GetComponent<PetMicroMotionController>();
            if (ownerProvider == null) ownerProvider = GetComponent<PetOwnerTargetProvider>();
            if (petBox == null) petBox = GetComponent<PetBoxFrameController>();
            if (animator == null && pet != null) animator = pet.animator;
            if (actorRoot == null && animator != null) actorRoot = animator.transform;
            if (ownerLookTarget == null && ownerProvider != null) ownerLookTarget = ownerProvider.ownerLookTarget;
            if (animator == null) return;

            foreach (Transform bone in animator.GetComponentsInChildren<Transform>(true))
            {
                if (bone.name == "RigNeck2") neckLower = bone;
                else if (bone.name == "RigNeck4") neckUpper = bone;
                else if (bone.name == "RigHead") head = bone;
            }
        }

        private AttentionMode EvaluateMode()
        {
            if (pet == null || animator == null || actorRoot == null || head == null) return AttentionMode.Locked;
            if (locomotion != null && locomotion.IsMoving) return AttentionMode.Locked;
            if (groundTurn != null && groundTurn.IsTurning) return AttentionMode.Locked;
            if (microMotion != null && microMotion.CurrentAction != PetMicroMotionController.MicroAction.None)
                return AttentionMode.Locked;
            if (!MotionAllowsAttention(pet.CurrentMotionIndex)) return AttentionMode.Locked;
            return ownerProvider != null && ownerProvider.ownerDetected && ownerLookTarget != null
                ? AttentionMode.OwnerTracking
                : AttentionMode.RandomLook;
        }

        private bool MotionAllowsAttention(int motion)
        {
            if (motion == 0 || motion == 14 || motion == 15) return true;
            // Stable seated/lying loops keep the neck and head available for
            // owner tracking just like the standing idle pose.
            if (motion == 24 || motion == 25 || motion == 26 || motion == 27) return true;
            AnimatorStateInfo state = animator.GetCurrentAnimatorStateInfo(0);
            float normalized = state.normalizedTime;
            if (motion == 1) return normalized >= .68f;  // final lying pose
            if (motion == 10) return normalized >= .45f; // quiet companion sitting pose
            return false;
        }

        private void ResetSmoothedDirectionToOwner()
        {
            if (ownerLookTarget == null || head == null || actorRoot == null) return;
            Vector3 desired = ownerLookTarget.position - head.position;
            if (desired.sqrMagnitude < .0001f) return;
            smoothedDirection = ClampDirection(desired.normalized).normalized;
        }

        private void UpdateRandomLook()
        {
            if (randomActive)
            {
                if (Time.time < randomUntil) return;
                randomActive = false;
                randomYawTarget = 0f;
                randomPitchTarget = 0f;
                ScheduleRandomLook();
                return;
            }

            if (Time.time < nextRandomAt) return;
            randomActive = true;
            randomYawTarget = Random.Range(-randomYaw, randomYaw);
            randomPitchTarget = Random.Range(-randomPitch, randomPitch);
            randomUntil = Time.time + Random.Range(randomHold.x, randomHold.y);
        }

        private void ScheduleRandomLook()
        {
            randomYawTarget = 0f;
            randomPitchTarget = 0f;
            randomActive = false;
            randomUntil = -1f;
            nextRandomAt = Time.time + Random.Range(randomInterval.x, randomInterval.y);
        }

        private void UpdateStandingBodyFollow(AttentionMode mode)
        {
            bool standing = pet != null && (pet.CurrentMotionIndex == 0 || pet.CurrentMotionIndex == 14 ||
                                             pet.CurrentMotionIndex == 15);
            bool liveCameraTarget = ownerProvider != null &&
                (ownerProvider.ActiveTarget == PetOwnerTargetProvider.TrackingTarget.Head ||
                 ownerProvider.ActiveTarget == PetOwnerTargetProvider.TrackingTarget.Hand);
            if (keepCameraTrackedBodyFacingWindow && standing && mode == AttentionMode.OwnerTracking &&
                liveCameraTarget)
            {
                // Live face/hand movement drives the head only. After an explicit
                // command or navigation turn, gently restore the presentation pose.
                excessiveYawSince = -1f;
                if (petBox == null || groundTurn == null || Time.time < nextBodyTurnAt) return;
                float fromFront = petBox.SignedYawFromHome(actorRoot.rotation);
                if (Mathf.Abs(fromFront) < frontReturnThreshold) return;
                groundTurn.RequestAttentionTurn(-fromFront);
                nextBodyTurnAt = Time.time + bodyTurnCooldown;
                return;
            }
            if (!allowStandingBodyTurn || !standing || mode != AttentionMode.OwnerTracking ||
                ownerLookTarget == null || head == null || Time.time < nextBodyTurnAt)
            {
                excessiveYawSince = -1f;
                return;
            }

            Vector3 bodyForward = actorRoot.TransformDirection(modelForwardAxis).normalized;
            Vector3 target = Vector3.ProjectOnPlane(ownerLookTarget.position - head.position, Vector3.up).normalized;
            float yaw = Vector3.SignedAngle(bodyForward, target, Vector3.up);
            if (Mathf.Abs(yaw) <= bodyTurnThreshold)
            {
                excessiveYawSince = -1f;
                return;
            }

            if (excessiveYawSince < 0f) excessiveYawSince = Time.time;
            if (Time.time - excessiveYawSince < bodyTurnHold || groundTurn == null) return;

            float correction = Mathf.Sign(yaw) * Mathf.Clamp(Mathf.Abs(yaw) - 12f, 25f, 60f);
            if (petBox != null)
            {
                float currentFromHome = petBox.SignedYawFromHome(actorRoot.rotation);
                float finalFromHome = Mathf.Clamp(currentFromHome + correction,
                    -maxBodyYawFromWindow, maxBodyYawFromWindow);
                correction = finalFromHome - currentFromHome;
                if (Mathf.Abs(correction) < 2f)
                {
                    nextBodyTurnAt = Time.time + bodyTurnCooldown;
                    excessiveYawSince = -1f;
                    return;
                }
            }
            groundTurn.RequestAttentionTurn(correction);
            nextBodyTurnAt = Time.time + bodyTurnCooldown;
            excessiveYawSince = -1f;
        }

        private Vector3 ClampDirection(Vector3 worldDirection)
        {
            Vector3 bodyForward = actorRoot.TransformDirection(modelForwardAxis).normalized;
            Quaternion bodyFrame = Quaternion.LookRotation(bodyForward, Vector3.up);
            Vector3 local = Quaternion.Inverse(bodyFrame) * worldDirection;
            float horizontal = new Vector2(local.x, local.z).magnitude;
            float yaw = Mathf.Clamp(Mathf.Atan2(local.x, local.z) * Mathf.Rad2Deg, -maxYaw, maxYaw);
            float elevation = Mathf.Clamp(Mathf.Atan2(local.y, horizontal) * Mathf.Rad2Deg,
                -maxLookDown, maxLookUp);
            return bodyFrame * Quaternion.Euler(-elevation, yaw, 0f) * Vector3.forward;
        }

        private Vector3 DirectionFromBodyAngles(float yaw, float elevation)
        {
            Vector3 bodyForward = actorRoot.TransformDirection(modelForwardAxis).normalized;
            Quaternion frame = Quaternion.LookRotation(bodyForward, Vector3.up);
            return frame * Quaternion.Euler(-elevation, yaw, 0f) * Vector3.forward;
        }

        private void ApplyBone(Transform bone, float weight)
        {
            if (bone == null || weight <= 0f) return;
            Vector3 currentDirection = head.TransformDirection(calibratedHeadForwardLocal).normalized;
            Quaternion correction = Quaternion.FromToRotation(currentDirection, smoothedDirection);
            bone.rotation = Quaternion.Slerp(Quaternion.identity, correction, weight) * bone.rotation;
        }
    }
}
