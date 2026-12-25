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

    [Header("Drama")]
    public float walkView = 55f;
    public float runView = 66f;

    static float shake;
    Camera lens;
    CatController cat;
    float currentDistance;
    Vector3 focus;

    void Start()
    {
        currentDistance = distance;
        shake = 0f;
        lens = GetComponent<Camera>();
        if (target != null) cat = target.GetComponent<CatController>();
        if (target != null) focus = target.position + Vector3.up * height;
        SetCursorLocked(true);
    }

    void OnDisable() { SetCursorLocked(false); }

    /// 0.1 is a nudge, 0.5 is a grown man hitting the floor.
    public static void Shake(float amount) { shake = Mathf.Max(shake, amount); }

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

        // The view widens at full speed and pulls in when the cat is caught.
        if (lens != null && cat != null)
        {
            float view = cat.Held ? 46f : Mathf.Lerp(walkView, runView, Mathf.InverseLerp(2.6f, 5f, cat.Speed));
            lens.fieldOfView = Mathf.Lerp(lens.fieldOfView, view, 1f - Mathf.Exp(-5f * Time.deltaTime));
        }
        shake = Mathf.MoveTowards(shake, 0f, Time.deltaTime * 0.9f);
        float force = shake * shake * 14f, t = Time.time * 27f;
        transform.rotation *= Quaternion.Euler((Mathf.PerlinNoise(t, 0f) - 0.5f) * force, (Mathf.PerlinNoise(0f, t) - 0.5f) * force, (Mathf.PerlinNoise(t, t) - 0.5f) * force);
    }
}
