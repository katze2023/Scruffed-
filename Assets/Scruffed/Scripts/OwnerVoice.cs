using UnityEngine;

/// Reads his lines out loud in a language of its own: one short sound per syllable, with matching lips.
[RequireComponent(typeof(AudioSource))]
public class OwnerVoice : MonoBehaviour
{
    public float secondsPerLetter = 0.058f;
    [Range(0f, 1f)] public float volume = 0.55f;

    const string Vowels = "aeiou";
    AudioSource source;
    readonly AudioClip[] sounds = new AudioClip[5];
    string line = "";
    float start = -100f, tone = 1f, stressed;
    int last = -1;

    public bool Talking { get { return Time.time - start < line.Length * secondsPerLetter; } }
    /// The shape of his mouth, each from 0 to 1.
    public float Open { get; private set; }
    public float Round { get; private set; }
    public float Spread { get; private set; }
    public float Closed { get; private set; }
    /// Rises for a moment on every stressed syllable.
    public float Stress { get { return Mathf.Clamp01(1f - (Time.time - stressed) / 0.28f); } }

    void Awake()
    {
        source = GetComponent<AudioSource>();
        for (int i = 0; i < 5; i++) sounds[i] = CatVoice.MakeClip("Vowel " + Vowels[i], SoundSynth.Vowel(i));
    }

    public void Say(string text)
    {
        line = text;
        start = Time.time;
        last = -1;
        // Questions go up, everything else goes down.
        tone = text.EndsWith("?") ? 1.12f : 1f;
    }

    void Update()
    {
        int at = Mathf.FloorToInt((Time.time - start) / secondsPerLetter);
        if (at < 0 || at >= line.Length) { Open = Round = Spread = Closed = 0f; return; }
        if (at == last) return;
        last = at;
        char c = char.ToLowerInvariant(line[at]);
        bool loud = char.IsUpper(line[at]) && at > 0 && char.IsUpper(line[at - 1]);
        int vowel = Vowels.IndexOf(c == 'y' ? 'i' : c);
        Closed = c == 'm' || c == 'b' || c == 'p' ? 1f : c == 'f' || c == 'v' ? 0.5f : 0f;
        Open = vowel == 0 ? 0.62f : vowel == 1 ? 0.38f : vowel == 2 ? 0.22f : vowel == 3 ? 0.42f : vowel == 4 ? 0.20f : c == ' ' || c == '.' ? 0.04f : 0.13f;
        Round = vowel == 3 ? 0.75f : vowel == 4 || c == 'w' ? 1f : 0f;
        Spread = vowel == 1 ? 0.35f : vowel == 2 ? 0.55f : c == 's' || c == 't' || c == 'z' ? 0.25f : 0f;
        if (loud) Open = Mathf.Min(1f, Open * 1.5f);
        // Two vowels in a row are one syllable.
        if (vowel < 0 || (at > 0 && Vowels.IndexOf(char.ToLowerInvariant(line[at - 1])) >= 0)) return;
        float progress = (float)at / line.Length;
        source.pitch = tone * Mathf.Lerp(1.06f, tone > 1f ? 1.16f : 0.90f, progress) * Random.Range(0.96f, 1.05f) * (loud ? 1.12f : 1f);
        source.PlayOneShot(sounds[vowel], volume * (loud ? 1f : 0.7f));
        if (loud || at == 0 || Random.value < 0.35f) stressed = Time.time;
    }
}
