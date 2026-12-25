using UnityEngine;

/// Mouse-driven follow camera that stays out of the walls.
public class CatCamera : MonoBehaviour
{
    public Transform target;
    public float distance = 1.9f;
    public float height = 0.35f;
    public float sensitivity = 2.2f;
    public float yaw = 0f;
    public float pitch = 18f;

    float currentDistance;
    Vector3 focus;

    void Start()
    {
        currentDistance = distance;
        if (target != null) focus = target.position + Vector3.up * height;
        SetCursorLocked(true);
    }

    void OnDisable() { SetCursorLocked(false); }

    static void SetCursorLocked(bool locked)
    {
        Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
        Cursor.visible = !locked;
    }

    void LateUpdate()
    {
        if (target == null) return;

        if (GameInput.Cancel()) SetCursorLocked(false);
        else if (GameInput.Swipe() && Cursor.lockState != CursorLockMode.Locked) SetCursorLocked(true);

        if (Cursor.lockState == CursorLockMode.Locked)
        {
            Vector2 b = GameInput.Look() * sensitivity;
            yaw += b.x;
            pitch = Mathf.Clamp(pitch - b.y, -8f, 70f);
        }

        focus = Vector3.Lerp(focus, target.position + Vector3.up * height, 1f - Mathf.Exp(-16f * Time.deltaTime));
        Quaternion rotation = Quaternion.Euler(pitch, yaw, 0f);
        Vector3 back = rotation * Vector3.back;

        float allowed = distance;
        foreach (RaycastHit v in Physics.SphereCastAll(focus, 0.12f, back, distance, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
        {
            if (v.rigidbody != null || v.distance <= 0f) continue;   // loose props should not make the camera jump
            allowed = Mathf.Min(allowed, v.distance);
        }
        // Snap in when blocked, ease back out when clear.
        currentDistance = allowed < currentDistance ? allowed : Mathf.Lerp(currentDistance, allowed, 1f - Mathf.Exp(-5f * Time.deltaTime));

        transform.position = focus + back * currentDistance;
        transform.rotation = rotation;
    }
}
