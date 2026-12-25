using UnityEngine;

/// The cat's body language. Paws are planted in the world and the body moves over them, the way real cats walk, trot and gallop.
/// Everything else hangs on that: a spine that folds, shoulder blades that rise, a tail that follows, ears, eyes, claws and fur.
public class CatRig : BoneRig
{
    public enum Idle { Stand, Sit, Groom, Lie, Sleep, Stretch }

    /// What the controller knows. Filled in before every call to Animate.
    public struct Motion
    {
        public Vector3 velocity;     // along the floor, in world space
        public float vertical;       // up or down
        public bool grounded, sneaking, climbing;
        public float windUp;         // 0 to 1: crouching for a jump
        public float scramble;       // 0 to 1: paws spinning on a slippery floor
        public float skid;           // 0 to 1: all four paws sliding
        public float swipe;          // 0 to 1 while a paw is out, anything else means no
        public float meow, hiss;     // 0 to 1
        public float alarm;          // 0 calm, 1 running for its dignity
        public float startle;        // 0 to 1: every hair on end
    }

    [Header("Gait")]
    [Tooltip("Metres per stride at 0.5, 0.75, 1.1, 1.6, 2.4, 3.4 and 5 metres per second.")]
    public float[] strideLength = { 0.36f, 0.44f, 0.54f, 0.64f, 0.80f, 1.02f, 1.42f };
    [Tooltip("How far one paw can push along the floor before it has to let go.")]
    public float longestPush = 0.30f;

    /// What the cat does while it stands still.
    public Idle Doing { get; set; }
    /// Something worth looking at, in world space.
    public Vector3? Interest { get; set; }
    /// How many paws touched down in this frame.
    public int Steps { get; private set; }

    static readonly float[] StrideSpeeds = { 0.5f, 0.75f, 1.1f, 1.6f, 2.4f, 3.4f, 5f };
    // When each paw touches down, as a fraction of the stride: front right, front left, back right, back left.
    static readonly float[] Walk = { 0.75f, 0.25f, 0.5f, 0f }, Trot = { 1f, 0.5f, 0.5f, 0f }, Gallop = { 1.42f, 0.52f, 0.09f, 0f };

    struct Shape
    {
        public float height, forward;                              // of the hips, in metres
        public float hips, spine, spine2, chest, neck, neck2, head;   // degrees, positive tips the front down
        public float frontZ, backZ, backX, frontHeel, backHeel;    // where the paws go, and how flat the feet lie
        public float tail, curl, wrap;                             // at the root, per joint, and sideways per joint
        public float roll, coil, curled;                           // over onto its side, spine into a ring, and 0 to 1: legs folded in

        public static Shape Mix(Shape a, Shape b, float t)
        {
            Shape s;
            s.height = Mathf.Lerp(a.height, b.height, t);
            s.forward = Mathf.Lerp(a.forward, b.forward, t);
            s.hips = Mathf.Lerp(a.hips, b.hips, t);
            s.spine = Mathf.Lerp(a.spine, b.spine, t);
            s.spine2 = Mathf.Lerp(a.spine2, b.spine2, t);
            s.chest = Mathf.Lerp(a.chest, b.chest, t);
            s.neck = Mathf.Lerp(a.neck, b.neck, t);
            s.neck2 = Mathf.Lerp(a.neck2, b.neck2, t);
            s.head = Mathf.Lerp(a.head, b.head, t);
            s.frontZ = Mathf.Lerp(a.frontZ, b.frontZ, t);
            s.backZ = Mathf.Lerp(a.backZ, b.backZ, t);
            s.backX = Mathf.Lerp(a.backX, b.backX, t);
            s.frontHeel = Mathf.Lerp(a.frontHeel, b.frontHeel, t);
            s.backHeel = Mathf.Lerp(a.backHeel, b.backHeel, t);
            s.tail = Mathf.Lerp(a.tail, b.tail, t);
            s.curl = Mathf.Lerp(a.curl, b.curl, t);
            s.wrap = Mathf.Lerp(a.wrap, b.wrap, t);
            s.roll = Mathf.Lerp(a.roll, b.roll, t);
            s.coil = Mathf.Lerp(a.coil, b.coil, t);
            s.curled = Mathf.Lerp(a.curled, b.curled, t);
            return s;
        }
    }

