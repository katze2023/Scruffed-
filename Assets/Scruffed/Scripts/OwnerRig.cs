using UnityEngine;

/// The owner's body language. His feet are planted on the floor and his hands reach for real places, whether that is a keyboard,
/// a toothbrush or a cat. On top of that he looks at things eyes first, pulls faces, talks, runs out of breath and falls over.
public class OwnerRig : BoneRig
{
    /// What his hands are busy with.
    public enum Act { None, Type, Stir, Chop, Open, Browse, Brush, Shelf, Press, Warm, Gaze, Scrub, Lounge }
    public enum Mood { Calm, Curious, Angry, Sweet, Shocked, Hurt, Asleep }

    /// What the brain knows. Filled in before every call to Animate.
    public struct Motion
    {
        public Vector3 velocity;          // along the floor, in world space
        public float slide;               // 0 to 1: socks on varnished oak
        public float sit, lie, seatHeight;
        public bool holding, crouching, peeking, winded;
        public float grab;                // 0 to 1: lunging for the cat
        public float fall;                // 0 to 1 over a whole tumble, negative otherwise
        public bool backwards;            // the feet went first
        public float recoil;              // 0 to 1: the cat hissed at him
        public Vector3 cat;
        public Vector3? look;             // in world space
        public Act act;
        public Mood mood;
        public float temper;              // 0 to 1
    }

    [Tooltip("What he carries in his right hand during the medicine mission.")]
    public GameObject carried;
    public OwnerVoice voice;

    /// True on the frame a foot lands.
    public bool Stepped { get; private set; }

    // Measured from people walking and running: metres per stride and the share of it that a foot is on the ground.
    static readonly float[] Speeds = { 0.5f, 1f, 1.32f, 1.87f, 2.5f, 3.5f, 4.4f };
    static readonly float[] StrideLength = { 0.80f, 1.19f, 1.34f, 1.59f, 1.95f, 2.45f, 2.90f };
    static readonly float[] OnGround = { 0.66f, 0.62f, 0.607f, 0.57f, 0.43f, 0.36f, 0.33f };
    const float Heel = -0.055f, Ball = 0.150f;     // in front of the ankle
    const float Sole = 0.0165f;                    // his controller floats this far above the floor

    static readonly string[] Fingers = { "Index", "Middle", "Ring", "Pinky" };

    class Foot
    {
        public bool air;
        public float side, start, progress, angle, fromAngle;
        public Vector3 at, from;                   // on the floor below the ankle, in world space
        public float yaw, fromYaw;
        public Bone upper, lower, foot, toes;
    }

    class Hand
    {
        public float side, grip = 12f, point;
        public Bone shoulder, upper, lower, hand;
        public Bone[,] fingers = new Bone[4, 3];
        public Bone[] thumb = new Bone[2];
        public Vector3 knuckles, thumbAxis;        // what the fingers bend around
        public Quaternion unrest;                  // undoes the resting direction of the hand
        public Vector3 goal;                       // where the wrist is going, in character space
        public Vector3 along, palm;                // directions of the fingers and the palm
        public float busy;                         // 0 swinging freely, 1 at the goal
        public Vector3 smooth, smoothAlong, smoothPalm;
    }

    readonly Foot[] feet = new Foot[2];
    readonly Hand[] hands = new Hand[2];
    readonly Bone[] eyes = new Bone[2];
    Bone hips, spine, chest, neck, head;

    float stride, move, run, sit, lie, squat, peek, spent, grab, hold, recoil, slide, turnRate, lean, bank, effort, breath, busy;
    float blink, nextBlink = 2f, fidget, nextFidget = 6f;
    int fidgetKind;
    Vector2 gaze, gazeSpeed, eyeAim;
    Vector3 lastVelocity, slip;
    Quaternion lastRotation;
    bool awake;
    readonly float[] mimic = new float[14], wish = new float[12];
    static readonly string[] Mimics = { "BrowsDown", "BrowsUp", "BrowsSad", "Wide", "Squint", "Open", "Pucker", "Smile", "Frown", "Snarl", "Press", "Stretch", "BlinkR", "BlinkL" };
    const int BrowsDown = 0, BrowsUp = 1, BrowsSad = 2, Wide = 3, Squint = 4, Open = 5, Pucker = 6, Smile = 7, Frown = 8, Snarl = 9, Press = 10, Stretch = 11;

    protected override void Awake()
    {
        base.Awake();
        hips = Get("Hips"); spine = Get("Spine"); chest = Get("Chest"); neck = Get("Neck"); head = Get("Head");
        for (int i = 0; i < 2; i++)
        {
            string tag = i == 0 ? "R" : "L";
            float side = i == 0 ? 1f : -1f;
            feet[i] = new Foot { side = side, upper = Get("UpperLeg" + tag), lower = Get("LowerLeg" + tag), foot = Get("Foot" + tag), toes = Get("Toes" + tag) };
            Hand h = new Hand { side = side, shoulder = Get("Shoulder" + tag), upper = Get("UpperArm" + tag), lower = Get("LowerArm" + tag), hand = Get("Hand" + tag) };
            for (int f = 0; f < 4; f++)
                for (int j = 0; j < 3; j++) h.fingers[f, j] = Get(Fingers[f] + (j + 1) + tag);
            h.thumb[0] = Get("Thumb2" + tag);
            h.thumb[1] = Get("Thumb3" + tag);
            Vector3 index = h.fingers[0, 0].restPoint, pinky = h.fingers[3, 0].restPoint;
            h.knuckles = (pinky - index).normalized;
            h.along = (h.fingers[1, 0].restPoint - h.hand.restPoint).normalized;
            h.palm = Vector3.Cross(h.along, h.knuckles).normalized * -side;
            h.thumbAxis = Vector3.Cross(h.thumb[1].restPoint - h.thumb[0].restPoint, pinky - h.thumb[1].restPoint).normalized;
            h.unrest = Quaternion.Inverse(Quaternion.LookRotation(h.along, h.palm));
            h.goal = h.smooth = h.hand.restPoint;
            h.smoothAlong = h.along;
            h.smoothPalm = h.palm;
            hands[i] = h;
            eyes[i] = Get("Eye" + tag);
        }
        lastRotation = transform.rotation;
        if (carried == null || hands[0].hand.transform == null) return;
        Hand right = hands[0];
        carried.transform.position = visual.TransformPoint(Vector3.Lerp(right.hand.restPoint, right.fingers[1, 0].restPoint, 0.8f) + right.palm * 0.034f);
        carried.transform.rotation = visual.rotation * Quaternion.LookRotation(right.palm, right.knuckles * -1f);
        carried.transform.SetParent(right.hand.transform, true);
        carried.SetActive(false);
    }

