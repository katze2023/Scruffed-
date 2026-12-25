using System.Collections.Generic;
using UnityEngine;

/// Running, sneaking, jumping and swiping. CatRig turns the result into body language.
[RequireComponent(typeof(CharacterController))]
public class CatController : MonoBehaviour
{
    [Header("Movement (tweak these for game feel)")]
    public float walkSpeed = 2.3f;
    public float runSpeed = 5f;
    public float sneakSpeed = 0.75f;
    public float walkAcceleration = 13f;
    public float runAcceleration = 15f;
    [Range(0f, 1f)]
    [Tooltip("How well claws hold on the wooden floor at a run. On rugs they always hold.")]
    public float parquetGrip = 0.42f;
    public float airAcceleration = 7f;
    public float jumpHeight = 1.15f;
    [Tooltip("Seconds between pressing jump and leaving the floor.")]
    public float windUp = 0.07f;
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
    float coyoteTimer, jumpBuffer, leaving;   // "leaving" runs down while the cat crouches for a jump
    float swipeTime = -10f;
    bool wasGrounded = true;
    float stillTime, revealedUntil, climbTime, nextClimb;
    float scramble, nextScramble, skid, startle, nextBonk;
    Vector3 heard;
    float heardUntil;
    ClimbSurface wall;

    public float Speed { get { return Held ? 0f : new Vector2(horizontalVelocity.x, horizontalVelocity.z).magnitude; } }
    /// 1 when rested, 0 when out of breath.
    public float Stamina { get; private set; }
    public bool Exhausted { get; private set; }
    public bool Held { get; private set; }
    public bool Climbing { get { return wall != null; } }
    /// Slow, low and silent.
    public bool Sneaking { get; private set; }
    /// Sitting still in a hiding spot.
    public bool Hidden { get; private set; }

    static OwnerBrain Owner { get { return GameManager.Instance != null ? GameManager.Instance.owner : null; } }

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

        if (GameInput.Sneak()) Sneaking = !Sneaking;
        if (Climbing) Climb(dt);
        else Locomote(dt);
        // While the cursor is free, the first click only returns to the game and does not swipe.
        if (!Climbing && GameInput.Swipe() && Cursor.lockState == CursorLockMode.Locked && Time.time - swipeTime > swipeCooldown)
            DoSwipe();

        stillTime = Speed < 0.15f && wasGrounded ? stillTime + dt : 0f;
        Hidden = stillTime > 0.25f && Time.time > revealedUntil && HidingSpot.At(transform.position) != null;
        startle = Mathf.MoveTowards(startle, 0f, dt * 0.6f);
        if (rig != null) Express(dt);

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
        if (running) Sneaking = false;
        Stamina = Mathf.Clamp01(Stamina + (running ? -dt / runTime : dt / recoverTime));
        if (Stamina <= 0f) Exhausted = true;
        else if (Stamina > 0.3f) Exhausted = false;

        float speed = horizontalVelocity.magnitude;
        Vector3 wanted = direction * (running ? runSpeed : Sneaking ? sneakSpeed : walkSpeed);
        bool fast = running || speed > walkSpeed + 0.4f, slippery = grounded && !SoftFloor.At(transform.position);
        float acceleration = !grounded ? airAcceleration : fast ? runAcceleration * (slippery ? parquetGrip : 1f) : walkAcceleration;

        // From a standstill to full speed on varnished oak: the legs leave before the cat does.
        if (running && slippery && speed < 1.3f && Time.time > nextScramble)
        {
            scramble = 0.42f;
            nextScramble = Time.time + 2.5f;
            if (voice != null) voice.PlayScrabble();
        }
        if (scramble > 0f) acceleration *= (scramble -= dt) > 0f && slippery ? 0.4f : 1f;

        // What the floor cannot deliver turns into a slide.
        Vector3 missing = wanted - horizontalVelocity;
        float against = speed > 0.1f ? Mathf.Max(0f, -Vector3.Dot(missing, horizontalVelocity) / speed) : 0f;
        float sideways = speed > 0.1f ? Vector3.ProjectOnPlane(missing, horizontalVelocity).magnitude : 0f;
        float sliding = fast && slippery ? Mathf.Clamp01((against + sideways - 1.2f) / 2.4f) : 0f;
        if (sliding > 0.5f && skid < 0.2f && speed > 3f && voice != null) voice.PlayScrabble();
        skid = Mathf.MoveTowards(skid, sliding, dt * 7f);
        horizontalVelocity = Vector3.MoveTowards(horizontalVelocity, wanted, acceleration * dt);