    static readonly Shape Standing = new Shape { tail = 24f, curl = 5f };
    static readonly Shape Sneaking = new Shape { height = -0.074f, hips = 3f, spine = -3f, spine2 = -1f, chest = 2f, neck = 34f, neck2 = 10f, head = -36f, backZ = 0.012f, tail = -12f, curl = 4f };
    static readonly Shape Sitting = new Shape { height = -0.130f, forward = 0.018f, hips = -50f, spine = 8f, spine2 = 8f, chest = 10f, neck = 10f, neck2 = 8f, head = 6f, frontZ = -0.026f, backZ = 0.100f, backX = 0.014f, backHeel = -50f, tail = 36f, wrap = 21f };
    static readonly Shape Lying = new Shape { height = -0.140f, hips = -6f, spine = 2f, spine2 = 2f, chest = 2f, neck = 4f, frontZ = 0.080f, backZ = 0.046f, backX = 0.014f, frontHeel = -48f, backHeel = -57f, tail = -32f, wrap = 17f };
    // Curled up, nose to tail
    static readonly Shape Asleep = new Shape { height = -0.135f, forward = 0.075f, hips = 2f, spine = 3f, spine2 = 3f, chest = 4f, neck = 16f, neck2 = 8f, head = -4f, roll = -44f, coil = -33f, curled = 1f, tail = -26f, wrap = 18f };
    static readonly Shape Stretching = new Shape { height = 0.008f, hips = 25f, spine = 2f, spine2 = -2f, chest = -10f, neck = -20f, neck2 = -10f, head = 2f, frontZ = 0.100f, frontHeel = -30f, tail = 40f, curl = 8f };
    static readonly Shape Crouching = new Shape { height = -0.060f, hips = -5f, spine = 5f, spine2 = 2f, chest = 2f, neck = -4f, neck2 = -4f, head = -8f, backZ = 0.020f, tail = 6f };
    static readonly Shape Arching = new Shape { height = 0.014f, hips = -25f, spine = 21f, spine2 = 19f, chest = 8f, neck = 8f, neck2 = 6f, head = -14f, frontZ = -0.026f, backZ = 0.040f, tail = 112f, curl = -5f };

    class Leg
    {
        public bool front, air;
        public float side, start, progress, lift;
        public Bone blade, upper, lower, paw, toes;
        public Vector3 at, from;        // in world space
    }

    readonly Leg[] legs = new Leg[4];
    readonly Bone[] tail = new Bone[8];
    readonly Vector2[] tailAngle = new Vector2[8], tailSpeed = new Vector2[8];
    Bone hips, spine, spine2, chest, neck, neck2, head, jaw;
    readonly Bone[] ears = new Bone[2], eyes = new Bone[2], whiskers = new Bone[2];

    Shape shape = Standing;
    Quaternion lastRotation = Quaternion.identity;
    Vector3 lastVelocity;
    float stride, gait, move, run, air, sneak, wind, arch, climb, climbStride, turnRate, lean, bounce, bounceSpeed, pitch;
    float blink, nextBlink = 2f, slowBlink, pupil = 0.3f, earBack, earTimer = 2f, earTwitch, jawAngle, claws, puff, tongue, groom, breath;
    Vector2 gaze, gazeSpeed;
    int twitching;
    bool awake;

    protected override void Awake()
    {
        base.Awake();
        hips = Get("Hips"); spine = Get("Spine"); spine2 = Get("Spine2"); chest = Get("Chest");
        neck = Get("Neck"); neck2 = Get("Neck2"); head = Get("Head"); jaw = Get("Jaw");
        for (int i = 0; i < 4; i++)
        {
            string tag = i % 2 == 0 ? "R" : "L", part = i < 2 ? "Front" : "Back";
            Leg leg = new Leg { front = i < 2, side = i % 2 == 0 ? 1f : -1f, blade = i < 2 ? Get("Scapula" + tag) : null };
            leg.upper = Get(part + "Upper" + tag); leg.lower = Get(part + "Lower" + tag); leg.paw = Get(part + "Paw" + tag); leg.toes = Get(part + "Toes" + tag);
            legs[i] = leg;
        }
        for (int i = 0; i < 2; i++)
        {
            string tag = i == 0 ? "R" : "L";
            ears[i] = Get("Ear" + tag); eyes[i] = Get("Eye" + tag); whiskers[i] = Get("Whiskers" + tag);
        }
        for (int i = 0; i < tail.Length; i++) tail[i] = Get("Tail" + (i + 1));
        lastRotation = transform.rotation;
    }

    /// The floor came up to meet the cat.
    public void Land(float fallSpeed)
    {
        bounceSpeed = -Mathf.Min(fallSpeed, 9f) * 0.26f;
        foreach (Leg leg in legs) Plant(leg, leg.at);
    }

    /// Gathers all four paws under the body, for example after the cat has been carried somewhere.
    public void Regroup()
    {
        foreach (Leg leg in legs) Plant(leg, Home(leg));
        lastRotation = transform.rotation;
        lastVelocity = Vector3.zero;
    }

    // ---------- Main ----------