    /// Where the cat hangs when he holds it, in world space.
    public Vector3 Grip { get { return hands[0].fingers[0, 1].transform != null ? hands[0].fingers[0, 1].transform.position : transform.position + transform.forward * 0.5f + Vector3.up * 1.35f; } }

    // ---------- Main ----------

    public void Animate(float dt, Motion m)
    {
        if (visual == null || dt <= 0f) return;
        float speed = m.velocity.magnitude;
        if (!awake)
        {
            awake = true;
            foreach (Foot f in feet) Plant(f, Home(f, Vector3.zero, 0f));
        }
        float yawStep = Mathf.DeltaAngle(lastRotation.eulerAngles.y, transform.rotation.eulerAngles.y);
        turnRate = Ease(turnRate, Mathf.Clamp(yawStep / dt, -400f, 400f), 9f, dt);
        lastRotation = transform.rotation;
        Vector3 push = Quaternion.Inverse(transform.rotation) * (m.velocity - lastVelocity) / dt;
        lastVelocity = m.velocity;

        move = Ease(move, Mathf.Clamp01(speed / 0.7f), 9f, dt);
        run = Ease(run, Mathf.Clamp01((speed - 1.95f) / 0.6f), 6f, dt);
        sit = m.sit;
        lie = m.lie;
        squat = Ease(squat, m.crouching ? 1f : 0f, 5f, dt);
        peek = Ease(peek, m.peeking ? 1f : 0f, 6f, dt);
        spent = Ease(spent, m.winded ? 1f : 0f, 5f, dt);
        grab = Ease(grab, m.grab, 18f, dt);
        hold = Ease(hold, m.holding ? 1f : 0f, 11f, dt);
        recoil = Ease(recoil, m.recoil, 15f, dt);
        slide = Ease(slide, m.slide, 10f, dt);
        effort = Mathf.MoveTowards(effort, speed > 2.2f || m.winded ? 1f : 0f, dt * (speed > 2.2f ? 0.2f : 0.09f));
        breath += dt * Mathf.Lerp(1.7f, 9f, effort);
        // He leans into a start, against a stop and into a turn.
        lean = Ease(lean, Mathf.Clamp(push.z * 2.4f, -12f, 12f), 6f, dt);
        bank = Ease(bank, Mathf.Clamp(turnRate * speed * -0.022f, -13f, 13f), 6f, dt);

        Tumble tumble = Fall(m);
        PlaceVisual(m, tumble);
        Walk(dt, m, speed, tumble);
        Body(dt, m, tumble);
        for (int i = 0; i < 2; i++) MoveLeg(feet[i], tumble);
        Look(dt, m, tumble);
        for (int i = 0; i < 2; i++) MoveHand(i, dt, m, tumble);
        Mime(dt, m, tumble);
    }

    // ---------- Falling over ----------

    /// A fall as a handful of weights. Forwards he lands on his hands and his pride, backwards on what he usually sits on.
    struct Tumble
    {
        public float tip, fours, seat, flail, feetUp;    // face down, on all fours, sitting on the floor, arms everywhere, legs in the air
        public float Any { get { return Mathf.Max(tip, Mathf.Max(fours, seat)); } }
    }

