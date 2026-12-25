using System.Collections.Generic;
using UnityEngine;

/// Running, jumping, swiping and body animation for the cat.
[RequireComponent(typeof(CharacterController))]
public class CatController : MonoBehaviour
{
    [Header("Movement (tweak these for game feel)")]
    public float walkSpeed = 2.4f;
    public float runSpeed = 5f;
    public float walkAcceleration = 22f;
    [Tooltip("Lower values make the cat skid through turns while running.")]
    public float runAcceleration = 11f;
    public float airAcceleration = 9f;
    public float jumpHeight = 1.15f;
    public float gravity = 18f;
    public float turnSpeed = 12f;

    [Header("Paw")]
    public float swipeForce = 0.6f;
    public float swipeRange = 0.28f;
    public float swipeCooldown = 0.25f;
    public float bodyPushForce = 10f;

    [Header("Parts (filled in by the Build Room menu)")]
    public Transform cameraTransform;
    public Transform visual;
    public Transform head;
    public Transform[] legs;   // 0: front right (the swiping paw), 1: front left, 2: back right, 3: back left
    public Transform[] tail;

    CharacterController cc;
    CatVoice voice;
    Vector3 horizontalVelocity;
    Vector3 spawnPoint;
    float verticalVelocity;
    float coyoteTimer, jumpBuffer;
    float swipeTime = -10f;
    float stepPhase;
    float stretch = 1f, stretchVelocity;
    bool wasGrounded = true;

    void Awake()
    {
        cc = GetComponent<CharacterController>();
        voice = GetComponent<CatVoice>();
        spawnPoint = transform.position;
    }

    void Update()
    {
        float dt = Mathf.Min(Time.deltaTime, 0.04f);
        if (dt <= 0f) return;

        Locomote(dt);
        // While the cursor is free, the first click only returns to the game and does not swipe.
        if (GameInput.Swipe() && Cursor.lockState == CursorLockMode.Locked && Time.time - swipeTime > swipeCooldown)
            DoSwipe();
        Animate(dt);

        if (transform.position.y < -5f) Teleport(spawnPoint);
    }

    void Locomote(float dt)
    {
        Vector2 g = GameInput.Move();
        Vector3 forward = cameraTransform != null ? cameraTransform.forward : Vector3.forward;
        forward.y = 0f;
        forward.Normalize();
        Vector3 right = new Vector3(forward.z, 0f, -forward.x);
        Vector3 direction = forward * g.y + right * g.x;

        bool grounded = cc.isGrounded;
        bool running = GameInput.Run();
        float acceleration = !grounded ? airAcceleration : (running ? runAcceleration : walkAcceleration);
        horizontalVelocity = Vector3.MoveTowards(horizontalVelocity, direction * (running ? runSpeed : walkSpeed), acceleration * dt);

        if (direction.sqrMagnitude > 0.01f)
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(direction), 1f - Mathf.Exp(-turnSpeed * dt));

        // Forgive jumps pressed just after leaving a ledge or just before landing.
        coyoteTimer = grounded ? 0.12f : coyoteTimer - dt;
        jumpBuffer = GameInput.Jump() ? 0.12f : jumpBuffer - dt;

        if (grounded && verticalVelocity < 0f) verticalVelocity = -2f;
        if (jumpBuffer > 0f && coyoteTimer > 0f)
        {
            verticalVelocity = Mathf.Sqrt(2f * gravity * jumpHeight);
            jumpBuffer = 0f;
            coyoteTimer = 0f;
        }
        verticalVelocity -= gravity * dt;

        float fallSpeed = -verticalVelocity;
        CollisionFlags flags = cc.Move((horizontalVelocity + Vector3.up * verticalVelocity) * dt);
        if ((flags & CollisionFlags.Above) != 0 && verticalVelocity > 0f) verticalVelocity = 0f;

        if (cc.isGrounded && !wasGrounded && fallSpeed > 2.5f)
            stretch = Mathf.Lerp(0.85f, 0.55f, fallSpeed / 9f);   // splat on landing
        wasGrounded = cc.isGrounded;
    }

    void DoSwipe()
    {
        swipeTime = Time.time;
        if (voice != null) voice.PlaySwipe();

        Vector3 center = transform.position + transform.forward * 0.3f + Vector3.up * 0.2f;
        HashSet<Rigidbody> struck = new HashSet<Rigidbody>();
        foreach (Collider c in Physics.OverlapSphere(center, swipeRange))
        {
            Rigidbody rb = c.attachedRigidbody;
            if (rb == null || rb.isKinematic || !struck.Add(rb)) continue;
            Vector3 push = (transform.forward + Vector3.up * 0.25f).normalized * swipeForce;
            rb.AddForceAtPosition(push, rb.worldCenterOfMass + Vector3.up * 0.03f, ForceMode.Impulse);
        }
    }

    // The cat shoves whatever it walks into.
    void OnControllerColliderHit(ControllerColliderHit hit)
    {
        Rigidbody rb = hit.collider.attachedRigidbody;
        if (rb == null || rb.isKinematic || hit.moveDirection.y < -0.3f) return;
        Vector3 direction = new Vector3(hit.moveDirection.x, 0f, hit.moveDirection.z);
        rb.AddForceAtPosition(direction * bodyPushForce * Time.deltaTime, hit.point, ForceMode.Impulse);
    }

    void Animate(float dt)
    {
        float speed = horizontalVelocity.magnitude;

        // Cats are liquid: stretch in the air, squash on landing.
        float target = wasGrounded ? 1f : Mathf.Clamp(1f + Mathf.Abs(verticalVelocity) * 0.05f, 1f, 1.35f);
        stretchVelocity += ((target - stretch) * 180f - stretchVelocity * 13f) * dt;
        stretch = Mathf.Clamp(stretch + stretchVelocity * dt, 0.5f, 1.5f);
        if (visual != null)
        {
            float widthScale = 1f / Mathf.Sqrt(stretch);
            visual.localScale = new Vector3(widthScale, stretch, widthScale);
        }

        stepPhase += speed * 5.5f * dt;
        float amplitude = Mathf.Clamp01(speed / walkSpeed) * 34f;
        for (int i = 0; legs != null && i < legs.Length; i++)
        {
            float phase = (i == 0 || i == 3) ? 0f : Mathf.PI;
            float angle = wasGrounded ? Mathf.Sin(stepPhase + phase) * amplitude : (i < 2 ? -55f : 55f);
            if (i == 0)
            {
                float t = (Time.time - swipeTime) / 0.22f;
                if (t < 1f) angle = -115f * Mathf.Sin(t * Mathf.PI);
            }
            legs[i].localRotation = Quaternion.Euler(angle, 0f, 0f);
        }

        for (int i = 0; tail != null && i < tail.Length; i++)
        {
            float sway = Mathf.Sin(Time.time * (2.2f + speed * 0.6f) - i * 0.8f) * 16f;
            tail[i].localRotation = Quaternion.Euler(i == 0 ? 35f : 18f, sway, 0f);
        }

        if (head != null)
        {
            float lift = voice != null ? voice.MeowAmount() * -28f : 0f;
            head.localRotation = Quaternion.Euler(lift + Mathf.Sin(stepPhase * 2f) * 3f * Mathf.Clamp01(speed), 0f, 0f);
        }
    }

    void Teleport(Vector3 point)
    {
        cc.enabled = false;
        transform.position = point;
        cc.enabled = true;
        horizontalVelocity = Vector3.zero;
        verticalVelocity = 0f;
    }
}