    public void Animate(float dt, Motion m)
    {
        if (visual == null || dt <= 0f) return;
        if (!awake) { awake = true; Regroup(); }
        float speed = m.velocity.magnitude;
        float yawStep = Mathf.DeltaAngle(lastRotation.eulerAngles.y, transform.rotation.eulerAngles.y);
        turnRate = Ease(turnRate, Mathf.Clamp(yawStep / dt, -500f, 500f), 14f, dt);
        lastRotation = transform.rotation;
        Vector3 push = Quaternion.Inverse(transform.rotation) * (m.velocity - lastVelocity) / dt;
        lastVelocity = m.velocity;

        move = Ease(move, Mathf.Clamp01(speed / 0.5f), 12f, dt);
        run = Ease(run, Mathf.Clamp01((speed - 2.7f) / 0.9f), 7f, dt);
        gait = Ease(gait, Mathf.Clamp01((speed - 1.05f) / 0.5f) + run, 8f, dt);
        air = Ease(air, m.grounded || m.climbing ? 0f : 1f, m.grounded ? 24f : 13f, dt);
        sneak = Ease(sneak, m.sneaking ? 1f : 0f, 8f, dt);
        wind = Ease(wind, m.windUp, 30f, dt);
        arch = Ease(arch, m.hiss, 14f, dt);
        climb = Mathf.MoveTowards(climb, m.climbing ? 1f : 0f, dt * 7f);
        if (m.climbing) climbStride = Mathf.Repeat(climbStride + m.vertical * 3.6f * dt, 1f);
        breath += dt * Mathf.Lerp(2.1f, 9f, run * 0.7f + m.alarm * 0.3f);

        Shape target = Doing == Idle.Sit || Doing == Idle.Groom ? Sitting : Doing == Idle.Lie ? Lying : Doing == Idle.Sleep ? Asleep : Doing == Idle.Stretch ? Stretching : Standing;
        shape = Shape.Mix(shape, target, 1f - Mathf.Exp(-(speed > 0.1f || air > 0.3f ? 14f : Doing == Idle.Sleep ? 2.2f : 4.2f) * dt));   // nobody hurries into a nap
        Shape now = Shape.Mix(Shape.Mix(shape, Sneaking, sneak), Crouching, wind);
        now = Shape.Mix(now, Arching, arch * (1f - 0.6f * move));

        // Legs give way under a landing and push back up.
        bounceSpeed += (-bounce * 420f - bounceSpeed * 26f) * dt;
        bounce = Mathf.Clamp(bounce + bounceSpeed * dt, -0.085f, 0.03f);

        PlaceVisual(dt, m, speed);
        Stride(dt, m, speed, now);
        Body(dt, m, speed, now, push);
        for (int i = 0; i < 4; i++) MoveLeg(i, dt, m, now);
        Look(dt, m, speed, now);
        Face(dt, m, speed);
        Tail(dt, m, speed, now, push);
    }

    /// Tilts the whole cat: into turns, along the arc of a jump and up the wall.
    void PlaceVisual(float dt, Motion m, float speed)
    {
        lean = Ease(lean, m.grounded ? Mathf.Clamp(turnRate * speed * -0.011f, -15f, 15f) : 0f, 9f, dt);
        pitch = Ease(pitch, m.grounded || m.climbing ? 0f : Mathf.Clamp(m.vertical * -6.5f, -34f, 34f), m.grounded ? 20f : 9f, dt);
        Quaternion turn = Quaternion.Euler(pitch * (1f - climb) - climb * 86f, 0f, lean);
        // Jumps turn around the middle of the body, turns lean around the paws.
        Vector3 middle = new Vector3(0f, 0.19f * Mathf.Clamp01(Mathf.Abs(pitch) / 8f), 0f);
        visual.localRotation = turn;
        visual.localScale = Vector3.one;
        visual.localPosition = new Vector3(0f, -0.015f, 0f) + (middle - turn * middle) * (1f - climb) + new Vector3(0f, 0.10f, 0.155f) * climb;
    }

    void Body(float dt, Motion m, float speed, Shape s, Vector3 push)
    {
        float ground = move * (1f - air) * (1f - climb), cycle = stride * 2f * Mathf.PI, walk = 1f - Mathf.Clamp01(gait);
        // A galloping cat is a spring: it folds up with the back paws in front of the front paws, then opens out.
        float fold = Mathf.Cos(cycle - 0.87f * 2f * Mathf.PI) * run * ground;
        float trot = Mathf.Clamp01(gait) * (1f - run) * ground;
        float sway = Mathf.Sin(cycle + 0.5f) * walk * ground;
        float hop = trot * 0.007f * Mathf.Cos(cycle * 2f + 0.6f) + run * ground * 0.016f * Mathf.Cos((stride - 0.88f) * 4f * Mathf.PI);
        float inhale = Mathf.Sin(breath) * (1f - move);
        float stretch = air * Mathf.Clamp(m.vertical / 5f, -0.6f, 1f);     // long on the way up, gathered on the way down
        float bank = Mathf.Clamp(turnRate * 0.045f, -14f, 14f) * (1f - air);
        float hang = climb * -0.045f;

        float height = s.height * (1f - climb) + bounce + hop + hang - run * ground * 0.012f - Mathf.Clamp01(push.z * -0.05f) * 0.018f * ground - m.scramble * 0.03f;
        Turn(hips, Quaternion.Euler(s.hips - fold * 21f + stretch * 7f + bounce * 60f - Mathf.Clamp(push.z * 0.35f, -7f, 7f) * ground, sway * 4f - bank, sway * 3f + s.roll),
            new Vector3(s.curled * 0.115f, height, s.forward + fold * 0.012f));
        Coil(spine, s.coil * 0.95f, s.spine + fold * 18f - stretch * 7f + inhale * 0.4f, sway * -3f + bank * 0.8f);
        Coil(spine2, s.coil, s.spine2 + fold * 15f - stretch * 6f + inhale * -0.6f, sway * -3f + bank * 0.8f, sway * -2f);
        Coil(chest, s.coil, s.chest + fold * 4f + stretch * 2f + inhale * 0.5f, sway * -1.5f + bank * 0.6f, sway * -3f);
    }