    static float Smooth(float a, float b, float t) { return Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((t - a) / (b - a))); }

    static Tumble Fall(Motion m)
    {
        Tumble f = new Tumble();
        if (m.fall < 0f) return f;
        float t = m.fall, drop = Mathf.Clamp01(t / 0.17f);
        drop *= drop;                                                             // gravity takes its time, then it does not
        f.flail = Mathf.Clamp01(1f - t / 0.22f) * Mathf.Clamp01(t / 0.03f);
        if (m.backwards)
        {
            f.seat = drop * (1f - Smooth(0.66f, 1f, t));
            f.feetUp = Mathf.Sin(Mathf.Clamp01(t / 0.34f) * Mathf.PI);
            return f;
        }
        float up = Smooth(0.55f, 0.74f, t);
        f.tip = drop * (1f - up);
        f.fours = up * (1f - Smooth(0.76f, 1f, t));
        return f;
    }

    void PlaceVisual(Motion m, Tumble f)
    {
        float bounce = m.fall >= 0f && !m.backwards ? Mathf.Sin(Mathf.Clamp01((m.fall - 0.17f) / 0.09f) * Mathf.PI) * 0.04f : 0f;
        float bed = Mathf.SmoothStep(0f, 1f, lie);
        // In bed he lies on his back, a chest's depth above the mattress. On the floor he lies on his front.
        visual.localPosition = new Vector3(0f, bed * (m.seatHeight + 0.115f) + f.tip * 0.165f + bounce - Sole, 0f);
        visual.localRotation = Quaternion.Euler(f.tip * 85f - bed * 89f, 0f, 0f);
    }

    // ---------- Feet ----------

    static float Curve(float[] x, float[] y, float at)
    {
        for (int i = 1; i < x.Length; i++)
            if (at < x[i]) return Mathf.Lerp(y[i - 1], y[i], Mathf.Clamp01((at - x[i - 1]) / (x[i] - x[i - 1])));
        return y[y.Length - 1];
    }

    Vector3 Home(Foot f, Vector3 ahead, float turn)
    {
        Vector3 rest = f.foot.restPoint;
        float width = Mathf.Lerp(1f, Mathf.Lerp(0.50f, 0.34f, run), move) + squat * 0.35f + spent * 0.45f + slide * 0.6f + grab * 0.35f;
        float forward = rest.z + sit * 0.43f + (f.side > 0f ? 1f : -1f) * (squat * 0.13f + grab * 0.12f);
        Quaternion q = Quaternion.Euler(0f, transform.rotation.eulerAngles.y + turn, 0f);
        Vector3 p = transform.position + ahead + q * new Vector3(rest.x * width, 0f, forward);
        p.y = transform.position.y - Sole;
        return p;
    }

    float Facing(Foot f) { return transform.rotation.eulerAngles.y + f.side * Mathf.Lerp(8f, 4f, run); }

    void Plant(Foot f, Vector3 at)
    {
        f.air = false;
        f.at = at;
        f.yaw = Facing(f);
    }

    void Walk(float dt, Motion m, float speed, Tumble tumble)
    {
        Stepped = false;
        slip = m.velocity * m.slide;
        bool loose = lie > 0.05f || (sit > 0.02f && sit < 0.98f);
        if (tumble.Any > 0.02f)
        {
            // Lying around, the feet stay where they were when things went wrong, or go where the floor sends them.
            foreach (Foot f in feet)
            {
                f.air = false;
                Vector3 to = Home(f, transform.forward * (tumble.seat * 0.42f), 0f) + Vector3.up * (tumble.feetUp * tumble.seat * (0.42f + f.side * 0.10f) + tumble.tip * 0.035f);
                f.at = Vector3.Lerp(f.at, to, 1f - Mathf.Exp(-14f * dt));
                f.angle = Ease(f.angle, tumble.tip * 74f + tumble.fours * 66f - tumble.seat * 24f - tumble.feetUp * tumble.seat * 20f, 16f, dt);
            }
            return;
        }

        float length = Curve(Speeds, StrideLength, speed), duty = Curve(Speeds, OnGround, speed), rate = speed / length;
        bool walking = speed > 0.18f && !loose && sit < 0.5f;
        if (walking) stride = Mathf.Repeat(stride + rate * dt, 1f);
        for (int i = 0; i < 2; i++)
        {
            Foot f = feet[i];
            if ((f.at - transform.position).sqrMagnitude > 1.7f) Plant(f, Home(f, Vector3.zero, 0f));
            if (walking)
            {
                float phase = Mathf.Repeat(stride + i * 0.5f, 1f);
                if (phase < duty)
                {
                    if (f.air) { Plant(f, f.at); Stepped = true; }
                    f.at += slip * dt;
                    // Heel first, then flat, then off over the ball of the foot.
                    float s = phase / duty, strike = Mathf.Lerp(-20f, -5f, run), leave = Mathf.Lerp(46f, 56f, run);
                    f.angle = s < 0.16f ? strike * (1f - s / 0.16f) : s < 0.58f ? 0f : leave * Mathf.Pow((s - 0.58f) / 0.42f, 1.5f);
                    f.at.y = transform.position.y - Sole;
                    continue;
                }
                if (!f.air) { f.air = true; f.from = f.at; f.fromYaw = f.yaw; f.fromAngle = f.angle; f.start = phase; }
                f.progress = Mathf.InverseLerp(f.start, 1f, phase);
                float wait = (1f - phase) / rate, ahead = duty / rate * Mathf.Lerp(0.42f, 0.38f, run);
                Swing(f, Home(f, m.velocity * (wait + ahead), Mathf.Clamp(turnRate * (wait + ahead) * 0.5f, -50f, 50f)), Mathf.Lerp(0.045f, 0.15f, run), Mathf.Lerp(52f, 84f, run), Mathf.Lerp(-20f, -5f, run));
            }
            else
            {
                Vector3 home = Home(f, Vector3.zero, 0f);
                if (loose) { f.at = Vector3.Lerp(f.at, home, 1f - Mathf.Exp(-10f * dt)); f.angle = Ease(f.angle, 0f, 10f, dt); f.air = false; f.yaw = Facing(f); continue; }
                if (!f.air)
                {
                    f.angle = Ease(f.angle, squat * 34f, 9f, dt);
                    Vector3 off = f.at - home;
                    off.y = 0f;
                    // He turns on the spot in small steps, one foot at a time.
                    if ((off.magnitude < 0.055f && Mathf.Abs(Mathf.DeltaAngle(f.yaw, Facing(f))) < 22f) || feet[1 - i].air) continue;
                    f.air = true;
                    f.from = f.at;
                    f.fromYaw = f.yaw;
                    f.fromAngle = f.angle;
                    f.progress = 0f;
                }
                f.progress += dt / 0.30f;
                Swing(f, home, 0.035f, 20f, 0f);
                if (f.progress >= 1f) { Plant(f, home); Stepped = true; }
            }
        }
    }

    void Swing(Foot f, Vector3 to, float height, float toeOff, float strike)
    {
        float t = Mathf.Clamp01(f.progress), across = t * t * (3f - 2f * t);
        f.at = Vector3.Lerp(f.from, to, Mathf.Lerp(t, across, 0.7f)) + Vector3.up * (Mathf.Sin(Mathf.Pow(t, 0.7f) * Mathf.PI) * height);
        f.yaw = Mathf.LerpAngle(f.fromYaw, Facing(f), across);
        // The heel swings up behind him, then the toes come up for the landing.
        f.angle = t < 0.25f ? Mathf.Lerp(f.fromAngle, toeOff, Mathf.SmoothStep(0f, 1f, t / 0.25f)) : t < 0.65f ? Mathf.Lerp(toeOff, 6f, Mathf.SmoothStep(0f, 1f, (t - 0.25f) / 0.40f)) : Mathf.Lerp(6f, strike, (t - 0.65f) / 0.35f);
    }

    void MoveLeg(Foot f, Tumble tumble)
    {
        Quaternion level = Quaternion.Inverse(visual.rotation);
        Quaternion flat = level * Quaternion.Euler(0f, f.yaw, 0f), turned = flat * Quaternion.Euler(f.angle, 0f, 0f);
        // A tilted foot rolls over its heel or over the ball.
        Vector3 pivot = new Vector3(0f, 0f, f.angle > 0f ? Ball : Heel), ankle = new Vector3(0f, f.foot.restPoint.y, 0f);
        Vector3 target = visual.InverseTransformPoint(f.at) + flat * pivot + turned * (ankle - pivot);
        float bed = Mathf.Max(lie, 0f);
        if (bed > 0f)
        {
            // One leg straight, the other one pulled up a little, toes falling outwards
            target = Vector3.Lerp(target, f.foot.restPoint + (f.side > 0f ? new Vector3(0.03f, 0.02f, 0.01f) : new Vector3(-0.07f, 0.13f, 0f)), bed);
            turned = Quaternion.Slerp(turned, Quaternion.Euler(28f, f.side * (f.side > 0f ? 22f : 48f), 0f), bed);
            flat = turned;
        }
        // Knees point where the feet point, and further out in a crouch.
        Vector3 bend = flat * new Vector3(f.side * (0.10f + squat * 0.35f + tumble.seat * 0.2f), tumble.seat * 0.8f, 1f);
        if (tumble.fours > 0f) bend = Vector3.Lerp(bend, new Vector3(f.side * 0.1f, -0.6f, 1f), tumble.fours);
        Reach(f.upper, f.lower, f.foot, target, bend, Quaternion.Slerp(hips.turned, Quaternion.Euler(0f, hips.turned.eulerAngles.y, 0f), 0.35f));
        Set(f.foot, turned);
        Set(f.toes, f.angle > 0f ? Quaternion.Slerp(turned, flat, Mathf.Clamp01(52f / Mathf.Max(f.angle, 1f))) : turned);
    }

    // ---------- Body ----------

    void Body(float dt, Motion m, Tumble f)
    {
        float cycle = stride * 2f * Mathf.PI, seat = Mathf.SmoothStep(0f, 1f, sit), bed = Mathf.SmoothStep(0f, 1f, lie), walk = move * (1f - run), up = 1f - Mathf.Max(seat, bed);
        float stomp = 1f + 0.5f * m.temper;
        // Lowest with both feet on the ground when walking, lowest over the foot when running.
        float bob = walk * (-0.022f - 0.019f * Mathf.Cos((stride - 0.05f) * 4f * Mathf.PI)) + run * move * (-0.050f - 0.036f * Mathf.Cos((stride - 0.17f) * 4f * Mathf.PI));
        float sway = Mathf.Cos((stride - 0.30f) * 2f * Mathf.PI) * walk * 0.024f + Mathf.Sin(Time.time * 0.45f) * 0.012f * (1f - move) * up * (1f - squat);
        float air = Mathf.Sin(breath) * Mathf.Lerp(0.8f, 3f, effort);
        // The lower the cat, the deeper the bow.
        float depth = grab * Mathf.Clamp01((1.35f - visual.InverseTransformPoint(m.cat).y) / 1.15f);
        float standing = 1f - f.Any;

        Vector3 shift = new Vector3(sway, bob * up - squat * 0.47f - peek * 0.13f - depth * 0.30f - spent * 0.05f - slide * 0.07f - recoil * 0.03f, -depth * 0.10f - recoil * 0.07f - spent * 0.07f - peek * 0.09f - squat * 0.05f) * standing;
        shift.y += seat * (m.seatHeight + 0.105f + Sole - hips.restPoint.y) - f.fours * 0.445f - f.seat * 0.825f;
        shift.z += f.fours * 0.47f - f.seat * 0.36f;
        bool desk = m.act == Act.Type;
        float hipsPitch = (run * 5f + lean * 0.4f + depth * 34f + squat * 16f + peek * 42f + spent * 40f - recoil * 4f - slide * 9f) * standing + seat * (desk ? 2f : -13f) + f.fours * 80f - f.seat * 26f;
        Turn(hips, Quaternion.Euler(hipsPitch, walk * Mathf.Cos(cycle) * -5f * stomp + run * Mathf.Cos(cycle) * -7f, (walk * Mathf.Cos((stride - 0.12f) * 2f * Mathf.PI) * -3.5f + bank * 0.5f) * up), shift);

        float round = (2f + run * 1.5f + lean * 0.25f + depth * 24f + squat * 16f + peek * 16f + spent * 16f - recoil * 7f - slide * 6f + hold * -4f) * standing * up;
        Pose(spine, round + seat * (desk ? 6f : 5f) + air * 0.35f + bed * 5f - f.fours * 6f + f.seat * 14f, Mathf.Cos(cycle) * (walk * 4.5f * stomp + run * 7f), bank * 0.3f);
        Pose(chest, round * 0.7f + seat * (desk ? 6f : 8f) - air * 0.55f + bed * 9f - f.fours * 8f + f.seat * 8f, Mathf.Cos(cycle) * (walk * 6f * stomp + run * 10f) + gaze.x * 0.14f * standing, bank * 0.2f);
    }

    // ---------- Head ----------

    void Look(float dt, Motion m, Tumble f)
    {
        float time = Time.time;
        Vector2 wanted = new Vector2(Mathf.Sin(time * 0.23f) * 14f + Mathf.Sin(time * 0.71f) * 6f, 5f);
        if (m.act == Act.Type || m.act == Act.Chop || m.act == Act.Stir || m.act == Act.Scrub) wanted = new Vector2(Mathf.Sin(time * 0.6f) * 6f, m.act == Act.Type ? 10f : 24f);
        if (m.look.HasValue)
        {
            Vector3 to = visual.InverseTransformPoint(m.look.Value) - On(chest, new Vector3(0f, 1.66f, 0.08f));
            wanted = new Vector2(Mathf.Clamp(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, -85f, 85f), Mathf.Clamp(Mathf.Atan2(-to.y, new Vector2(to.x, to.z).magnitude) * Mathf.Rad2Deg, -40f, 55f));
        }
        if (m.mood == Mood.Asleep || lie > 0.5f) wanted = Vector2.zero;
        wanted *= 1f - f.Any;
        // Eyes jump, the head follows, the shoulders come last.
        eyeAim += (wanted - eyeAim) * (1f - Mathf.Exp(-26f * dt));
        gazeSpeed += ((wanted * 0.88f - gaze) * 62f - gazeSpeed * 14.5f) * dt;
        gaze += gazeSpeed * dt;

        // The head stays level while the body bends below it.
        Vector3 ahead = chest.turned * Vector3.forward;
        float tilt = Mathf.Atan2(-ahead.y, new Vector2(ahead.x, ahead.z).magnitude) * Mathf.Rad2Deg, level = Mathf.Clamp(-tilt * 0.75f, -52f, 30f) * (1f - lie) * (1f - f.tip);
        float nod = voice != null ? voice.Stress * 5f : 0f, pant = Mathf.Sin(breath + 0.6f) * effort * 2.5f;
        float curious = (m.mood == Mood.Curious ? 7f : 0f) + peek * 16f;
        Pose(neck, level * 0.45f + gaze.y * 0.35f + 3f + lie * 13f - f.tip * 22f + recoil * -5f, gaze.x * 0.36f, curious * 0.3f);
        Pose(head, level * 0.55f + gaze.y * 0.62f + nod + pant + lie * 6f - f.tip * 20f + recoil * -7f, gaze.x * 0.50f, curious * 0.7f);
        Vector2 rest = eyeAim - gaze * 0.98f;
        for (int i = 0; i < 2; i++) Pose(eyes[i], Mathf.Clamp(rest.y, -22f, 26f) + Mathf.PerlinNoise(time * 1.3f, 2f) * 1.5f, Mathf.Clamp(rest.x, -30f, 30f) + (Mathf.PerlinNoise(time * 1.1f, 5f) - 0.5f) * 2.5f);
    }

    // ---------- Hands ----------

    /// Sends a hand somewhere: the wrist to a point, the fingers and the palm in a direction, all in character space.
    static void Send(Hand h, Vector3 wrist, Vector3 along, Vector3 palm, float grip, float point = 0f)
    {
        h.goal = wrist;
        h.along = along;
        h.palm = palm;
        h.grip = grip;
        h.point = point;
        h.busy = 1f;
    }

    /// The same place on either side of the body.
    static Vector3 V(Hand h, float x, float y, float z) { return new Vector3(x * h.side, y, z); }

    void MoveHand(int i, float dt, Motion m, Tumble f)
    {
        Hand h = hands[i];
        float time = Time.time, s = h.side;
        h.busy = 0f;
        h.point = 0f;
        // Fists for the furious, a loose hand for everyone else.
        h.grip = Mathf.Lerp(14f, 52f, m.temper * move) + run * 18f + (i == 0 && carried != null && carried.activeSelf ? 30f : 0f);
        float rate = 9f;
        if (lie < 0.5f) Occupy(h, i, m, time);
        else if (i == 0) { Send(h, new Vector3(0.50f, 1.34f, -0.03f), new Vector3(1f, 0.25f, 0.05f), new Vector3(0f, 0.1f, 1f), 24f); rate = 4f; }   // flung across the bed
        else { Send(h, new Vector3(-0.05f, 1.10f, 0.175f + Mathf.Sin(breath) * 0.005f), new Vector3(1f, 0.1f, 0.05f), new Vector3(0f, 0.05f, -1f), 12f); rate = 4f; }   // and one on his stomach
        if (hold > 0.3f || m.holding)
        {
            // The right hand has the cat. The left one has an opinion.
            float shake = Mathf.Sin(time * 23f) * 0.012f;
            if (i == 0) Send(h, new Vector3(0.10f + shake, 1.36f, 0.44f + shake), new Vector3(-0.25f, 0.55f, 0.80f), new Vector3(-0.35f, -0.75f, 0.55f), 50f);
            else Send(h, new Vector3(-0.23f, 1.27f, 0.30f), new Vector3(0.12f + Mathf.Sin(time * 9f) * 0.30f, 1f, 0.25f), new Vector3(0.9f, 0f, 0.4f), 78f, 1f);
        }
        if (m.grab > 0.02f || grab > 0.25f)
        {
            Vector3 cat = visual.InverseTransformPoint(m.cat);
            Vector3 at = cat + new Vector3(s * 0.12f, 0.05f, -0.10f), from = On(chest, h.upper.restPoint);
            at = from + Vector3.ClampMagnitude(at - from, 0.50f);
            Send(h, at, (cat - at) + new Vector3(0f, -0.05f, 0.05f), new Vector3(-s, -0.25f, 0f), 6f);
            rate = 20f;
        }
        if (recoil > 0.2f) { Send(h, V(h, 0.24f, 1.36f, 0.30f), V(h, 0.15f, 1f, 0.25f), new Vector3(0f, -0.15f, 1f), 4f); rate = 18f; }
        if (slide > 0.25f) { Send(h, V(h, 0.62f, 1.38f + Mathf.Sin(time * 17f + i * 2f) * 0.13f, 0.12f), V(h, 1f, 0.1f, 0.3f), new Vector3(0f, -1f, 0.2f), 2f); rate = 14f; }
        if (spent > 0.4f) Send(h, On(feet[i].lower, feet[i].lower.restPoint) + V(h, 0.035f, 0.075f, 0.055f), V(h, -0.35f, -0.75f, 0.5f), new Vector3(0f, -0.5f, -1f), 20f);
        else if (peek > 0.4f && h.busy == 0f) Send(h, On(feet[i].lower, feet[i].lower.restPoint) + V(h, 0.02f, 0.11f, 0.03f), V(h, -0.3f, -0.8f, 0.5f), new Vector3(0f, -0.5f, -1f), 16f);
        if (f.flail > 0.1f) { Send(h, V(h, 0.42f, 1.62f + Mathf.Sin(time * 26f + i * 3f) * 0.22f, 0.30f + Mathf.Cos(time * 21f + i) * 0.2f), V(h, 0.4f, 1f, 0.4f), new Vector3(0f, -0.3f, 1f), 0f); rate = 22f; }
        else if (f.Any > 0.2f)
        {
            // Hands flat on the floor: next to his face, below his shoulders, or behind him.
            Quaternion level = Quaternion.Inverse(visual.localRotation);
            Vector3 spot = f.seat > 0.2f ? V(h, 0.33f, 0.075f, -0.52f) : V(h, Mathf.Lerp(0.23f, 0.32f, f.tip), 0.075f, Mathf.Lerp(0.96f, 1.40f, f.tip));
            Send(h, visual.InverseTransformPoint(transform.TransformPoint(spot + Vector3.down * Sole)), level * (f.seat > 0.2f ? V(h, 0.5f, -0.1f, -0.9f) : V(h, 0.1f, -0.1f, 1f)), level * Vector3.down, 3f);
            rate = 18f;
        }

        // Free arms swing against the legs, bend at a run and hang otherwise.
        float cycle = (stride + (i == 0 ? 0f : 0.5f)) * 2f * Mathf.PI, swing = Mathf.Cos(cycle) * move, stomp = 1f + 0.45f * m.temper;
        float upper = swing * Mathf.Lerp(17f * stomp, 36f, run) + 3f - run * 2f + sit * -16f + lie * 2f, elbow = 7f - run * 78f - Mathf.Max(0f, -swing) * Mathf.Lerp(15f, 20f, run) - sit * 50f;
        float inward = (-13f - sit * 1f + lie * 4f + run * -1f) * s;
        Quaternion a = chest.turned * Quaternion.Euler(upper, run * s * -8f, inward), b = a * Quaternion.Euler(elbow, run * s * -22f - sit * s * 20f, 0f);
        Pose(h.shoulder, 0f, 0f, Mathf.Sin(breath) * effort * s * -1.6f);
        Vector3 joint = Joint(h.upper), first = h.lower.restPoint - h.upper.restPoint, second = h.hand.restPoint - h.lower.restPoint;
        Vector3 hang = joint + a * first + b * second;
        Vector3 hangAlong = b * Quaternion.Inverse(h.unrest) * Vector3.forward, hangPalm = b * Quaternion.Inverse(h.unrest) * Vector3.up;

        busyWeight[i] = Ease(busyWeight[i], h.busy, rate * 0.8f, dt);
        float w = busyWeight[i];
        if (h.busy > 0f)
        {
            h.smooth += (h.goal - h.smooth) * (1f - Mathf.Exp(-rate * dt));
            h.smoothAlong += (h.along.normalized - h.smoothAlong) * (1f - Mathf.Exp(-rate * dt));
            h.smoothPalm += (h.palm.normalized - h.smoothPalm) * (1f - Mathf.Exp(-rate * dt));
        }
        if (w < 0.01f)
        {
            Set(h.upper, a);
            Set(h.lower, b);
            Set(h.hand, b);
            h.smooth = hang;
            h.smoothAlong = hangAlong;
            h.smoothPalm = hangPalm;
        }
        else
        {
            Vector3 elbowOut = chest.turned * new Vector3(s * (0.55f + slide * 0.4f), -0.75f - 0.2f * Mathf.Clamp01(1.3f - h.smooth.y), -0.45f);
            Reach(h.upper, h.lower, h.hand, Vector3.Lerp(hang, h.smooth, w), Vector3.Lerp(joint + a * first - Vector3.Lerp(joint, hang, 0.5f), elbowOut, w), chest.turned);
            Quaternion aimed = Quaternion.LookRotation(Vector3.Lerp(hangAlong, h.smoothAlong, w), Vector3.Lerp(hangPalm, h.smoothPalm, w)) * h.unrest;
            Set(h.hand, aimed);
        }
        Curl(h, dt);
    }

    readonly float[] busyWeight = new float[2], curl = { 12f, 12f }, pointing = new float[2];

    void Curl(Hand h, float dt)
    {
        int i = h.side > 0f ? 0 : 1;
        curl[i] = Ease(curl[i], h.grip, 14f, dt);
        pointing[i] = Ease(pointing[i], h.point, 12f, dt);
        for (int f = 0; f < 4; f++)
        {
            float degrees = Mathf.Lerp(curl[i] * (1f + 0.08f * f), 2f, f == 0 ? pointing[i] : 0f);
            for (int j = 0; j < 3; j++) Turn(h.fingers[f, j], Quaternion.AngleAxis(h.side * degrees * (j == 0 ? 0.8f : 1f), h.knuckles));
        }
        for (int j = 0; j < 2; j++) Turn(h.thumb[j], Quaternion.AngleAxis(curl[i] * 0.45f, h.thumbAxis));
    }

    /// Everyday business. The object he is busy with is right in front of him.
    void Occupy(Hand h, int i, Motion m, float time)
    {
        float s = h.side, tap = Mathf.Max(0f, Mathf.Sin(time * 13f + i * 1.9f)) * 0.012f;
        Vector3 down = Vector3.down, ahead = Vector3.forward;
        switch (m.act)
        {
            case Act.Type:
                Send(h, V(h, 0.13f + Mathf.Sin(time * 0.9f + i) * 0.03f, m.seatHeight + 0.285f + tap, 0.30f), V(h, -0.18f, -0.05f, 1f), down, 26f);
                break;
            case Act.Stir:
                if (i == 0) Send(h, new Vector3(0.17f + Mathf.Sin(time * 5f) * 0.045f, 1.13f, 0.34f + Mathf.Cos(time * 5f) * 0.045f), new Vector3(-0.3f, -0.35f, 0.9f), new Vector3(-0.9f, -0.4f, 0f), 62f);
                else Send(h, new Vector3(-0.21f, 1.04f, 0.33f), new Vector3(0.25f, -0.1f, 1f), new Vector3(0.9f, -0.4f, 0f), 58f);
                break;
            case Act.Chop:
                Send(h, i == 0 ? new Vector3(0.12f, 1.05f + Mathf.Abs(Mathf.Sin(time * 7f)) * 0.04f, 0.32f) : new Vector3(-0.12f, 1.03f, 0.34f), V(h, -0.35f, -0.2f, 1f), i == 0 ? new Vector3(-0.8f, -0.5f, 0f) : down, i == 0 ? 60f : 34f);
                break;
            case Act.Open:
                if (i == 0) Send(h, new Vector3(0.36f, 1.22f, 0.36f), new Vector3(-0.1f, 0.1f, 1f), new Vector3(-1f, 0f, 0f), 56f);
                else Scratch(h, time, 1.12f);
                break;
            case Act.Browse:
                Send(h, V(h, 0.16f, 1.52f, 0.34f) + new Vector3(Mathf.Sin(time * 1.1f + i * 0.4f) * 0.14f, 0f, 0f), V(h, 0f, 0.35f, 1f), new Vector3(-s, 0f, 0f), 34f);
                break;
            case Act.Brush:
                if (i == 0) Send(h, new Vector3(0.145f + Mathf.Sin(time * 24f) * 0.014f, 1.575f, 0.265f), new Vector3(-0.85f, 0.35f, 0.1f), new Vector3(0.1f, -0.2f, -1f), 60f);
                else Send(h, new Vector3(-0.23f, 0.99f, 0.27f), new Vector3(0.1f, -0.5f, 1f), down, 10f);
                break;
            case Act.Shelf:
                if (i == 0) Send(h, new Vector3(0.10f + Mathf.Sin(time * 0.8f) * 0.17f, 1.50f, 0.34f), new Vector3(0f, 0.15f, 1f), down, 62f, 1f);
                else HandOnHip(h);
                break;
            case Act.Press:
                if (i == 0) Send(h, new Vector3(0.05f, 1.43f, 0.27f + Mathf.Max(0f, Mathf.Sin(time * 2.4f)) * 0.035f), new Vector3(0f, 0.15f, 1f), down, 66f, 1f);
                else HandOnHip(h);
                break;
            case Act.Warm:
                float rub = Mathf.Sin(time * 0.35f) > 0.55f ? 1f : 0f;
                Send(h, V(h, Mathf.Lerp(0.15f, 0.035f, rub), 1.08f, 0.33f + rub * Mathf.Sin(time * 15f + i * Mathf.PI) * 0.03f), V(h, 0.1f, 0.75f - rub * 0.5f, 0.75f), Vector3.Lerp(new Vector3(0f, -0.3f, 1f), new Vector3(-s, 0f, 0.1f), rub), 5f);
                break;
            case Act.Gaze:
                HandOnHip(h);
                break;
            case Act.Scrub:
                Send(h, V(h, 0.13f, 0.50f + Mathf.Sin(time * 5f + i * 1.3f) * 0.05f, 0.40f + Mathf.Cos(time * 5f + i) * 0.06f), V(h, -0.1f, -0.7f, 0.8f), new Vector3(-s * 0.5f, -0.8f, 0f), 30f);
                break;
            case Act.Lounge:
                if (i == 1) Send(h, new Vector3(-0.185f, m.seatHeight + 0.215f, 0.26f), new Vector3(0.15f, -0.15f, 1f), down, 16f);
                else Scratch(h, time, m.seatHeight + 0.36f);
                break;
            default:
                Fidget(h, i, m, time);
                break;
        }
    }

    static void HandOnHip(Hand h) { Send(h, V(h, 0.265f, 1.045f, -0.02f), V(h, -0.55f, -0.45f, 0.75f), V(h, -0.9f, -0.1f, -0.5f), 24f); }

    static void Scratch(Hand h, float time, float height)
    {
        Send(h, V(h, 0.10f, height, 0.215f + Mathf.Sin(time * 9f) * 0.006f) + Vector3.up * (Mathf.Sin(time * 9f) * 0.02f), V(h, -1f, -0.15f, 0.1f), new Vector3(0f, 0f, -1f), 34f);
    }

    /// Nobody stands perfectly still. Not this man, anyway.
    void Fidget(Hand h, int i, Motion m, float time)
    {
        if (i == 0)
        {
            nextFidget -= Time.deltaTime;
            if (nextFidget < 0f)
            {
                nextFidget = Random.Range(6f, 13f);
                fidget = 2.6f;
                fidgetKind = Random.Range(0, 3);
            }
            fidget -= Time.deltaTime;
        }
        if (fidget <= 0f || move > 0.15f || sit > 0.1f || squat > 0.1f || m.temper > 0.2f) return;
        if (fidgetKind == 0 && i == 0) Send(h, new Vector3(0.115f, 1.755f, 0.075f) + new Vector3(0f, Mathf.Sin(time * 11f) * 0.012f, 0f), new Vector3(-0.75f, 0.55f, -0.2f), new Vector3(-0.3f, -0.9f, 0f), 30f);   // head
        else if (fidgetKind == 1 && i == 1) Scratch(h, time, 1.12f);
        else if (fidgetKind == 2) HandOnHip(h);
    }

    // ---------- Face ----------

    void Mime(float dt, Motion m, Tumble f)
    {
        float[] w = wish;
        System.Array.Clear(w, 0, w.Length);
        float t = m.temper;
        switch (m.mood)
        {
            case Mood.Curious: w[BrowsUp] = 0.45f; w[Squint] = 0.25f; w[Press] = 0.25f; break;
            case Mood.Angry: w[BrowsDown] = 0.55f + 0.45f * t; w[Squint] = 0.20f + 0.30f * t; w[Frown] = 0.5f; w[Snarl] = 0.75f * t; w[Stretch] = 0.25f * t; break;
            case Mood.Sweet: w[Smile] = 0.95f; w[Wide] = 0.55f; w[BrowsUp] = 0.75f; break;         // nothing to see here, sweetie
            case Mood.Shocked: w[Wide] = 1f; w[BrowsUp] = 1f; w[Open] = 0.65f; break;
            case Mood.Hurt: w[Squint] = 0.8f; w[BrowsSad] = 0.9f; w[Stretch] = 0.7f; w[Open] = 0.2f; break;
            case Mood.Asleep: w[Open] = 0.16f + 0.10f * Mathf.Max(0f, Mathf.Sin(breath)); break;
            default: w[BrowsSad] = 0.22f; w[Frown] = 0.12f; break;                                     // resting owner face
        }
        w[Open] = Mathf.Max(w[Open], Mathf.Clamp01(effort - 0.35f) * (0.35f + 0.2f * Mathf.Sin(breath)));
        w[BrowsSad] = Mathf.Max(w[BrowsSad], spent * 0.8f);
        if (m.grab > 0.1f) { w[Stretch] = 0.6f; w[Open] = Mathf.Max(w[Open], 0.25f); w[BrowsDown] = 0.7f; }
        if (m.act == Act.Brush && m.mood == Mood.Calm) { w[Open] = 0.22f; w[Stretch] = 0.55f; }
        if (f.flail > 0.05f) { w[Wide] = 1f; w[BrowsUp] = 1f; w[Open] = 0.9f; w[Squint] = 0f; }
        if (voice != null && voice.Talking)
        {
            w[Open] = voice.Open;
            w[Pucker] = voice.Round;
            w[Stretch] = Mathf.Max(w[Stretch] * 0.4f, voice.Spread);
            w[Press] = voice.Closed;
            w[Smile] *= 0.6f;
            w[BrowsUp] = Mathf.Max(w[BrowsUp], voice.Stress * 0.6f);
        }
        for (int i = 0; i < 12; i++)
        {
            bool mouth = i == Open || i == Pucker || i == Press || i == Stretch;
            mimic[i] = Ease(mimic[i], w[i], mouth && voice != null && voice.Talking ? 30f : 10f, dt);
            Show(Mimics[i], mimic[i]);
        }
        nextBlink -= dt;
        if (nextBlink < 0f)
        {
            nextBlink = Random.Range(1.6f, 5.5f);
            blink = 1f;
        }
        blink = Mathf.MoveTowards(blink, 0f, dt / 0.17f);
        float shut = m.mood == Mood.Asleep ? 1f : m.mood == Mood.Shocked ? 0f : Mathf.Max(Mathf.Sin(blink * Mathf.PI), m.mood == Mood.Hurt ? 0.55f : 0.10f);
        mimic[12] = mimic[13] = Ease(mimic[12], shut, 34f, dt);
        Show("BlinkR", mimic[12]);
        Show("BlinkL", mimic[13]);
    }
}
