using UnityEngine;

/// Turns something at a steady pace, such as a ceiling fan.
public class Spin : MonoBehaviour
{
    public float degreesPerSecond = 150f;

    void Update() { transform.localRotation *= Quaternion.Euler(0f, degreesPerSecond * Time.deltaTime, 0f); }
}
