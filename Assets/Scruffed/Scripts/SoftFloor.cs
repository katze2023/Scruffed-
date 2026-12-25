using System.Collections.Generic;
using UnityEngine;

/// A rug or a mat. Claws hold here, and running makes little noise. The rest of the floor is varnished oak.
public class SoftFloor : MonoBehaviour
{
    public static readonly List<SoftFloor> All = new List<SoftFloor>();
    public Vector2 size = Vector2.one;

    void OnEnable() { All.Add(this); }
    void OnDisable() { All.Remove(this); }

    /// Furniture counts as soft as well. Only the floor itself is slippery.
    public static bool At(Vector3 p)
    {
        if (p.y > 0.12f) return true;
        foreach (SoftFloor s in All)
        {
            Vector3 v = Quaternion.Inverse(s.transform.rotation) * (p - s.transform.position);
            if (Mathf.Abs(v.x) < s.size.x * 0.5f && Mathf.Abs(v.z) < s.size.y * 0.5f && Mathf.Abs(v.y) < 0.25f) return true;
        }
        return false;
    }
}
