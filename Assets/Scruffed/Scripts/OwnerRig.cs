using UnityEngine;

/// Body language for the owner: shuffling, running, sitting, sleeping, reaching, holding a cat at arm's length and falling over.
public class OwnerRig : BoneRig
{
    [Tooltip("What he carries in his right hand during the medicine mission.")]
    public GameObject carried;

    static readonly string[] Fingers = { "Index", "Middle", "Ring", "Pinky" };
    readonly Vector3[] knuckles = new Vector3[2], thumbs = new Vector3[2];   // the axes his fingers and thumbs bend around
    float stride, move, run, grab, hold, busy, sit, lie, squat;

    /// How far he has settled into each pose, from 0 to 1, and the height of what he is on. Set before Animate.
    public float Sit { set { sit = value; } }
    public float Lie { set { lie = value; } }
    public float SeatHeight { get; set; }
    public bool Crouching { get; set; }

    /// True on the frame a foot lands.
    public bool Stepped { get; private set; }

    protected override void Awake()
    {
        base.Awake();
        Transform hand = Find("HandR");
        if (hand == null) return;
        for (int i = 0; i < 2; i++)
        {
            string side = i == 0 ? "R" : "L";
            Vector3 across = (RestPoint("Pinky1" + side) - RestPoint("Index1" + side)).normalized;
            knuckles[i] = across;
            Vector3 thumb = RestPoint("Thumb3" + side) - RestPoint("Thumb2" + side);
            thumbs[i] = Vector3.Cross(thumb, RestPoint("Pinky1" + side) - RestPoint("Thumb3" + side)).normalized;
        }
        if (carried == null) return;
        carried.transform.position = visual.TransformPoint(new Vector3(0.40f, 0.80f, 0.055f));
        carried.transform.SetParent(hand, true);
        carried.SetActive(false);
    }

