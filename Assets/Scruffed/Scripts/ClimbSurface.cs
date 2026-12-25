using System.Collections.Generic;
using UnityEngine;

/// Something claws can hold on to. The surface faces the object's -z direction and its origin is at the bottom middle.
public class ClimbSurface : MonoBehaviour
{
    public static readonly List<ClimbSurface> All = new List<ClimbSurface>();

    public float width = 0.6f;
    public float height = 2f;
    [Tooltip("Curtains give way: the cat slides down after a while and leaves its mark.")]
    public bool curtain;

    public bool Shredded { get; private set; }
    public Vector3 Out { get { return transform.rotation * Vector3.back; } }

    void OnEnable() { All.Add(this); }
    void OnDisable() { All.Remove(this); }

    /// Position on the surface: x sideways, y up, z distance in front of it.
    public Vector3 Local(Vector3 p)
    {
        Vector3 v = Quaternion.Inverse(transform.rotation) * (p - transform.position);
        return new Vector3(v.x, v.y, -v.z);
    }

    public Vector3 World(Vector3 local)
    {
        return transform.position + transform.rotation * new Vector3(local.x, local.y, -local.z);
    }

    /// Returns true the first time only.
    public bool Shred()
    {
        if (!curtain || Shredded) return false;
        Shredded = true;
        return true;
    }

    /// The surface a cat at this point would hit when moving this way, or null.
    public static ClimbSurface InReach(Vector3 p, Vector3 direction)
    {
        foreach (ClimbSurface s in All)
        {
            Vector3 at = s.Local(p);
            if (Mathf.Abs(at.x) < s.width * 0.5f + 0.08f && at.y > -0.1f && at.y < s.height - 0.25f && at.z > -0.15f && at.z < 0.42f
                && Vector3.Angle(direction, s.Out * -1f) < 60f) return s;
        }
        return null;
    }
}
