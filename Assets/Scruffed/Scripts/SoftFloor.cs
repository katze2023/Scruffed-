using System.Collections.Generic;
using UnityEngine;

/// A rug or a mat. Claws hold here, and running makes no noise. The rest of the house is varnished oak.
public class SoftFloor : MonoBehaviour
{
    public static readonly List<SoftFloor> All = new List<SoftFloor>();
    public Vector2 size = Vector2.one;

    void OnEnable() { All.Add(this); }
    void OnDisable() { All.Remove(this); }

    public static bool At(Vector3 p)
    {
        foreach (SoftFloor s in All)
        {
            Vector3 v = Quaternion.Inverse(s.transform.rotation) * (p - s.transform.position);
            if (Mathf.Abs(v.x) < s.size.x * 0.5f && Mathf.Abs(v.z) < s.size.y * 0.5f && Mathf.Abs(v.y) < 0.25f) return true;
        }
        return false;
    }
}
