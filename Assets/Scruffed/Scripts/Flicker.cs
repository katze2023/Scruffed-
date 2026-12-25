using UnityEngine;

/// Makes a light dance the way a fire does.
[RequireComponent(typeof(Light))]
public class Flicker : MonoBehaviour
{
    [Range(0f, 1f)] public float amount = 0.4f;
    public float speed = 5f;

    Light source;
    float full;

    void Awake()
    {
        source = GetComponent<Light>();
        full = source.intensity;
    }

    void Update()
    {
        source.intensity = full * (1f - amount * Mathf.PerlinNoise(Time.time * speed, 0.37f));
    }
}
