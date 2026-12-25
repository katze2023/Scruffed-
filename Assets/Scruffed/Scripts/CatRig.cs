using System.Collections.Generic;
using UnityEngine;

/// Moves the cat's bones in code: walking, galloping, jumping, swiping, breathing and the tail.
/// Angles are in the cat's own space, so the rig does not depend on how the bones were exported.
public class CatRig : MonoBehaviour
{
    public Transform visual;

    [Header("Movement style")]
    public float stepsPerMetre = 2.6f;
    public float walkSwing = 24f;
    public float runSwing = 40f;
    [Tooltip("How far the body squashes when landing. 1 means not at all.")]
    public float hardestLanding = 0.62f;

    class Bone
    {
        public Transform transform;
        public Quaternion rest;       // local rotation in the resting pose
        public Quaternion toParent;   // turns a rotation in cat space into one in the parent's space
    }

    static readonly string[] Legs = { "FrontR", "FrontL", "BackR", "BackL" };
    // When each foot leaves the ground, as a fraction of the stride.
    static readonly float[] WalkTiming = { 0.75f, 0.25f, 0.5f, 0f };
    static readonly float[] RunTiming = { 0.5f, 0.6f, 0.08f, 0f };

    readonly Dictionary<string, Bone> bones = new Dictionary<string, Bone>();
    float stride, stretch = 1f, stretchVelocity, air, run, move;
    float earTimer = 2f, earTwitch;

    void Awake()
    {
        if (visual == null) return;
        Quaternion toCat = Quaternion.Inverse(visual.rotation);
        foreach (Transform t in visual.GetComponentsInChildren<Transform>())
        {
            if (t == visual || t.parent == null || bones.ContainsKey(t.name)) continue;
            Quaternion parent = toCat * t.parent.rotation;
            bones[t.name] = new Bone { transform = t, rest = t.localRotation, toParent = Quaternion.Inverse(parent) };
        }
    }

    /// Positive pitch tips the front end down, positive yaw turns right, positive roll leans left.
    void Pose(string bone, float pitch, float yaw = 0f, float roll = 0f)
    {
        Bone b;
        if (!bones.TryGetValue(bone, out b)) return;
        Quaternion turn = Quaternion.Euler(pitch, yaw, roll);
        b.transform.localRotation = b.toParent * turn * Quaternion.Inverse(b.toParent) * b.rest;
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
        }

        // Spine: folds and unfolds in a gallop, rolls gently in a walk, follows the arc of a jump.
        float gallop = Mathf.Sin(stride * 2f * Mathf.PI + 0.6f) * run * ground;
        float sway = Mathf.Sin(stride * 2f * Mathf.PI) * (1f - run) * ground;
        float arc = Mathf.Clamp(verticalVelocity * -4.5f, -26f, 24f) * air;
        Pose("Hips", gallop * 7f + arc, sway * 3f, sway * 2.5f);
        Pose("Spine", gallop * -11f + breath * 0.5f, sway * -3f);
        Pose("Chest", gallop * -8f + breath * -0.8f, sway * -3f, sway * -2.5f);

        // Head stays level while the body moves under it, and tips back to meow.
        float glance = (Mathf.PerlinNoise(time * 0.35f, 3f) - 0.5f) * 46f * (1f - move) * (1f - air);
        Pose("Neck", gallop * 6f - arc * 0.5f + run * 14f * ground - meow * 12f, glance * 0.4f + sway * 1.5f);
        Pose("Head", gallop * 6f - arc * 0.4f - run * 10f * ground - meow * 22f, glance * 0.6f + sway * 1.5f);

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
            float wave = Mathf.Sin(time * (1.7f + speed * 0.8f) - i * 0.75f) * Mathf.Lerp(9f, 5f, run);
            Pose("Tail" + (i + 1), up + gallop * -6f, wave);
        }
    }
}
