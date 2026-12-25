using System.Collections.Generic;
using UnityEngine;

/// Finds the bones of an imported character and moves them in code: by angle, or by reaching for a point.
/// Angles and points are in character space, the space of "visual", so nothing depends on how the bones were exported.
/// Bones have to be moved from the root outwards, because each one builds on its parent.
public abstract class BoneRig : MonoBehaviour
{
    public Transform visual;

    protected class Bone
    {
        public Transform transform;
        public Bone parent;
        public Quaternion rest;        // local rotation in the resting pose
        public Quaternion toParent;    // turns a rotation in character space into one in the parent's space
        public Vector3 restLocal;      // local position in the resting pose
        public Vector3 restPoint;      // the same place in character space
        public float scale;            // from metres to the parent's units
        public Quaternion turned = Quaternion.identity;   // how far it is turned away from rest right now
        public Vector3 point;          // where it starts right now
    }

    class Shape { public SkinnedMeshRenderer mesh; public int index; }

    readonly Dictionary<string, Bone> bones = new Dictionary<string, Bone>();
    readonly Dictionary<string, List<Shape>> shapes = new Dictionary<string, List<Shape>>();
    readonly Dictionary<string, float> shown = new Dictionary<string, float>();

    protected virtual void Awake()
    {
        if (visual == null) return;
        Quaternion toCharacter = Quaternion.Inverse(visual.rotation);
        Dictionary<Transform, Bone> known = new Dictionary<Transform, Bone>();
        foreach (Transform t in visual.GetComponentsInChildren<Transform>())
        {
            if (t == visual || t.parent == null || bones.ContainsKey(t.name)) continue;
            Bone b = new Bone { transform = t, rest = t.localRotation, restLocal = t.localPosition };
            known.TryGetValue(t.parent, out b.parent);
            b.toParent = Quaternion.Inverse(toCharacter * t.parent.rotation);
            b.restPoint = b.point = visual.InverseTransformPoint(t.position);
            b.scale = (t.parent.InverseTransformPoint(visual.TransformPoint(Vector3.up)) - t.parent.InverseTransformPoint(visual.TransformPoint(Vector3.zero))).magnitude;
            bones[t.name] = b;
            known[t] = b;
        }
        foreach (SkinnedMeshRenderer mesh in visual.GetComponentsInChildren<SkinnedMeshRenderer>())
        {
            if (mesh.sharedMesh == null) continue;
            for (int i = 0; i < mesh.sharedMesh.blendShapeCount; i++)
            {
                string name = mesh.sharedMesh.GetBlendShapeName(i);
                name = name.Substring(name.LastIndexOf('.') + 1);   // some importers put the mesh name in front
                if (!shapes.ContainsKey(name)) shapes[name] = new List<Shape>();
                shapes[name].Add(new Shape { mesh = mesh, index = i });
            }
        }
    }

    public Transform Find(string bone)
    {
        Bone b;
        return bones.TryGetValue(bone, out b) ? b.transform : null;
    }

    /// A bone that is missing from the model still takes orders, it just does nothing.
    protected Bone Get(string bone)
    {
        Bone b;
        return bones.TryGetValue(bone, out b) ? b : new Bone();
    }

    /// Positive pitch tips the front end down, positive yaw turns right, positive roll leans left.
    protected void Pose(Bone b, float pitch, float yaw = 0f, float roll = 0f) { Turn(b, Quaternion.Euler(pitch, yaw, roll)); }

    /// Turns a bone away from its resting pose, on top of whatever its parents do. "shift" moves it out of its joint.
    protected void Turn(Bone b, Quaternion turn, Vector3 shift = default(Vector3))
    {
        Quaternion before = b.parent != null ? b.parent.turned : Quaternion.identity;
        b.turned = before * turn;
        b.point = Joint(b) + shift;
        if (b.transform == null) return;
        b.transform.localRotation = b.toParent * turn * Quaternion.Inverse(b.toParent) * b.rest;
        b.transform.localPosition = b.restLocal + b.toParent * (Quaternion.Inverse(before) * shift) * b.scale;
    }

    /// Turns a bone to an orientation of its own, whatever its parents do.
    protected void Set(Bone b, Quaternion turned)
    {
        Turn(b, (b.parent != null ? Quaternion.Inverse(b.parent.turned) : Quaternion.identity) * turned);
    }

    /// Where a bone starts, now that its parents have moved.
    protected static Vector3 Joint(Bone b)
    {
        return b.parent != null ? b.parent.point + b.parent.turned * (b.restPoint - b.parent.restPoint) : b.restPoint;
    }

    /// Where a point that belongs to the resting pose has gone.
    protected static Vector3 On(Bone b, Vector3 rest) { return b.point + b.turned * (rest - b.restPoint); }

    /// Bends a limb of two bones so that "end" arrives at the target. The joint in the middle points to "bend".
    /// "frame" is the turn of the part the limb hangs on, which decides how it twists.
    protected void Reach(Bone upper, Bone lower, Bone end, Vector3 target, Vector3 bend, Quaternion frame)
    {
        Vector3 first = lower.restPoint - upper.restPoint, second = end.restPoint - lower.restPoint;
        float a = first.magnitude, b = second.magnitude;
        if (a < 1e-5f || b < 1e-5f) return;
        Vector3 to = target - Joint(upper);
        float far = Mathf.Clamp(to.magnitude, Mathf.Abs(a - b) + 0.02f * a, (a + b) * 0.998f);
        Vector3 way = to.normalized, side = Vector3.ProjectOnPlane(bend, way).normalized;
        float cos = Mathf.Clamp((a * a + far * far - b * b) / (2f * a * far), -1f, 1f);
        Vector3 joint = way * (cos * a) + side * (Mathf.Sqrt(1f - cos * cos) * a);
        Set(upper, Quaternion.FromToRotation(frame * first, joint) * frame);
        Set(lower, Quaternion.FromToRotation(frame * second, way * far - joint) * frame);
    }

    /// Sets a blend shape on every mesh that has it, from 0 to 1.
    protected void Show(string shape, float amount)
    {
        float before;
        List<Shape> list;
        if ((shown.TryGetValue(shape, out before) && Mathf.Abs(before - amount) < 0.003f) || !shapes.TryGetValue(shape, out list)) return;
        shown[shape] = amount;
        foreach (Shape s in list) s.mesh.SetBlendShapeWeight(s.index, amount * 100f);
    }

    /// Moves towards a value quickly at first and then ever more slowly. A higher rate gets there sooner.
    protected static float Ease(float from, float to, float rate, float dt) { return from + (to - from) * (1f - Mathf.Exp(-rate * dt)); }
}