    /// "reach" goes from 0 to 1 during a grab. "fall" goes from 0 to 1 over a whole tumble and is negative otherwise.
    public void Animate(float dt, float speed, float reach, float fall, bool holding, bool working, float lookYaw, float lookPitch)
    {
        move = Mathf.Lerp(move, Mathf.Clamp01(speed / 0.9f), 1f - Mathf.Exp(-9f * dt));
        run = Mathf.Lerp(run, Mathf.Clamp01((speed - 1.6f) / 1.6f), 1f - Mathf.Exp(-6f * dt));
        grab = Mathf.Lerp(grab, reach, 1f - Mathf.Exp(-20f * dt));
        hold = Mathf.Lerp(hold, holding ? 1f : 0f, 1f - Mathf.Exp(-12f * dt));
        squat = Mathf.Lerp(squat, Crouching ? 1f : 0f, 1f - Mathf.Exp(-6f * dt));
        busy = Mathf.Lerp(busy, working ? 1f : 0f, 1f - Mathf.Exp(-5f * dt));

        float before = stride;
        stride = Mathf.Repeat(stride + speed * Mathf.Lerp(0.72f, 0.52f, run) * dt, 1f);
        Stepped = fall < 0f && speed > 0.2f && (stride < before || (before < 0.5f && stride >= 0.5f));

        float cycle = stride * 2f * Mathf.PI;
        float swing = Mathf.Sin(cycle) * move;
        float breath = Mathf.Sin(Time.time * 1.9f) * (1f - move);

        // Tumble: down fast, a moment to think about his choices, then slowly up again.
        float down = 0f, flail = 0f;
        if (fall >= 0f)
        {
            down = Mathf.SmoothStep(0f, 1f, fall / 0.2f) * (1f - Mathf.SmoothStep(0f, 1f, (fall - 0.62f) / 0.38f));
            flail = Mathf.Clamp01(1f - fall / 0.25f);
        }
        float crouch = grab * (1f - down);
        float bend = Mathf.Max(crouch, squat);
        float seat = Mathf.SmoothStep(0f, 1f, sit), bed = Mathf.SmoothStep(0f, 1f, lie);
        if (visual != null)
        {
            float bob = Mathf.Abs(Mathf.Sin(cycle)) * Mathf.Lerp(0.012f, 0.035f, run) * move;
            // Seated, his hips rest just above the cushion. In bed he lies on his back, a chest's depth above the mattress.
            float height = bob - bend * 0.27f + down * 0.13f + seat * (SeatHeight + 0.11f - 0.94f) + bed * (SeatHeight + 0.13f);
            visual.localPosition = new Vector3(0f, height, 0f);
            visual.localRotation = Quaternion.Euler(down * 84f - bed * 88f, 0f, 0f);
        }

        Pose("Hips", run * 5f + bend * 26f - seat * 6f, swing * 5f);
        Pose("Spine", 3f * (1f - bed) + run * 5f + bend * 24f + breath * (0.6f + bed * 1.4f), swing * -4f);
        Pose("Chest", 3f * (1f - bed) + run * 3f + bend * 14f + seat * 4f - breath, swing * -5f);
        Pose("Neck", 4f - run * 5f - crouch * 14f - down * 18f + bed * 12f, lookYaw * 0.4f);
        Pose("Head", lookPitch - run * 4f - crouch * 12f - down * 22f, lookYaw * 0.6f);

        for (int i = 0; i < 2; i++)
        {
            string side = i == 0 ? "R" : "L";
            float s = i == 0 ? 1f : -1f;
            float leg = Mathf.Sin(cycle + (i == 0 ? 0f : Mathf.PI)) * move;
            float lift = Mathf.Max(0f, Mathf.Cos(cycle + (i == 0 ? 0f : Mathf.PI))) * move;

            Pose("UpperLeg" + side, -leg * Mathf.Lerp(24f, 38f, run) - lift * run * 14f - bend * 82f + down * 8f * s - seat * 82f - bed * 6f * (1f + s));
            Pose("LowerLeg" + side, lift * Mathf.Lerp(38f, 78f, run) + 3f + bend * 96f + down * 14f + seat * 84f + bed * 8f * (1f + s));
            Pose("Foot" + side, leg * 9f - lift * 8f - bend * 40f + down * 40f + bed * 28f);

            float armSwing = leg * Mathf.Lerp(20f, 36f, run);
            float upper = armSwing, lower = -10f - run * 62f - Mathf.Max(0f, -leg) * 12f, inward = -13f * s;
            float typing = Mathf.Sin(Time.time * 7f + i * 2f) * 6f;
            upper = Mathf.Lerp(upper, -34f + typing, busy);
            lower = Mathf.Lerp(lower, -52f - typing, busy);
            inward = Mathf.Lerp(inward, 4f * s, busy);
            // Hands in his lap, or by his sides in bed.
            float lap = seat * (1f - busy);
            upper = Mathf.Lerp(Mathf.Lerp(upper, -12f, lap), 3f, bed);
            lower = Mathf.Lerp(Mathf.Lerp(lower, -44f, lap), -6f, bed);
            inward = Mathf.Lerp(Mathf.Lerp(inward, -4f * s, lap), -7f * s, bed);
            upper = Mathf.Lerp(upper, -96f, crouch);
            lower = Mathf.Lerp(lower, -12f, crouch);
            inward = Mathf.Lerp(inward, -22f * s, crouch);
            upper = Mathf.Lerp(upper, -150f + Mathf.Sin(Time.time * 22f + i * 3f) * 40f, flail);
            upper = Mathf.Lerp(upper, -160f, down * (1f - flail));
            lower = Mathf.Lerp(lower, -25f, down);
            if (i == 0)
            {
                upper = Mathf.Lerp(upper, -84f, hold);
                lower = Mathf.Lerp(lower, -16f, hold);
                inward = Mathf.Lerp(inward, -16f, hold);
            }
            Pose("UpperArm" + side, upper, 0f, inward);
            Pose("LowerArm" + side, lower);
            Pose("Hand" + side, hold * (i == 0 ? 58f : 0f));
            float grip = Mathf.Max(crouch * 0.4f, i == 0 ? hold : 0f) * (1f - flail);
            Curl(i, Mathf.Lerp(8f, 62f, grip) - flail * 20f);
        }
    }

    /// Closes a hand. The angle is per joint, and negative angles stretch the fingers.
    void Curl(int hand, float degrees)
    {
        string side = hand == 0 ? "R" : "L";
        float s = hand == 0 ? 1f : -1f;
        for (int f = 0; f < Fingers.Length; f++)
            for (int joint = 1; joint <= 3; joint++)
                Turn(Fingers[f] + joint + side, Quaternion.AngleAxis(s * degrees * (joint == 1 ? 0.8f : 1f) * (1f + 0.08f * f), knuckles[hand]));
        for (int joint = 2; joint <= 3; joint++) Turn("Thumb" + joint + side, Quaternion.AngleAxis(degrees * 0.45f, thumbs[hand]));
    }

    void Pose(string bone, float pitch, float yaw = 0f, float roll = 0f) { Pose(Get(bone), pitch, yaw, roll); }
    void Turn(string bone, Quaternion turn) { Turn(Get(bone), turn); }
    Vector3 RestPoint(string bone) { return Get(bone).restPoint; }
}
