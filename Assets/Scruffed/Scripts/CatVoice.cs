using UnityEngine;

/// The meow button. Pressing it repeatedly makes the cat insistent, and with an angry owner within reach it becomes a hiss.
[RequireComponent(typeof(AudioSource))]
public class CatVoice : MonoBehaviour
{
    static readonly string[] MeowTexts = { "meow", "meow!", "MEOW!", "MEOOOW!!", "MEOOOOOOOW!!!" };

    [Tooltip("How close an angry owner has to be, and how many seconds of drama a cat needs between hisses.")]
    public float hissRange = 2.4f, hissPause = 6f;

    AudioSource source;
    AudioClip meowClip, thudClip, hissClip, scrabbleClip, tickClip;
    float hissTime = -10f;
    GUIStyle style;
    int insistence;
    float lastMeowTime = -10f;

    void Awake()
    {
        source = GetComponent<AudioSource>();
        meowClip = MakeClip("Meow", SoundSynth.Meow());
        thudClip = MakeClip("Thud", SoundSynth.Thud());
        hissClip = MakeClip("Hiss", SoundSynth.Hiss());
        scrabbleClip = MakeClip("Scrabble", SoundSynth.Scrabble());
        tickClip = MakeClip("Tick", SoundSynth.Tick());
    }

    public static AudioClip MakeClip(string name, float[] data)
    {
        AudioClip clip = AudioClip.Create(name, data.Length, 1, SoundSynth.SampleRate, false);
        clip.SetData(data, 0);
        return clip;
    }

    void Update()
    {
        if (!GameInput.Meow() || Hiss()) return;
        insistence = Time.time - lastMeowTime < 1.2f ? Mathf.Min(insistence + 1, MeowTexts.Length - 1) : 0;
        lastMeowTime = Time.time;
        source.Stop();
        source.clip = meowClip;
        source.volume = 0.55f + insistence * 0.1f;
        source.pitch = Random.Range(0.94f, 1.08f) + insistence * 0.07f;
        source.Play();
    }

    /// Arched back, bottle brush tail. The owner knows it is an act, and still takes a step back.
    bool Hiss()
    {
        OwnerBrain owner = GameManager.Instance != null ? GameManager.Instance.owner : null;
        if (owner == null || owner.Stars == 0 || Time.time - hissTime < hissPause) return false;
        Vector3 to = owner.transform.position - transform.position;
        if (to.magnitude > hissRange || Vector3.Angle(transform.forward, to) > 100f) return false;
        hissTime = Time.time;
        source.PlayOneShot(hissClip, 0.8f);
        owner.Flinch();
        return true;
    }

    /// 0 to 1: how much of a dragon the cat is.
    public float HissAmount()
    {
        float t = Time.time - hissTime;
        return t < 0.1f ? t / 0.1f : t < 0.75f ? 1f : Mathf.Clamp01(1f - (t - 0.75f) / 0.35f);
    }

    public void PlaySwipe() { source.PlayOneShot(thudClip, 0.25f); }
    public void PlayScrabble() { source.PlayOneShot(scrabbleClip, 0.5f); }
    public void PlayLanding(float fallSpeed) { source.PlayOneShot(thudClip, Mathf.Clamp01(fallSpeed * 0.06f)); }

    /// Claws on wood. On rugs a cat makes no sound at all.
    public void PlayStep(float effort, bool soft)
    {
        if (!soft) source.PlayOneShot(tickClip, 0.03f + 0.10f * effort * effort);
    }

    /// 0 to 1: how far the head tilts back while meowing.
    public float MeowAmount()
    {
        float t = (Time.time - lastMeowTime) / 0.7f;
        return t < 1f ? Mathf.Sin(t * Mathf.PI) : 0f;
    }

    void OnGUI()
    {
        Camera cam = Camera.main;
        bool hissing = Time.time - hissTime < 0.95f;
        if (cam == null || (!hissing && Time.time - lastMeowTime > 0.9f)) return;
        Vector3 e = cam.WorldToScreenPoint(transform.position + Vector3.up * 0.62f);
        if (e.z <= 0f) return;
        if (style == null) style = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter, fontStyle = FontStyle.Bold };
        style.fontSize = Mathf.RoundToInt(Screen.height / 1080f * (hissing ? 66 : 34 + insistence * 14));
        Hud.Label(new Rect(e.x - 500f, Screen.height - e.y - 60f, 1000f, 120f), hissing ? "HSSSSSS!" : MeowTexts[insistence], style, hissing ? new Color(1f, 0.55f, 0.4f) : Color.white);
    }
}