        if (direction.sqrMagnitude > 0.01f)
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(direction), 1f - Mathf.Exp(-Mathf.Lerp(turnSpeed, turnSpeed * 0.7f, speed / runSpeed) * dt));

        // Forgive jumps pressed just after leaving a ledge or just before landing.
        coyoteTimer = grounded ? 0.12f : coyoteTimer - dt;
        jumpBuffer = GameInput.Jump() ? 0.12f : jumpBuffer - dt;

        if (grounded && verticalVelocity < 0f) verticalVelocity = -2f;
        if (jumpBuffer > 0f && coyoteTimer > 0f && leaving <= 0f)
        {
            leaving = windUp;
            jumpBuffer = 0f;
        }
        if (leaving > 0f && (leaving -= dt) <= 0f)
        {
            verticalVelocity = Mathf.Sqrt(2f * gravity * jumpHeight);
            coyoteTimer = 0f;
        }
        verticalVelocity -= gravity * dt;

        float fallSpeed = -verticalVelocity;
        CollisionFlags flags = cc.Move((horizontalVelocity + Vector3.up * verticalVelocity) * dt);
        if ((flags & CollisionFlags.Above) != 0 && verticalVelocity > 0f) verticalVelocity = 0f;

        if (cc.isGrounded && !wasGrounded && fallSpeed > 2.5f)
        {
            if (rig != null) rig.Land(fallSpeed);
            if (voice != null) voice.PlayLanding(fallSpeed);
            Noise((slippery ? 1.2f : 0.5f) + fallSpeed * (slippery ? 0.55f : 0.25f));
        }
        wasGrounded = cc.isGrounded;

        // Claws out: jumping at something climbable grabs hold of it.
        if (wasGrounded || Time.time < nextClimb || direction.sqrMagnitude < 0.25f) return;
        wall = ClimbSurface.InReach(transform.position, direction);
        climbTime = 0f;
        if (wall != null) verticalVelocity = 0f;
    }

    // ---------- Body language ----------

    void Express(float dt)
    {
        OwnerBrain owner = Owner;
        Vector3 toOwner = owner != null ? owner.transform.position - transform.position : Vector3.forward * 99f;
        float near = new Vector2(toOwner.x, toOwner.z).magnitude;
        float alarm = owner == null || owner.Stars == 0 ? 0f : owner.SeesCat && near < 5f ? 1f : 0.35f;

        // The owner is always interesting, but an angry owner is more so. A crash beats both.
        rig.Interest = null;
        if (Time.time < heardUntil) rig.Interest = heard;
        else if (near < (alarm > 0f ? 7f : 3.2f) && (alarm > 0f || (Speed < 0.3f && Mathf.PerlinNoise(Time.time * 0.13f, 7f) > 0.42f)))
            rig.Interest = owner.transform.position + Vector3.up * (alarm > 0f ? 1.1f : 1.55f);

        rig.Doing = Pastime(alarm);
        CatRig.Motion m = new CatRig.Motion();
        m.velocity = horizontalVelocity;
        m.vertical = verticalVelocity;
        m.grounded = wasGrounded || Climbing;
        m.sneaking = (Sneaking || Hidden) && !Climbing;
        m.climbing = Climbing;
        m.windUp = leaving > 0f ? 1f : 0f;
        m.scramble = Mathf.Clamp01(scramble * 5f);
        m.skid = skid;
        m.swipe = (Time.time - swipeTime) / 0.26f;
        m.meow = voice != null ? voice.MeowAmount() : 0f;
        m.hiss = voice != null ? voice.HissAmount() : 0f;
        m.alarm = alarm;
        m.startle = Mathf.Clamp01(startle);
        rig.Animate(dt, m);

        if (rig.Steps == 0 || Sneaking || !wasGrounded) return;
        bool soft = SoftFloor.At(transform.position);
        if (voice != null) voice.PlayStep(Speed / runSpeed, soft);
        if (Speed > walkSpeed + 0.5f) Noise(soft ? 1.5f : 4.2f);
        else if (Speed > sneakSpeed + 0.4f) Noise(soft ? 0.6f : 1.6f);
    }

    /// What a cat does with a free minute.
    CatRig.Idle Pastime(float alarm)
    {
        if (Hidden || alarm > 0f || Climbing || Sneaking) return CatRig.Idle.Stand;
        if (stillTime < 4f) return CatRig.Idle.Stand;
        if (stillTime < 10f) return CatRig.Idle.Sit;
        if (stillTime < 17f) return CatRig.Idle.Groom;
        if (stillTime < 21f) return CatRig.Idle.Sit;
        if (stillTime < 24f) return CatRig.Idle.Stretch;
        return stillTime < 42f ? CatRig.Idle.Lie : CatRig.Idle.Sleep;
    }

    /// Something gave the cat a fright. From 0 to 1.
    public void Startle(float amount) { startle = Mathf.Max(startle, amount); }

    /// Something fell over somewhere.
    public void Notice(Vector3 where)
    {
        heard = where;
        heardUntil = Time.time + 1.6f;
        float away = (where - transform.position).magnitude;
        if (away < 2.5f) Startle(0.55f - away * 0.15f);
    }

    /// Paws on wood carry further than cats think.
    void Noise(float radius)
    {
        if (Owner != null) Owner.HearCat(transform.position, radius);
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

    // The cat shoves whatever it walks into. Walls shove back.
    void OnControllerColliderHit(ControllerColliderHit hit)
    {
        Rigidbody rb = hit.collider.attachedRigidbody;
        if (rb == null && Mathf.Abs(hit.normal.y) < 0.3f && Time.time > nextBonk && Vector3.Dot(horizontalVelocity, hit.normal) < -3.4f)
        {
            nextBonk = Time.time + 1.2f;
            horizontalVelocity = Vector3.ProjectOnPlane(horizontalVelocity, hit.normal) * 0.4f + hit.normal * 1.1f;
            Startle(0.7f);
            CatCamera.Shake(0.18f);
            if (voice != null) voice.PlayLanding(7f);
            Noise(5.5f);
        }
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
        Hidden = Sneaking = false;
        wall = null;
        leaving = scramble = skid = 0f;
        cc.enabled = false;
    }

    /// Hangs the cat from a hand by the back of the neck, facing away from whoever holds it.
    public void Dangle(Vector3 grip, Quaternion holder, float wriggle, float dt)
    {
        transform.rotation = holder * Quaternion.Euler(-58f, Mathf.Sin(Time.time * 2f) * 7f, 0f);
        if (rig != null) rig.AnimateHeld(dt, wriggle);
        // Line up the loose skin behind the ears with the hand, whatever the body is doing.
        Transform neck = rig != null ? rig.Find("Neck") : null;
        Vector3 scruff = neck != null ? neck.position - transform.position + transform.rotation * new Vector3(0f, 0.035f, 0f) : Vector3.up * 0.3f;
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
        Startle(1f);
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
        if (rig != null) rig.Regroup();
    }
}