    /// Pose, plus a turn along the floor that ignores which way up the body is.
    void Coil(Bone b, float along, float tip, float yaw = 0f, float roll = 0f)
    {
        Quaternion before = b.parent != null ? b.parent.turned : Quaternion.identity;
        Turn(b, Quaternion.Inverse(before) * Quaternion.Euler(0f, along, 0f) * before * Quaternion.Euler(tip, yaw, roll));
    }

    // ---------- Paws ----------

    static float Curve(float[] x, float[] y, float at)
    {
        for (int i = 1; i < x.Length; i++)
            if (at < x[i]) return Mathf.Lerp(y[i - 1], y[i], (at - x[i - 1]) / (x[i] - x[i - 1]));
        return y[y.Length - 1];
    }

    /// Where a paw belongs when the cat stands still, on the floor below it.
    Vector3 Home(Leg leg) { return Home(leg, shape, 0f, Vector3.zero); }

    Vector3 Home(Leg leg, Shape s, float turn, Vector3 ahead)
    {
        Vector3 p = leg.toes.restPoint;
        p.x += leg.front ? 0f : leg.side * s.backX;
        p.z += leg.front ? s.frontZ : s.backZ;
        // At speed the paws come in towards the middle, as if the cat walked along a line.
        p.x *= 1f - 0.35f * move;
        return transform.position + ahead + Quaternion.Euler(0f, transform.rotation.eulerAngles.y + turn, 0f) * new Vector3(p.x, 0f, p.z);
    }

    float FloorUnder(Vector3 p)
    {
        RaycastHit hit;
        float feet = transform.position.y - 0.015f;
        Vector3 from = new Vector3(p.x, feet + 0.2f, p.z);
        if (Physics.Raycast(from, Vector3.down, out hit, 0.36f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)) return hit.point.y;
        return feet;
    }

    void Plant(Leg leg, Vector3 at)
    {
        leg.air = false;
        leg.lift = 0f;
        leg.at = new Vector3(at.x, FloorUnder(at) + leg.toes.restPoint.y, at.z);
    }

    /// Moves the paws through the stride. A paw on the floor stays where it is until its turn comes.
    void Stride(float dt, Motion m, float speed, Shape s)
    {
        Steps = 0;
        if (air > 0.5f || climb > 0.5f || !m.grounded) { Float(dt, m); return; }

        float length = Curve(StrideSpeeds, strideLength, Mathf.Max(speed, 0.5f));
        float rate = speed / length + m.scramble * 4.2f;
        float duty = Mathf.Min(Mathf.Lerp(0.64f, 0.46f, Mathf.Clamp01(gait)), longestPush / length);
        bool walking = speed > 0.12f || m.scramble > 0.1f;
        if (walking) stride = Mathf.Repeat(stride + rate * dt, 1f);
        float height = Mathf.Lerp(Mathf.Lerp(0.026f, 0.040f, Mathf.Clamp01(gait)), 0.055f, run) * (1f + 0.4f * sneak);

        for (int i = 0; i < 4; i++)
        {
            Leg leg = legs[i];
            // After a jump to somewhere else there is no point in walking there.
            if ((leg.at - transform.position).sqrMagnitude > 0.36f) Plant(leg, Home(leg));
            if (walking)
            {
                float offset = gait < 1f ? Mathf.Lerp(Walk[i], Trot[i], gait) : Mathf.Lerp(Trot[i], Gallop[i], gait - 1f);
                float phase = Mathf.Repeat(stride - offset + 2f, 1f);
                if (phase < duty)
                {
                    if (leg.air) { Plant(leg, leg.at); Steps++; }
                    // On parquet the paws slide with the cat, or spin away below it.
                    leg.at += (m.velocity * m.skid - transform.forward * (m.scramble * 1.5f)) * dt;
                    continue;
                }
                if (!leg.air) { leg.air = true; leg.from = leg.at; leg.start = phase; }
                leg.progress = Mathf.InverseLerp(leg.start, 1f, phase);
                float wait = (1f - phase) / rate, half = duty * 0.5f / rate;
                Vector3 to = Home(leg, s, turnRate * (wait + half) * 0.6f, m.velocity * (wait + half * (1f - m.scramble)));
                Swing(leg, to, height * (leg.front ? 1f : 0.8f));
            }
            else
            {
                Vector3 home = Home(leg, s, 0f, Vector3.zero);
                if (!leg.air)
                {
                    Vector3 off = leg.at - home;
                    off.y = 0f;
                    // One paw at each end of the cat stays on the floor.
                    if (off.magnitude < 0.022f || legs[i ^ 1].air) continue;
                    leg.air = true;
                    leg.from = leg.at;
                    leg.progress = 0f;
                }
                leg.progress += dt / 0.19f;
                Swing(leg, home, 0.022f);
                if (leg.progress >= 1f) { Plant(leg, home); Steps++; }
            }
        }
    }

