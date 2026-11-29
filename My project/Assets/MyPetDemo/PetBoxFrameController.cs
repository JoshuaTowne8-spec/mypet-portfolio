using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Defines the physical Pet Box independently from the character. The camera
    /// starts at the window view and may be adjusted manually without moving the cat.
    /// </summary>
    [DefaultExecutionOrder(-120)]
    public sealed class PetBoxFrameController : MonoBehaviour
    {
        public Camera windowCamera;
        public Transform actorRoot;
        public PetLocomotionController locomotion;
        public Vector3 homePosition;
        public Quaternion homeRotation = Quaternion.identity;
        public Vector2 floorHalfExtents = new Vector2(1.35f, .78f);
        public bool lockWindowCamera = true;

        public Vector3 WindowForward => windowCamera != null
            ? Vector3.ProjectOnPlane(-windowCamera.transform.forward, Vector3.up).normalized
            : actorRoot != null ? actorRoot.TransformDirection(Vector3.left) : Vector3.left;

        private Vector3 fixedCameraPosition;
        private Quaternion fixedCameraRotation;

        private void Awake()
        {
            if (windowCamera == null) windowCamera = Camera.main;
            if (windowCamera != null)
            {
                fixedCameraPosition = windowCamera.transform.position;
                fixedCameraRotation = windowCamera.transform.rotation;
                var orbit = windowCamera.GetComponent<PetDemoOrbitCamera>();
                if (orbit != null) orbit.enabled = !lockWindowCamera;
            }
            if (actorRoot != null)
            {
                if (homePosition == Vector3.zero) homePosition = actorRoot.position;
                if (homeRotation == Quaternion.identity) homeRotation = actorRoot.rotation;
            }
            ApplyBounds();
        }

        private void LateUpdate()
        {
            if (!lockWindowCamera || windowCamera == null) return;
            windowCamera.transform.SetPositionAndRotation(fixedCameraPosition, fixedCameraRotation);
        }

        public void ApplyBounds()
        {
            if (locomotion == null) return;
            locomotion.useRectangularBounds = true;
            locomotion.arenaCenter = homePosition;
            locomotion.boxHalfExtents = floorHalfExtents;
        }

        public float SignedYawFromHome(Quaternion rotation)
        {
            Vector3 homeForward = homeRotation * Vector3.left;
            Vector3 currentForward = rotation * Vector3.left;
            return Vector3.SignedAngle(homeForward, currentForward, Vector3.up);
        }
    }
}
