using System.Collections.Generic;
using UnityEngine;

/// Finds the bones of an imported character and turns them in code.
/// Angles are in the character's own space, so nothing depends on how the bones were exported.
public abstract class BoneRig : MonoBehaviour
{
    public Transform visual;

    class Bone
    {
        public Transform transform;
        public Quaternion rest;       // local rotation in the resting pose
        public Quaternion toParent;   // turns a rotation in character space into one in the parent's space
    }

    readonly Dictionary<string, Bone> bones = new Dictionary<string, Bone>();

    protected virtual void Awake()
    {
        if (visual == null) return;
        Quaternion toCharacter = Quaternion.Inverse(visual.rotation);
        foreach (Transform t in visual.GetComponentsInChildren<Transform>())
        {
            if (t == visual || t.parent == null || bones.ContainsKey(t.name)) continue;
            Quaternion parent = toCharacter * t.parent.rotation;
            bones[t.name] = new Bone { transform = t, rest = t.localRotation, toParent = Quaternion.Inverse(parent) };
        }
    }

    public Transform Find(string bone)
    {
        Bone b;
        return bones.TryGetValue(bone, out b) ? b.transform : null;
    }

    /// Positive pitch tips the front end down, positive yaw turns right, positive roll leans left.
    protected void Pose(string bone, float pitch, float yaw = 0f, float roll = 0f)
    {
        Bone b;
        if (!bones.TryGetValue(bone, out b)) return;
        Quaternion turn = Quaternion.Euler(pitch, yaw, roll);
        b.transform.localRotation = b.toParent * turn * Quaternion.Inverse(b.toParent) * b.rest;
    }
}