    void Swing(Leg leg, Vector3 to, float height)
    {
        float t = Mathf.Clamp01(leg.progress), across = t * t * (3f - 2f * t);
        to.y = FloorUnder(to) + leg.toes.restPoint.y;
        leg.lift = Mathf.Sin(t * Mathf.PI);
        leg.at = Vector3.Lerp(leg.from, to, Mathf.Lerp(t, across, 0.6f)) + Vector3.up * (leg.lift * (height + Mathf.Max(0f, to.y - leg.from.y) * 0.5f));
    }

    /// Jumping, falling and climbing: the paws move with the body.
    void Float(float dt, Motion m)
    {
        float up = Mathf.Clamp(m.vertical / 4f, -1f, 1f);
        for (int i = 0; i < 4; i++)
        {
            Leg leg = legs[i];
            Vector3 p = leg.toes.restPoint;
            if (climb > 0.5f)
            {
                float phase = Mathf.Repeat(climbStride + (i == 0 || i == 3 ? 0f : 0.5f), 1f);
                bool pulling = phase < 0.62f;
                float along = pulling ? Mathf.Lerp(1f, -1f, phase / 0.62f) : Mathf.Lerp(-1f, 1f, (phase - 0.62f) / 0.38f);
                p += new Vector3(leg.side * 0.022f, pulling ? 0f : 0.022f * Mathf.Sin((phase - 0.62f) / 0.38f * Mathf.PI), along * 0.05f + (leg.front ? 0.05f : 0.03f));
            }
            // Front paws tuck on the way up and reach for the ground on the way down. Back paws do the opposite.
            else if (leg.front) p += new Vector3(0f, Mathf.Lerp(-0.005f, 0.055f, Mathf.Clamp01(up + 0.3f)), Mathf.Lerp(0.050f, 0.030f, Mathf.Clamp01(up)));
            else p += new Vector3(0f, Mathf.Lerp(0.030f, 0.004f, Mathf.Clamp01(up + 0.2f)), Mathf.Lerp(0.030f, -0.075f, Mathf.Clamp01(up + 0.2f)));
            leg.at = Vector3.Lerp(leg.at, visual.TransformPoint(p), 1f - Mathf.Exp(-26f * dt));
            leg.air = true;
            leg.from = leg.at;
            leg.start = 0f;
            leg.lift = climb > 0.5f ? 0f : 0.5f;
        }
    }

    void MoveLeg(int i, float dt, Motion m, Shape s)
    {
        Leg leg = legs[i];
        Bone root = leg.front ? chest : hips;
        Quaternion flat = Quaternion.Slerp(Quaternion.Inverse(visual.localRotation), Quaternion.identity, Mathf.Max(climb, air));
        Vector3 ball = visual.InverseTransformPoint(leg.at);

        // How far the paw is in front of its usual place under the shoulder or hip.
        float reach = ball.z - (On(root, leg.upper.restPoint).z + leg.toes.restPoint.z - leg.upper.restPoint.z);
        float swing = leg.lift * (1f - climb);
        float heel = (reach < 0f ? reach * (leg.front ? -230f : -300f) : reach * -70f) * (1f - air) + swing * (leg.front ? 62f : 16f) + (leg.front ? s.frontHeel : s.backHeel);
        float toe = swing * 26f + climb * 18f;
        // A crouching cat comes down on its heels, and its knees go out to the sides.
        float fold = leg.front ? 0f : Mathf.Clamp(ball.y - leg.toes.restPoint.y + leg.upper.restPoint.y - On(root, leg.upper.restPoint).y, 0f, 0.09f);
        if (s.backHeel > -20f) heel -= fold * 420f;

        // One paw is busy: hitting something, or being washed.
        float busy = 0f;
        if (i == 0 && m.swipe >= 0f && m.swipe < 1f)
        {
            float t = m.swipe, hit = Mathf.Sin(Mathf.Clamp01((t - 0.18f) / 0.82f) * Mathf.PI);
            busy = Mathf.Clamp01(Mathf.Min(t, 1f - t) * 7f);
            Vector3 aim = On(chest, new Vector3(0.030f, 0.150f, 0.150f)) + new Vector3(-0.030f * hit, 0.045f - 0.02f * hit, 0.020f + 0.105f * hit);
            ball = Vector3.Lerp(ball, aim, busy);
            heel = Mathf.Lerp(heel, 50f - 95f * hit, busy);
            toe = Mathf.Lerp(toe, -20f * hit, busy);
        }
        else if (i == 0 && groom > 0.01f)
        {
            busy = groom;
            float lick = Mathf.Sin(Time.time * 11f);
            Vector3 mouth = On(head, new Vector3(0.012f, 0.272f, 0.262f)) + new Vector3(0f, -0.010f + lick * 0.007f, 0.012f);
            ball = Vector3.Lerp(ball, mouth, busy);
            heel = Mathf.Lerp(heel, 78f, busy);
            toe = Mathf.Lerp(toe, 20f, busy);
        }

        Quaternion paw = flat * Quaternion.Euler(heel, 0f, 0f);
        Vector3 joint = ball - paw * (leg.toes.restPoint - leg.paw.restPoint);   // wrist or heel
        if (leg.front)
        {
            // The blade swings with the leg and pokes up between the shoulders of a crouching cat.
            float low = Mathf.Clamp(On(chest, chest.restPoint).y - chest.restPoint.y, -0.07f, 0.02f);
            float load = (1f - swing) * move * 0.005f;
            Turn(leg.blade, Quaternion.Euler(Mathf.Clamp(reach * -190f, -18f, 18f), 0f, 0f), chest.turned * new Vector3(0f, low * -0.22f + load, 0f));
        }
        Vector3 bend = leg.front ? new Vector3(leg.side * 0.10f, -0.2f, -1f) : new Vector3(leg.side * (0.22f + fold * 3f), 0.35f - fold * 6f, 1f);
        Reach(leg.upper, leg.lower, leg.paw, joint, flat * bend, root.turned);
        Set(leg.paw, paw);
        Set(leg.toes, flat * Quaternion.Euler(toe, 0f, 0f));
        if (s.curled < 0.01f) return;
        Quaternion turn = root.turned;
        Fold(leg.upper, ref turn, leg.front ? 20f : -40f, s.curled);
        Fold(leg.lower, ref turn, leg.front ? -99f : 65f, s.curled);
        Fold(leg.paw, ref turn, leg.front ? 59f : -85f, s.curled);
        Fold(leg.toes, ref turn, leg.front ? 10f : 0f, s.curled);
    }

