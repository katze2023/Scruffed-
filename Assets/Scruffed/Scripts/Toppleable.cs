using UnityEngine;

/// Something the cat can knock over. Can optionally shatter on impact.
[RequireComponent(typeof(Rigidbody))]
public class Toppleable : MonoBehaviour
{
    public string displayName = "Prop";
    public int points = 10;
    public bool breakable;
    public float breakSpeed = 2.8f;
    public string verb = "toppled";
    [Tooltip("Turn this off for things that roll, which only count once they are far enough away.")]
    public bool tips = true;

    Vector3 startPosition, startUp;
    float spawnTime;
    bool counted, broken;

    void Start()
    {
        startPosition = transform.position;
        startUp = transform.up;
        spawnTime = Time.time;
        if (GameManager.Instance != null) GameManager.Instance.RegisterProp();
    }

    void FixedUpdate()
    {
        if (counted || Time.time - spawnTime < 1f) return;
        bool tipped = tips && Vector3.Angle(transform.up, startUp) > 55f;
        bool fell = startPosition.y - transform.position.y > 0.25f;
        bool farAway = (transform.position - startPosition).sqrMagnitude > 1.4f;
        if (tipped || fell || farAway) MarkToppled(verb);
    }

    void OnCollisionEnter(Collision c)
    {
        if (Time.time - spawnTime < 1f) return;
        float impact = c.relativeVelocity.magnitude;
        if (breakable && !broken && impact > breakSpeed) Break();
        else if (impact > 1.2f && GameManager.Instance != null) GameManager.Instance.PlayImpact(transform.position, impact);
    }

    void MarkToppled(string how)
    {
        if (counted) return;
        counted = true;
        if (GameManager.Instance != null) GameManager.Instance.OnToppled(displayName, how, points, transform.position);
    }

    void Break()
    {
        broken = true;
        if (!counted) points *= 2;
        MarkToppled("smashed");
        if (GameManager.Instance != null) GameManager.Instance.PlayShatter(transform.position);

        Bounds b = GetComponent<Collider>().bounds;
        Material material = GetComponentInChildren<Renderer>().sharedMaterial;
        for (int i = 0; i < 9; i++)
        {
            GameObject p = GameObject.CreatePrimitive(PrimitiveType.Cube);
            p.name = "Shard";
            p.transform.position = b.center + Vector3.Scale(Random.insideUnitSphere, b.extents) + Vector3.up * 0.03f;
            p.transform.rotation = Random.rotation;
            p.transform.localScale = new Vector3(Random.Range(0.02f, 0.055f), 0.012f, Random.Range(0.02f, 0.055f));
            p.GetComponent<Renderer>().sharedMaterial = material;
            Rigidbody rb = p.AddComponent<Rigidbody>();
            rb.mass = 0.02f;
            rb.AddForce((Random.insideUnitSphere + Vector3.up) * 1.6f, ForceMode.VelocityChange);
            Destroy(p, Random.Range(6f, 9f));
        }
        Destroy(gameObject);
    }
}
