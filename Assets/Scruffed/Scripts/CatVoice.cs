using UnityEngine;

/// The meow button. It does nothing useful, but pressing it repeatedly makes the cat insistent.
[RequireComponent(typeof(AudioSource))]
public class CatVoice : MonoBehaviour
{
    static readonly string[] MeowTexts = { "meow", "meow!", "MEOW!", "MEOOOW!!", "MEOOOOOOOW!!!" };

    AudioSource source;
    AudioClip meowClip, thudClip;
    GUIStyle style;
    int insistence;
    float lastMeowTime = -10f;

    void Awake()
    {
        source = GetComponent<AudioSource>();
        meowClip = MakeClip("Meow", SoundSynth.Meow());
        thudClip = MakeClip("Thud", SoundSynth.Thud());
    }

    public static AudioClip MakeClip(string name, float[] data)
    {
        AudioClip clip = AudioClip.Create(name, data.Length, 1, SoundSynth.SampleRate, false);
        clip.SetData(data, 0);
        return clip;
    }

    void Update()
    {
        if (!GameInput.Meow()) return;
        insistence = Time.time - lastMeowTime < 1.2f ? Mathf.Min(insistence + 1, MeowTexts.Length - 1) : 0;
        lastMeowTime = Time.time;
        source.Stop();
        source.clip = meowClip;
        source.volume = 0.55f + insistence * 0.1f;
        source.pitch = Random.Range(0.94f, 1.08f) + insistence * 0.07f;
        source.Play();
    }

    public void PlaySwipe() { source.PlayOneShot(thudClip, 0.25f); }

    /// 0 to 1: how far the head tilts back while meowing.
    public float MeowAmount()
    {
        float t = (Time.time - lastMeowTime) / 0.7f;
        return t < 1f ? Mathf.Sin(t * Mathf.PI) : 0f;
    }

    void OnGUI()
    {
        Camera cam = Camera.main;
        if (cam == null || Time.time - lastMeowTime > 0.9f) return;
        Vector3 e = cam.WorldToScreenPoint(transform.position + Vector3.up * 0.62f);
        if (e.z <= 0f) return;
        if (style == null) style = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter, fontStyle = FontStyle.Bold };
        style.fontSize = Mathf.RoundToInt(Screen.height / 1080f * (34 + insistence * 14));
        GameManager.ShadowLabel(new Rect(e.x - 500f, Screen.height - e.y - 60f, 1000f, 120f), MeowTexts[insistence], style, Color.white);
    }
}