    /// Bends a joint by a fixed angle instead of reaching for the floor.
    void Fold(Bone b, ref Quaternion turn, float angle, float amount)
    {
        turn *= Quaternion.Euler(angle, 0f, 0f);
        Set(b, Quaternion.Slerp(b.turned, turn, amount));
    }

    // ---------- Head ----------

    void Look(float dt, Motion m, float speed, Shape s)
    {
        // Cats look in quick small jumps rather than in sweeps.
        Vector2 wanted = Vector2.zero;
        float time = Time.time;
        if (Interest.HasValue && groom < 0.3f && Doing != Idle.Sleep)
        {
            Vector3 to = visual.InverseTransformPoint(Interest.Value) - On(chest, head.restPoint);
            float flat = new Vector2(to.x, to.z).magnitude;
            wanted = new Vector2(Mathf.Clamp(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, -78f, 78f), Mathf.Clamp(Mathf.Atan2(-to.y, flat) * Mathf.Rad2Deg, -48f, 40f));
        }
        else if (speed < 0.2f && Doing != Idle.Sleep)
            wanted = new Vector2((Mathf.PerlinNoise(Mathf.Floor(time * 0.7f) * 0.37f, 3f) - 0.5f) * 90f, (Mathf.PerlinNoise(9f, Mathf.Floor(time * 0.7f) * 0.41f) - 0.5f) * 24f);
        wanted *= 1f - Mathf.Max(run * 0.7f, climb);
        gazeSpeed += ((wanted - gaze) * 150f - gazeSpeed * 20f) * dt;
        gaze += gazeSpeed * dt;

        groom = Mathf.MoveTowards(groom, Doing == Idle.Groom && speed < 0.1f && m.grounded ? 1f : 0f, dt * 2.6f);
        float lick = groom * Mathf.Sin(time * 11f);
        // The head stays level while the body pitches below it.
        float level = -Mathf.Clamp(Tilt(chest) - (s.hips + s.spine + s.spine2 + s.chest), -30f, 30f) * 0.8f * (1f - s.curled);
        float call = m.meow * 20f + m.hiss * -6f;
        float bob = Mathf.Cos(stride * 4f * Mathf.PI) * 1.4f * move * (1f - run);
        Coil(neck, s.coil * 1.25f, s.neck + gaze.y * 0.25f + level * 0.5f + run * 16f - call * 0.4f + climb * -26f + groom * 14f - air * pitch * 0.4f, gaze.x * 0.30f + groom * 14f, s.curled * 10f);
        Coil(neck2, s.coil * 1.1f, s.neck2 + gaze.y * 0.30f + level * 0.3f + bob - call * 0.3f + climb * -14f + groom * 20f - air * pitch * 0.3f, gaze.x * 0.32f + groom * 10f, s.curled * 10f);
        Coil(head, s.coil * 0.6f, s.head + gaze.y * 0.45f + level * 0.2f - run * 12f - bob - call * 0.6f + groom * 26f + lick * 5f - air * pitch * 0.2f, gaze.x * 0.38f + groom * 6f, gaze.x * -0.05f + groom * -8f);
    }

