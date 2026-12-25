using System.Collections.Generic;
using UnityEngine;

/// A place where a cat that sits still cannot be seen.
public class HidingSpot : MonoBehaviour
{
    public static readonly List<HidingSpot> All = new List<HidingSpot>();
    public float radius = 0.4f;

    void OnEnable() { All.Add(this); }
    void OnDisable() { All.Remove(this); }

    public static HidingSpot At(Vector3 p)
    {
        foreach (HidingSpot s in All)
        {
            Vector3 d = p - s.transform.position;
            if (d.x * d.x + d.z * d.z < s.radius * s.radius && Mathf.Abs(d.y) < 0.3f) return s;
        }
        return null;
    }
}
