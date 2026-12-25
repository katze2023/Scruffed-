using UnityEngine;

/// Moves the cat's bones in code: walking, galloping, jumping, swiping, breathing and the tail.
public class CatRig : BoneRig
{
    [Header("Movement style")]
    public float stepsPerMetre = 2.6f;
    public float walkSwing = 24f;
    public float runSwing = 40f;
    [Tooltip("How far the body squashes when landing. 1 means not at all.")]
    public float hardestLanding = 0.62f;

    static readonly string[] Legs = { "FrontR", "FrontL", "BackR", "BackL" };
    // When each foot leaves the ground, as a fraction of the stride.
    static readonly float[] WalkTiming = { 0.75f, 0.25f, 0.5f, 0f };
    static readonly float[] RunTiming = { 0.5f, 0.6f, 0.08f, 0f };

    float stride, stretch = 1f, stretchVelocity, air, run, move;
    float earTimer = 2f, earTwitch, climb, climbStride, rest;

    /// Sit down after standing around for a while.
    public bool Rest { get; set; }

    /// Call before Animate. "speed" is how fast the cat moves up or down the wall.
    public void Climb(bool climbing, float speed, float dt)
    {
        climb = Mathf.MoveTowards(climb, climbing ? 1f : 0f, dt * 7f);
        if (climbing) climbStride = Mathf.Repeat(climbStride + speed * 1.9f * dt, 1f);
    }

    public void Land(float fallSpeed)
    {
        stretch = Mathf.Lerp(0.88f, hardestLanding, fallSpeed / 9f);   // splat
        stretchVelocity = 0f;
    }