    /// How far a bone tips forward, in degrees.
    static float Tilt(Bone b)
    {
        Vector3 f = b.turned * Vector3.forward;
        return Mathf.Atan2(-f.y, new Vector2(f.x, f.z).magnitude) * Mathf.Rad2Deg;
    }

    void Face(float dt, Motion m, float speed)
    {
        float time = Time.time;
        bool sleeping = Doing == Idle.Sleep;

        // Jaw and tongue
        float yawn = Doing == Idle.Stretch ? Mathf.Sin(Mathf.Clamp01(shape.hips / 24f) * Mathf.PI * 0.5f) : 0f;
        float lick = groom * Mathf.Clamp01(0.55f + 0.6f * Mathf.Sin(time * 11f + 0.8f));
        jawAngle = Ease(jawAngle, Mathf.Max(m.meow * 30f, Mathf.Max(m.hiss * 26f, yawn * 44f)) + lick * 9f, 24f, dt);
        tongue = Ease(tongue, lick + yawn * 0.35f, 26f, dt);
        Pose(jaw, jawAngle);
        Show("Tongue", tongue);

        // Ears listen, point back at speed and lie flat in an argument.
        earBack = Ease(earBack, Mathf.Clamp01(run * 0.55f + air * 0.35f + m.hiss + m.alarm * 0.30f + climb * 0.3f), 11f, dt);
        earTimer -= dt;
        if (earTimer < 0f)
        {
            earTimer = Random.Range(0.8f, 4f);
            earTwitch = 1f;
            twitching = Random.Range(0, 2);
        }
        earTwitch = Mathf.MoveTowards(earTwitch, 0f, dt * 5.5f);
        for (int i = 0; i < 2; i++)
        {
            float s = i == 0 ? 1f : -1f, flick = i == twitching ? Mathf.Sin(earTwitch * Mathf.PI) * 26f : 0f;
            float listen = Mathf.Clamp(gaze.x * s * 0.35f, -10f, 28f);
            Pose(ears[i], earBack * -34f, s * (earBack * 62f + flick + listen), s * earBack * -40f);
            Pose(eyes[i], Mathf.Clamp(gaze.y * 0.12f + gazeSpeed.y * 0.01f, -9f, 9f), Mathf.Clamp(gaze.x * 0.10f + gazeSpeed.x * 0.01f, -12f, 12f));
            Pose(whiskers[i], 0f, s * (m.swipe >= 0f && m.swipe < 1f || sneak > 0.5f ? -22f : earBack * 26f + Mathf.Sin(time * 17f) * 1.2f * groom));
        }

        // Pupils: slits in the calm, saucers when something is going on.
        float wide = Mathf.Max(0.22f + 0.10f * Mathf.Sin(time * 0.3f), Mathf.Max(m.alarm * 0.85f, Mathf.Max(sneak * 0.8f, Mathf.Max(m.startle, run * 0.6f))));
        pupil = Ease(pupil, wide, 5f, dt);
        Show("Pupil", pupil);
        nextBlink -= dt;
        if (nextBlink < 0f)
        {
            nextBlink = Random.Range(2.5f, 8f);
            blink = 1f;
            slowBlink = speed < 0.1f && m.alarm < 0.1f && Random.value < 0.4f ? 1f : 0f;   // the feline kiss
        }
        blink = Mathf.MoveTowards(blink, 0f, dt / (slowBlink > 0f ? 1.5f : 0.16f));
        float shut = Mathf.Sin(blink * Mathf.PI);
        float squint = Mathf.Max(m.hiss * 0.45f, Mathf.Max(yawn * 0.95f, groom * 0.5f));
        shut = sleeping ? Mathf.Clamp01((shape.neck - 12f) / 18f) : Mathf.Max(shut, squint);
        Show("BlinkR", shut);
        Show("BlinkL", shut);

        claws = Ease(claws, Mathf.Clamp01(m.scramble + m.skid + climb + m.hiss + (m.swipe >= 0f && m.swipe < 1f ? 1f : 0f)), 20f, dt);
        Show("Claws", claws);
        puff = Ease(puff, Mathf.Clamp01(m.startle + m.hiss), m.startle + m.hiss > puff ? 16f : 1.6f, dt);
        Show("Puff", puff);
    }

    // ---------- Tail ----------

