using System.Collections.Generic;
using UnityEngine;

/// Running, jumping and swiping. CatRig turns the result into body language.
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

    [Header("Stamina")]
    [Tooltip("Seconds of running before the cat needs a break.")]
    public float runTime = 5f;
    public float recoverTime = 6f;

    [Header("Climbing")]
    public float climbSpeed = 1.5f;
    [Tooltip("Seconds a curtain holds before the cat starts sliding down it.")]
    public float curtainGrip = 1.6f;

    [Header("Paw")]
    public float swipeForce = 0.6f;
    public float swipeRange = 0.28f;
    public float swipeCooldown = 0.25f;
    public float bodyPushForce = 10f;

    [Header("Parts (filled in by the Build Room menu)")]
    public Transform cameraTransform;
    public CatRig rig;

    CharacterController cc;
    CatVoice voice;
    Vector3 horizontalVelocity;
    Vector3 spawnPoint;
    float verticalVelocity;
    float coyoteTimer, jumpBuffer;
    float swipeTime = -10f;
    bool wasGrounded = true;
    float stillTime, revealedUntil, climbTime, nextClimb;
    ClimbSurface wall;

    public float Speed { get { return Held ? 0f : new Vector2(horizontalVelocity.x, horizontalVelocity.z).magnitude; } }
    /// 1 when rested, 0 when out of breath.
    public float Stamina { get; private set; }
    public bool Exhausted { get; private set; }
    public bool Held { get; private set; }
    public bool Climbing { get { return wall != null; } }
    /// Sitting still in a hiding spot.
    public bool Hidden { get; private set; }

    void Awake()
    {
        cc = GetComponent<CharacterController>();
        voice = GetComponent<CatVoice>();
        spawnPoint = transform.position;
        Stamina = 1f;
    }

    void Update()
    {
        float dt = Mathf.Min(Time.deltaTime, 0.04f);
        if (dt <= 0f || Held) return;

        if (Climbing) Climb(dt);
        else Locomote(dt);
        // While the cursor is free, the first click only returns to the game and does not swipe.
        if (!Climbing && GameInput.Swipe() && Cursor.lockState == CursorLockMode.Locked && Time.time - swipeTime > swipeCooldown)
            DoSwipe();
        if (rig != null)
        {
            rig.Climb(Climbing, verticalVelocity, dt);
            rig.Rest = stillTime > 4f && !Climbing;
            rig.Animate(dt, horizontalVelocity.magnitude, runSpeed, wasGrounded || Climbing, Climbing ? 0f : verticalVelocity,
                (Time.time - swipeTime) / 0.24f, voice != null ? voice.MeowAmount() : 0f);
        }

        stillTime = Speed < 0.15f && wasGrounded ? stillTime + dt : 0f;
        Hidden = stillTime > 0.25f && Time.time > revealedUntil && HidingSpot.At(transform.position) != null;

        if (transform.position.y < -5f) Respawn();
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
        bool running = GameInput.Run() && !Exhausted && direction.sqrMagnitude > 0.01f;
        Stamina = Mathf.Clamp01(Stamina + (running ? -dt / runTime : dt / recoverTime));
        if (Stamina <= 0f) Exhausted = true;
        else if (Stamina > 0.3f) Exhausted = false;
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

        if (cc.isGrounded && !wasGrounded && fallSpeed > 2.5f && rig != null)
            rig.Land(fallSpeed);
        wasGrounded = cc.isGrounded;

        // Claws out: jumping at something climbable grabs hold of it.
        if (wasGrounded || Time.time < nextClimb || direction.sqrMagnitude < 0.25f) return;
        wall = ClimbSurface.InReach(transform.position, direction);
        climbTime = 0f;
        if (wall != null) verticalVelocity = 0f;
    }

    // ---------- Claws ----------

    /// Jump at a curtain or the sisal wall to hang on. Forward and back climb, sideways shuffles, jump leaps off.
    void Climb(float dt)
    {
        climbTime += dt;
        Vector2 g = GameInput.Move();
        bool slipping = wall.curtain && climbTime > curtainGrip;
        verticalVelocity = slipping ? Mathf.MoveTowards(verticalVelocity, -1.3f, 5f * dt) : g.y * climbSpeed * (wall.curtain ? 0.8f : 1f);
        if (slipping && wall.Shred() && GameManager.Instance != null) GameManager.Instance.OnShredded(transform.position);

        Vector3 at = wall.Local(transform.position);
        Vector3 to = new Vector3(Mathf.Clamp(at.x + g.x * 0.8f * dt, wall.width * -0.5f, wall.width * 0.5f), Mathf.Min(at.y + verticalVelocity * dt, wall.height - 0.2f), 0.17f);
        cc.Move(wall.World(to) - transform.position);
        transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(wall.Out * -1f), 1f - Mathf.Exp(-16f * dt));
        horizontalVelocity = Vector3.zero;

        if (GameInput.Jump())
        {
            // Pushing sideways or up aims the leap.
            Vector3 side = wall.transform.rotation * Vector3.right;
            horizontalVelocity = side * (g.x * 2.8f) + wall.Out * (g.x == 0f ? 2.4f : 0.7f);
            verticalVelocity = g.y >= 0f ? 5.2f : 1.5f;
            LetGo();
        }
        else if (at.y < 0.02f && verticalVelocity < 0f) LetGo();
    }

    void LetGo()
    {
        wall = null;
        nextClimb = Time.time + 0.45f;
        wasGrounded = false;
        coyoteTimer = 0f;
        jumpBuffer = 0f;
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

    // ---------- Being caught ----------

    /// The owner looked behind the curtain.
    public void Reveal()
    {
        Hidden = false;
        revealedUntil = Time.time + 2f;
    }

    public void PickUp()
    {
        Held = true;
        Hidden = false;
        wall = null;
        cc.enabled = false;
    }

    /// Hangs the cat from a hand by the back of the neck, facing away from whoever holds it.
    public void Dangle(Vector3 grip, Quaternion holder, float wriggle, float dt)
    {
        transform.rotation = holder * Quaternion.Euler(-58f, Mathf.Sin(Time.time * 2f) * 7f, 0f);
        if (rig != null) rig.AnimateHeld(dt, wriggle);
        // Line up the loose skin behind the ears with the hand, whatever the body is doing.
        Transform neck = rig != null ? rig.Find("Neck") : null;
        Vector3 scruff = neck != null ? neck.position - transform.position + transform.rotation * new Vector3(0f, 0.055f, 0f) : Vector3.up * 0.3f;
        transform.position = grip - scruff;
    }

    public void Drop(Vector3 velocity)
    {
        Held = false;
        Vector3 facing = new Vector3(velocity.x, 0f, velocity.z);
        transform.rotation = facing.sqrMagnitude > 0.01f ? Quaternion.LookRotation(facing) : Quaternion.identity;
        cc.enabled = true;
        horizontalVelocity = facing;
        verticalVelocity = velocity.y;
        wasGrounded = false;
        Stamina = Mathf.Max(Stamina, 0.6f);
        Exhausted = false;
    }

    public void Respawn()
    {
        wall = null;
        cc.enabled = false;
        transform.position = spawnPoint;
        transform.rotation = Quaternion.identity;
        cc.enabled = true;
        horizontalVelocity = Vector3.zero;
        verticalVelocity = 0f;
    }
}
