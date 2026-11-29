using System;
using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Kinematic navigation for the hardware-free demo. Imported Animalia clips are
    /// in-place, so this component owns world translation, steering, ground contact
    /// and the turn/walk/run/stop animation choreography.
    /// </summary>
    [DefaultExecutionOrder(40)]
    public sealed class PetLocomotionController : MonoBehaviour
    {
        public enum TravelPhase
        {
            Idle,
            Turning,
            Walking,
            Running,
            Slowing,
            Arrived,
            Blocked
        }

        public Pet14DemoController pet;
        public Transform actorRoot;
        public Transform userTarget;
        public Camera sceneCamera;
        public Collider groundCollider;
        public float walkSpeed = .34f;
        public float runSpeed = .72f;
        public float acceleration = 1.15f;
        public float deceleration = 1.8f;
        public float turnSpeedDegrees = 210f;
        public float stoppingDistance = .22f;
        public float runToWalkDistance = .72f;
        public float obstacleProbeDistance = .42f;
        public float obstacleProbeRadius = .09f;
        [Min(.15f)] public float welcomeForwardDistance = .45f;
        public float arenaRadius = 2.1f;
        public Vector3 arenaCenter;
        public bool useRectangularBounds;
        public Vector2 boxHalfExtents = new Vector2(1.4f, .8f);
        [Tooltip("Yaw from Unity +Z to the cat mesh's visual forward. This FBX faces local -X, so use -90 degrees.")]
        public float visualForwardYawOffsetDegrees = -90f;
        public bool showTargetMarker = true;

        public TravelPhase Phase { get; private set; } = TravelPhase.Idle;
        public bool IsMoving => navigationActive;
        public Vector3 VisualForward => actorRoot == null
            ? Vector3.forward
            : actorRoot.rotation * Quaternion.Euler(0f, visualForwardYawOffsetDegrees, 0f) * Vector3.forward;
        public float DistanceRemaining { get; private set; }
        public string StatusLabel => !navigationActive
            ? (Phase == TravelPhase.Arrived ? "已抵达" : "静止")
            : Phase + " · " + DistanceRemaining.ToString("0.00") + "m";

        private bool navigationActive;
        private bool preferRun;
        private Vector3 destination;
        private float currentSpeed;
        private float groundOffset;
        private int locomotionMotion = -1;
        private Action arrivalCallback;
        private const int StandMotion = 0;
        private const int WalkMotion = 3;
        private const int RunMotion = 4;
        private const int TurnLeftMotion = 19;
        private const int TurnRightMotion = 20;

        private void Start()
        {
            if (pet == null) pet = GetComponent<Pet14DemoController>();
            if (actorRoot == null && pet != null && pet.animator != null) actorRoot = pet.animator.transform;
            if (sceneCamera == null) sceneCamera = Camera.main;
            if (actorRoot != null)
            {
                arenaCenter = arenaCenter == Vector3.zero ? actorRoot.position : arenaCenter;
                CaptureGroundOffset();
            }
            SetMarkerVisible(false);
        }

        private void Update()
        {
            if (!navigationActive || actorRoot == null) return;

            Vector3 toTarget = destination - actorRoot.position;
            toTarget.y = 0f;
            DistanceRemaining = toTarget.magnitude;
            if (DistanceRemaining <= stoppingDistance)
            {
                currentSpeed = Mathf.MoveTowards(currentSpeed, 0f, deceleration * Time.deltaTime);
                Phase = TravelPhase.Slowing;
                EnsureMotion(WalkMotion);
                if (currentSpeed <= .025f) FinishArrival();
                else MoveForward(currentSpeed * Time.deltaTime);
                return;
            }

            Vector3 desiredDirection = toTarget / Mathf.Max(.0001f, DistanceRemaining);
            Vector3 steeredDirection = SteerAroundObstacle(desiredDirection);
            Quaternion desiredRotation = Quaternion.LookRotation(steeredDirection, Vector3.up) *
                                         Quaternion.Euler(0f, -visualForwardYawOffsetDegrees, 0f);
            float signedAngle = Vector3.SignedAngle(VisualForward, steeredDirection, Vector3.up);
            actorRoot.rotation = Quaternion.RotateTowards(actorRoot.rotation, desiredRotation,
                turnSpeedDegrees * Time.deltaTime);

            if (Mathf.Abs(signedAngle) > 32f && currentSpeed < walkSpeed * .28f)
            {
                Phase = TravelPhase.Turning;
                EnsureMotion(signedAngle < 0f ? TurnLeftMotion : TurnRightMotion);
                currentSpeed = Mathf.MoveTowards(currentSpeed, 0f, deceleration * Time.deltaTime);
                return;
            }

            bool runningNow = preferRun && DistanceRemaining > runToWalkDistance;
            float targetSpeed = runningNow ? runSpeed : walkSpeed;
            float brakingSpeed = Mathf.Sqrt(Mathf.Max(.04f,
                2f * deceleration * Mathf.Max(0f, DistanceRemaining - stoppingDistance)));
            targetSpeed = Mathf.Min(targetSpeed, brakingSpeed);
            currentSpeed = Mathf.MoveTowards(currentSpeed, targetSpeed,
                (targetSpeed >= currentSpeed ? acceleration : deceleration) * Time.deltaTime);
            Phase = runningNow ? TravelPhase.Running :
                (targetSpeed < walkSpeed * .8f ? TravelPhase.Slowing : TravelPhase.Walking);
            EnsureMotion(runningNow ? RunMotion : WalkMotion);
            MoveForward(currentSpeed * Time.deltaTime);
        }

        public void MoveToUser(bool run, Action onArrived = null)
        {
            if (userTarget == null) return;
            MoveTo(userTarget.position, run, stoppingDistance, onArrived);
        }

        /// <summary>Returns a nearby, screen-centred point in front of the cat.</summary>
        public Vector3 WindowFrontDestination(float distance = -1f)
        {
            if (actorRoot == null) return arenaCenter;
            Vector3 direction = sceneCamera != null
                ? Vector3.ProjectOnPlane(-sceneCamera.transform.forward, Vector3.up)
                : VisualForward;
            if (direction.sqrMagnitude < .0001f) direction = VisualForward;
            float amount = distance > 0f ? distance : welcomeForwardDistance;
            Vector3 point = actorRoot.position + direction.normalized * Mathf.Max(.15f, amount);
            point.y = actorRoot.position.y;
            return ClampToArena(point);
        }

        public void MoveTo(Vector3 worldDestination, bool run, float stopDistance, Action onArrived = null)
        {
            if (actorRoot == null) return;
            bool wasMoving = navigationActive;
            destination = ClampToArena(worldDestination);
            destination.y = actorRoot.position.y;
            stoppingDistance = Mathf.Clamp(stopDistance, .10f, .65f);
            preferRun = run;
            arrivalCallback = onArrived;
            navigationActive = true;
            if (!wasMoving)
            {
                currentSpeed = 0f;
                locomotionMotion = -1;
            }
            DistanceRemaining = Vector3.Distance(Flatten(actorRoot.position), Flatten(destination));
            Phase = TravelPhase.Turning;
            SetMarker(destination);
            Debug.Log(string.Format("PET_NAV_BEGIN run={0} from={1} to={2} distance={3:0.000}",
                run, actorRoot.position, destination, DistanceRemaining));
        }

        public void RequestStop(Action onStopped = null)
        {
            if (!navigationActive || actorRoot == null)
            {
                if (onStopped != null) onStopped();
                else if (pet != null) pet.Play(StandMotion, false);
                return;
            }
            float brakingDistance = currentSpeed * currentSpeed / Mathf.Max(.1f, 2f * deceleration);
            destination = ClampToArena(actorRoot.position + VisualForward * Mathf.Max(.08f, brakingDistance));
            destination.y = actorRoot.position.y;
            preferRun = false;
            stoppingDistance = .05f;
            arrivalCallback = onStopped;
            SetMarker(destination);
        }

        public bool MoveToScreenPoint(Vector2 screenPoint, bool run, Action onArrived = null)
        {
            if (sceneCamera == null) sceneCamera = Camera.main;
            if (sceneCamera == null) return false;
            Ray ray = sceneCamera.ScreenPointToRay(screenPoint);
            RaycastHit[] hits = Physics.RaycastAll(ray, 100f, ~0, QueryTriggerInteraction.Ignore);
            Array.Sort(hits, (a, b) => a.distance.CompareTo(b.distance));
            foreach (RaycastHit hit in hits)
            {
                if (actorRoot != null && hit.transform.IsChildOf(actorRoot)) continue;
                if (groundCollider != null && hit.collider != groundCollider) continue;
                MoveTo(hit.point, run, stoppingDistance, onArrived);
                return true;
            }
            return false;
        }

        public void CancelNavigation(bool settleToStand)
        {
            navigationActive = false;
            arrivalCallback = null;
            currentSpeed = 0f;
            DistanceRemaining = 0f;
            Phase = TravelPhase.Idle;
            locomotionMotion = -1;
            SetMarkerVisible(false);
            if (settleToStand && pet != null) pet.Play(StandMotion, false);
        }

        public void ResetPosition(Vector3 worldPosition, Quaternion worldRotation)
        {
            CancelNavigation(false);
            if (actorRoot == null) return;
            actorRoot.SetPositionAndRotation(worldPosition, worldRotation);
            CaptureGroundOffset();
        }

        private void FinishArrival()
        {
            navigationActive = false;
            currentSpeed = 0f;
            DistanceRemaining = 0f;
            Phase = TravelPhase.Arrived;
            locomotionMotion = -1;
            SetMarkerVisible(false);
            Debug.Log(string.Format("PET_NAV_ARRIVED position={0} destination={1}",
                actorRoot != null ? actorRoot.position.ToString() : "missing", destination));
            Action callback = arrivalCallback;
            arrivalCallback = null;
            if (callback != null) callback();
            else if (pet != null) pet.Play(StandMotion, false);
        }

        private void EnsureMotion(int motion)
        {
            if (locomotionMotion == motion || pet == null) return;
            locomotionMotion = motion;
            pet.Play(motion, false);
        }

        private void MoveForward(float distance)
        {
            Vector3 next = actorRoot.position + VisualForward * distance;
            next = ClampToArena(next);
            next = ProjectToGround(next);
            actorRoot.position = next;
        }

        private Vector3 SteerAroundObstacle(Vector3 desired)
        {
            Vector3 origin = actorRoot.position + Vector3.up * Mathf.Max(.12f, groundOffset + .08f);
            if (!TryProbe(origin, desired, out RaycastHit centerHit)) return desired;

            Vector3 left = Quaternion.Euler(0f, -42f, 0f) * desired;
            Vector3 right = Quaternion.Euler(0f, 42f, 0f) * desired;
            bool leftBlocked = TryProbe(origin, left, out RaycastHit leftHit);
            bool rightBlocked = TryProbe(origin, right, out RaycastHit rightHit);
            if (!leftBlocked || !rightBlocked)
            {
                if (!leftBlocked && !rightBlocked)
                    return leftHit.distance >= rightHit.distance ? left : right;
                return !leftBlocked ? left : right;
            }

            Phase = TravelPhase.Blocked;
            return Vector3.ProjectOnPlane(desired, centerHit.normal).normalized;
        }

        private bool TryProbe(Vector3 origin, Vector3 direction, out RaycastHit usefulHit)
        {
            RaycastHit[] hits = Physics.SphereCastAll(origin, obstacleProbeRadius, direction,
                obstacleProbeDistance, ~0, QueryTriggerInteraction.Ignore);
            Array.Sort(hits, (a, b) => a.distance.CompareTo(b.distance));
            foreach (RaycastHit hit in hits)
            {
                if (hit.collider == groundCollider) continue;
                if (actorRoot != null && hit.transform.IsChildOf(actorRoot)) continue;
                if (userTarget != null && hit.transform.IsChildOf(userTarget)) continue;
                usefulHit = hit;
                return true;
            }
            usefulHit = new RaycastHit { distance = obstacleProbeDistance };
            return false;
        }

        private void CaptureGroundOffset()
        {
            if (actorRoot == null) return;
            Vector3 origin = actorRoot.position + Vector3.up * 2f;
            if (Physics.Raycast(origin, Vector3.down, out RaycastHit hit, 5f, ~0,
                    QueryTriggerInteraction.Ignore))
                groundOffset = actorRoot.position.y - hit.point.y;
        }

        private Vector3 ProjectToGround(Vector3 position)
        {
            Vector3 origin = position + Vector3.up * 2f;
            RaycastHit[] hits = Physics.RaycastAll(origin, Vector3.down, 5f, ~0,
                QueryTriggerInteraction.Ignore);
            Array.Sort(hits, (a, b) => a.distance.CompareTo(b.distance));
            foreach (RaycastHit hit in hits)
            {
                if (actorRoot != null && hit.transform.IsChildOf(actorRoot)) continue;
                if (groundCollider != null && hit.collider != groundCollider) continue;
                position.y = hit.point.y + groundOffset;
                break;
            }
            return position;
        }

        private Vector3 ClampToArena(Vector3 point)
        {
            if (useRectangularBounds)
            {
                point.x = Mathf.Clamp(point.x, arenaCenter.x - boxHalfExtents.x,
                    arenaCenter.x + boxHalfExtents.x);
                point.z = Mathf.Clamp(point.z, arenaCenter.z - boxHalfExtents.y,
                    arenaCenter.z + boxHalfExtents.y);
                return point;
            }
            Vector3 flatOffset = point - arenaCenter;
            flatOffset.y = 0f;
            if (flatOffset.magnitude > arenaRadius)
                point = arenaCenter + flatOffset.normalized * arenaRadius + Vector3.up * (point.y - arenaCenter.y);
            return point;
        }

        private void SetMarker(Vector3 point)
        {
            if (userTarget == null) return;
            userTarget.position = ProjectToGround(point);
            SetMarkerVisible(showTargetMarker);
        }

        private void SetMarkerVisible(bool visible)
        {
            if (userTarget == null) return;
            foreach (Renderer renderer in userTarget.GetComponentsInChildren<Renderer>(true))
                renderer.enabled = visible;
        }

        private static Vector3 Flatten(Vector3 point)
        {
            point.y = 0f;
            return point;
        }
    }
}