    /// "swipe" runs from 0 to 1 while the paw is out. "meow" is 0 when quiet and 1 at the loudest point.
    public void Animate(float dt, float speed, float topSpeed, bool grounded, float verticalVelocity, float swipe, float meow)
    {
        move = Mathf.Lerp(move, Mathf.Clamp01(speed / 1.2f), 1f - Mathf.Exp(-12f * dt));
        run = Mathf.Lerp(run, Mathf.Clamp01((speed - 2.6f) / Mathf.Max(topSpeed - 2.8f, 0.1f)), 1f - Mathf.Exp(-8f * dt));
        air = Mathf.Lerp(air, grounded ? 0f : 1f, 1f - Mathf.Exp(-(grounded ? 22f : 14f) * dt));
        stride = Mathf.Repeat(stride + speed * Mathf.Lerp(stepsPerMetre, stepsPerMetre * 0.52f, run) * dt, 1f);
        float ground = move * (1f - air);
        float time = Time.time;
        float breath = Mathf.Sin(time * 2.4f) * (1f - move);

        // Cats are liquid: stretch in the air, squash on landing.
        float target = grounded ? 1f : Mathf.Clamp(1f + Mathf.Abs(verticalVelocity) * 0.022f, 1f, 1.16f);
        stretchVelocity += ((target - stretch) * 190f - stretchVelocity * 15f) * dt;
        stretch = Mathf.Clamp(stretch + stretchVelocity * dt, 0.5f, 1.3f);
        if (visual != null)
        {
            float widthScale = 1f / Mathf.Sqrt(stretch);
            visual.localScale = new Vector3(widthScale, stretch, widthScale);
            // On a wall the whole cat tips up until its paws point at the wall.
            visual.localRotation = Quaternion.Euler(climb * -84f, 0f, 0f);
            visual.localPosition = new Vector3(0f, -0.015f + climb * 0.2f - rest * 0.018f, 0.02f + climb * 0.13f);
        }
        rest = Mathf.Lerp(rest, Rest && move < 0.05f && grounded ? 1f : 0f, 1f - Mathf.Exp(-5f * dt));

        // Spine: folds and unfolds in a gallop, rolls gently in a walk, follows the arc of a jump.
        float gallop = Mathf.Sin(stride * 2f * Mathf.PI + 0.6f) * run * ground;
        float sway = Mathf.Sin(stride * 2f * Mathf.PI) * (1f - run) * ground;
        float arc = Mathf.Clamp(verticalVelocity * -4.5f, -26f, 24f) * air;
        Pose("Hips", gallop * 7f + arc - rest * 38f, sway * 3f, sway * 2.5f);
        Pose("Spine", gallop * -11f + breath * 0.5f - rest * 6f, sway * -3f);
        Pose("Chest", gallop * -8f + breath * -0.8f + rest * 8f, sway * -3f, sway * -2.5f);

        // Head stays level while the body moves under it, and tips back to meow.
        float glance = (Mathf.PerlinNoise(time * 0.35f, 3f) - 0.5f) * 46f * (1f - move) * (1f - air);
        Pose("Neck", gallop * 6f - arc * 0.5f + run * 14f * ground - meow * 12f + rest * 16f + climb * 30f, glance * 0.4f + sway * 1.5f);
        Pose("Head", gallop * 6f - arc * 0.4f - run * 10f * ground - meow * 22f + rest * 18f + climb * 26f, glance * 0.6f + sway * 1.5f);

        earTimer -= dt;
        if (earTimer < 0f)
        {
            earTimer = Random.Range(1.2f, 5f);
            earTwitch = 1f;
        }
        earTwitch = Mathf.MoveTowards(earTwitch, 0f, dt * 5f);
        float flick = Mathf.Sin(earTwitch * Mathf.PI) * 24f;
        float pinned = 30f * run + 18f * air;   // ears go back at speed
        Pose("EarR", -pinned * 0.6f, pinned + flick);
        Pose("EarL", -pinned * 0.6f, -pinned);

        for (int i = 0; i < 4; i++)
        {
            bool front = i < 2;
            float phase = (stride + Mathf.Lerp(WalkTiming[i], RunTiming[i], run)) * 2f * Mathf.PI;
            float reach = Mathf.Sin(phase) * Mathf.Lerp(walkSwing, runSwing, run) * ground;
            float lift = Mathf.Max(0f, Mathf.Cos(phase)) * Mathf.Lerp(34f, 62f, run) * ground;
            string side = Legs[i].Substring(Legs[i].Length - 1);
            string part = front ? "Front" : "Back";

            // In the air the front legs reach forward and the back legs trail behind.
            float upper = -reach + air * (front ? -48f : 42f);
            float lower = front ? lift + air * 16f : lift * 0.85f - air * 22f;
            float paw = front ? lift * 0.7f + reach * 0.35f + air * 20f : -lift * 0.75f + reach * 0.45f + air * 16f;

            // Seated: rump on the floor, back legs folded, front legs straight.
            upper += rest * (front ? 36f : -28f);
            lower += rest * (front ? 0f : 52f);
            paw += rest * (front ? 0f : 14f);

            // Climbing: opposite paws reach in turn.
            float clawing = Mathf.Sin((climbStride + (i == 0 || i == 3 ? 0f : 0.5f)) * 2f * Mathf.PI);
            upper = Mathf.Lerp(upper, (front ? -62f : 6f) + clawing * 26f, climb);
            lower = Mathf.Lerp(lower, front ? 28f - clawing * 14f : -8f - clawing * 12f, climb);
            paw = Mathf.Lerp(paw, front ? 18f : 10f, climb);

            if (i == 0 && swipe >= 0f && swipe < 1f)
            {
                float hit = Mathf.Sin(swipe * Mathf.PI);
                upper = Mathf.Lerp(upper, -98f, hit);
                lower = Mathf.Lerp(lower, 30f * (1f - swipe), hit);
                paw = Mathf.Lerp(paw, 35f * (swipe - 0.3f), hit);
            }
            Pose(part + "Upper" + side, upper);
            Pose(part + "Lower" + side, lower);
            Pose(part + "Paw" + side, paw);
        }

        // Tail: up and curious on foot, straight out behind when running or jumping.
        for (int i = 0; i < 6; i++)
        {
            float up = Mathf.Lerp(i == 0 ? 48f : (i < 4 ? 9f : -16f), i == 0 ? 8f : 2f, Mathf.Max(run, air));
            up = Mathf.Lerp(up, i == 0 ? 30f : -4f, rest);
            float wave = Mathf.Sin(time * (1.7f + speed * 0.8f) - i * 0.75f) * Mathf.Lerp(9f, 5f, run);
            Pose("Tail" + (i + 1), up + gallop * -6f, wave + rest * 24f);
        }
    }

    /// Dangling by the scruff: legs limp, tail tucked, dignity gone. "wriggle" runs from 0 to 1.
    public void AnimateHeld(float dt, float wriggle)
    {
        stretch = Mathf.MoveTowards(stretch, 1.14f, dt);
        climb = 0f;
        if (visual != null)
        {
            visual.localScale = new Vector3(0.94f, stretch, 0.94f);
            visual.localRotation = Quaternion.identity;
        }
        float kick = Mathf.Sin(Time.time * 26f) * Mathf.Lerp(2f, 34f, wriggle);
        Pose("Hips", 34f + kick * 0.2f, 0f, kick * 0.4f);
        Pose("Spine", 10f, kick * 0.3f);
        Pose("Chest", 0f);
        Pose("Neck", 24f);
        Pose("Head", 20f, kick * -0.4f);
        for (int i = 0; i < 4; i++)
        {
            bool front = i < 2;
            string side = i % 2 == 0 ? "R" : "L", part = front ? "Front" : "Back";
            float swing = kick * (i % 2 == 0 ? 1f : -1f);
            Pose(part + "Upper" + side, (front ? 38f : -4f) + swing);
            Pose(part + "Lower" + side, (front ? 26f : 20f) - swing * 0.5f);
            Pose(part + "Paw" + side, front ? 40f : 24f);
        }
        for (int i = 0; i < 6; i++) Pose("Tail" + (i + 1), -26f, kick * 0.3f);
    }
}