    /// Every joint is a small spring that chases the one before it.
    void Tail(float dt, Motion m, float speed, Shape s, Vector3 push)
    {
        float time = Time.time, happy = Mathf.Clamp01(gait) * (1f - run) * (1f - sneak) * (1f - m.alarm) * move;
        float still = (1f - move) * (1f - air) * (1f - climb), angry = Mathf.Max(m.alarm * 0.6f, m.hiss);
        // Height and heading build up from the root to the tip, so a tail on the floor can curl around the paws.
        Vector3 facing = hips.turned * Vector3.forward;
        float height = Tilt(hips), heading = Mathf.Atan2(facing.x, facing.z) * Mathf.Rad2Deg;
        for (int i = 0; i < tail.Length; i++)
        {
            float up = i == 0 ? s.tail : s.curl;
            up = Mathf.Lerp(up, i == 0 ? 66f : i < 4 ? 7f : -17f, happy);                 // a question mark says hello
            up = Mathf.Lerp(up, i == 0 ? 10f : i < 4 ? 2f : -2f, Mathf.Max(run, Mathf.Max(air, climb)));
            float swish = Mathf.Sin(time * (1.3f + angry * 4f + move * 2f) - i * 0.7f) * (Mathf.Lerp(3f, 5f, still) + angry * 9f) * (Doing == Idle.Sleep ? 0.15f : 1f);
            float tip = sneak * (i > 5 ? Mathf.Sin(time * 8f) * 14f : 0f);
            Vector2 goal = new Vector2(up, s.wrap * still + swish + tip);
            // The tail is the counterweight: it swings against turns, stops and starts.
            Vector2 pull = new Vector2(push.z * 1.1f + m.vertical * -3f * air, turnRate * -0.85f) * (0.5f + 0.12f * i);
            tailSpeed[i] += ((goal - tailAngle[i]) * Mathf.Lerp(130f, 70f, i / 7f) - tailSpeed[i] * 13f + pull) * dt;
            tailAngle[i] += tailSpeed[i] * dt;
            tailAngle[i] = new Vector2(Mathf.Clamp(tailAngle[i].x, -70f, 125f), Mathf.Clamp(tailAngle[i].y, -42f, 42f));
            height += tailAngle[i].x;
            heading += tailAngle[i].y;
            if (climb < 0.3f && air < 0.5f)
            {
                // It can lie on the floor, but not in it.
                Vector3 along = (i < 7 ? tail[i + 1].restPoint : tail[7].restPoint * 2f - tail[6].restPoint) - tail[i].restPoint;
                float droop = Mathf.Atan2(along.y, -along.z) * Mathf.Rad2Deg, room = (0.012f - Joint(tail[i]).y) / along.magnitude;
                height = Mathf.Max(height, Mathf.Asin(Mathf.Clamp(room, -1f, 1f)) * Mathf.Rad2Deg - droop);
            }
            Set(tail[i], Quaternion.Euler(height, heading, 0f));
        }
    }

    // ---------- Caught ----------

    /// Dangling by the scruff: legs limp, tail tucked, dignity gone. "wriggle" runs from 0 to 1.
    public void AnimateHeld(float dt, float wriggle)
    {
        if (visual == null) return;
        awake = true;
        visual.localScale = Vector3.one;
        visual.localRotation = Quaternion.identity;
        visual.localPosition = new Vector3(0f, -0.015f, 0f);
        climb = air = run = move = 0f;
        float time = Time.time, kick = Mathf.Sin(time * 25f) * Mathf.Lerp(2f, 30f, wriggle), sulk = Mathf.Sin(time * 1.9f) * 3f;
        Turn(hips, Quaternion.Euler(-26f + kick * 0.25f, kick * 0.35f, kick * 0.3f));
        Pose(spine, 16f, kick * -0.3f);
        Pose(spine2, 12f, kick * -0.2f);
        Pose(chest, 4f);
        Pose(neck, 22f);
        Pose(neck2, 14f, kick * -0.2f);
        Pose(head, 16f + sulk, kick * -0.3f);
        Pose(jaw, wriggle * 12f);
        for (int i = 0; i < 4; i++)
        {
            Leg leg = legs[i];
            float beat = Mathf.Sin(time * 25f + (i % 2) * Mathf.PI + (leg.front ? 0f : 1.4f)) * Mathf.Lerp(1.5f, 38f, wriggle);
            if (leg.front) Turn(leg.blade, Quaternion.identity);
            // Front paws fold against the chest, back paws hang and paddle.
            Pose(leg.upper, (leg.front ? 24f : -34f) + beat, 0f, leg.side * -4f);
            Pose(leg.lower, (leg.front ? -52f : 34f) - beat * 0.5f);
            Pose(leg.paw, leg.front ? 58f : 10f + beat * 0.3f);
            Pose(leg.toes, 22f);
            leg.at = visual.TransformPoint(leg.toes.restPoint);
        }
        for (int i = 0; i < 2; i++)
        {
            float s = i == 0 ? 1f : -1f;
            Pose(ears[i], -26f, s * 48f, s * -34f);
            Pose(eyes[i], 4f, sulk);
            Pose(whiskers[i], 0f, s * 20f);
        }
        for (int i = 0; i < tail.Length; i++)
        {
            tailAngle[i] = new Vector2(i == 0 ? -46f : -13f, kick * 0.25f + sulk);
            tailSpeed[i] = Vector2.zero;
            Pose(tail[i], tailAngle[i].x, tailAngle[i].y);
        }
        pupil = Ease(pupil, 0.9f, 8f, dt);
        puff = Ease(puff, wriggle * 0.7f, 6f, dt);
        claws = Ease(claws, wriggle, 10f, dt);
        Show("Pupil", pupil);
        Show("Puff", puff);
        Show("Claws", claws);
        Show("BlinkR", 0f);
        Show("BlinkL", 0f);
        Show("Tongue", 0f);
    }
}
