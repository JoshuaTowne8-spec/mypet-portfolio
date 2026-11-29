using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Development input for owner tracking. It maps the mouse to a point on the
    /// fixed Pet Box window. A face tracker can later write the same target without
    /// changing attention or animation code.
    /// </summary>
    [DefaultExecutionOrder(-40)]
    public sealed class PetOwnerTargetProvider : MonoBehaviour
    {
        public enum TrackingTarget
        {
            None,
            Mouse,
            Head,
            Hand,
            Scripted
        }

        public Camera windowCamera;
        public Transform ownerLookTarget;
        public PetSensorHub sensors;
        public bool ownerDetected = true;
        public bool enableCameraTracking = true;
        public bool enableMouseFallback = false;
        [Range(0f, 1f)] public float minimumCameraConfidence = .5f;
        public float horizontalSpan = .72f;
        public float verticalSpan = .58f;
        [Range(1f, 2f)] public float verticalTrackingGain = 1.55f;
        public float planeDepth = .18f;
        public KeyCode toggleOwnerKey = KeyCode.T;

        public Vector2 NormalizedOwnerPosition { get; private set; }
        public TrackingTarget ActiveTarget { get; private set; } = TrackingTarget.None;

        private void Start()
        {
            if (windowCamera == null) windowCamera = Camera.main;
            if (sensors == null) sensors = GetComponent<PetSensorHub>();
            if (enableMouseFallback) lastMousePosition = Input.mousePosition;
            inputEnableAt = Time.time + 1.5f;
            PlaceTargetAtWindowCenter();
        }

        private Vector3 lastMousePosition;
        private bool mouseInputActivated;
        private float inputEnableAt;
        private bool cameraInputSeen;

        private void Update()
        {
            if (Input.GetKeyDown(toggleOwnerKey)) ownerDetected = !ownerDetected;
            if (enableCameraTracking)
            {
                if (UpdateFromCamera()) return;
                // Once a real camera has been used, do not let a stale mouse
                // position silently replace a temporarily missing camera target.
                if (cameraInputSeen)
                {
                    ownerDetected = false;
                    ActiveTarget = TrackingTarget.None;
                    return;
                }
            }
            if (!enableMouseFallback)
            {
                ownerDetected = false;
                ActiveTarget = TrackingTarget.None;
                return;
            }
            if (!ownerDetected || windowCamera == null || ownerLookTarget == null) return;

            Vector3 mouse = Input.mousePosition;
            if (Input.GetMouseButton(2))
            {
                lastMousePosition = mouse;
                return;
            }
            if (Time.time < inputEnableAt)
            {
                lastMousePosition = mouse;
                return;
            }
            if (!mouseInputActivated)
            {
                if ((mouse - lastMousePosition).sqrMagnitude > 4f || Input.GetMouseButtonDown(0) ||
                    Input.GetMouseButtonDown(1)) mouseInputActivated = true;
                lastMousePosition = mouse;
                if (!mouseInputActivated) return;
            }

            float panelWidth = Mathf.Min(430f, Screen.width * .42f);
            float viewMinX = 24f;
            float viewMaxX = Mathf.Max(viewMinX + 1f, Screen.width - panelWidth - 30f);
            if (mouse.x < viewMinX || mouse.x > viewMaxX) return;

            float nx = Mathf.InverseLerp(viewMinX, viewMaxX, mouse.x) * 2f - 1f;
            float ny = Mathf.Clamp(mouse.y / Mathf.Max(1f, Screen.height), 0f, 1f) * 2f - 1f;
            ApplyNormalizedTarget(new Vector2(nx, ny), TrackingTarget.Mouse);
        }

        private bool UpdateFromCamera()
        {
            if (sensors == null || !sensors.CameraFresh) return false;
            cameraInputSeen = true;
            if (sensors.HandNearFresh)
            {
                ownerDetected = true;
                ApplyNormalizedTarget(new Vector2(sensors.handX, sensors.handY), TrackingTarget.Hand);
            }
            else if (sensors.FaceFresh && sensors.faceConfidence >= minimumCameraConfidence)
            {
                ownerDetected = true;
                ApplyNormalizedTarget(new Vector2(sensors.faceX, sensors.faceY), TrackingTarget.Head);
            }
            else
            {
                ownerDetected = false;
                ActiveTarget = TrackingTarget.None;
            }
            return true;
        }

        private void ApplyNormalizedTarget(Vector2 normalizedPosition, TrackingTarget kind)
        {
            if (windowCamera == null || ownerLookTarget == null) return;
            Vector2 clamped = new Vector2(Mathf.Clamp(normalizedPosition.x, -1f, 1f),
                                          Mathf.Clamp(normalizedPosition.y * verticalTrackingGain, -1f, 1f));
            NormalizedOwnerPosition = clamped;
            ActiveTarget = kind;
            Transform cameraTransform = windowCamera.transform;
            ownerLookTarget.position = cameraTransform.position + cameraTransform.forward * planeDepth +
                                       cameraTransform.right * clamped.x * horizontalSpan +
                                       cameraTransform.up * clamped.y * verticalSpan;
        }

        private void PlaceTargetAtWindowCenter()
        {
            if (windowCamera == null || ownerLookTarget == null) return;
            ownerLookTarget.position = windowCamera.transform.position +
                                       windowCamera.transform.forward * planeDepth;
            NormalizedOwnerPosition = Vector2.zero;
            ActiveTarget = TrackingTarget.None;
        }

        public void SetOwnerObservation(bool detected, Vector2 normalizedPosition)
        {
            ownerDetected = detected;
            if (detected) ApplyNormalizedTarget(normalizedPosition, TrackingTarget.Scripted);
            else ActiveTarget = TrackingTarget.None;
        }

        /// <summary>
        /// Projects the current visual owner target onto the character's ground height.
        /// Locomotion clamps the result to the Pet Box bounds before moving.
        /// </summary>
        public bool TryGetGroundNavigationTarget(Transform groundReference, out Vector3 worldTarget)
        {
            worldTarget = Vector3.zero;
            // A welcome action can arrive in the same frame as the first camera
            // packet. Refresh here so navigation does not reuse the marker's old
            // serialized position before this component's next Update.
            if (enableCameraTracking && sensors != null && sensors.CameraFresh)
                UpdateFromCamera();
            if (!ownerDetected || ActiveTarget == TrackingTarget.None || ownerLookTarget == null)
                return false;

            worldTarget = ownerLookTarget.position;
            if (groundReference != null) worldTarget.y = groundReference.position.y;
            return true;
        }
    }
}
