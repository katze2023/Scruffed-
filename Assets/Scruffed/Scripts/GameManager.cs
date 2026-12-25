using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

/// Keeps score, remembers what has been knocked over and passes news between the cat, the owner, the missions and the HUD.
public class GameManager : MonoBehaviour
{
    public static GameManager Instance;

    public CatController cat;
    public OwnerBrain owner;
    public MissionDirector missions;

    public int Total { get; private set; }
    public int Toppled { get; private set; }
    public int Treats { get; private set; }

    public class Toast { public string text; public float time; public Color color; }
    public readonly List<Toast> toasts = new List<Toast>();

    // The big message in the middle of the screen. Times are unscaled so that slow motion does not stretch them.
    public string BannerTitle { get; private set; }
    public string BannerText { get; private set; }
    public bool BannerIsBad { get; private set; }
    public float BannerStart { get; private set; }
    public float BannerLength { get; private set; }

    public string Subtitle { get; private set; }
    public float SubtitleUntil { get; private set; }

    static readonly Color Gold = new Color(1f, 0.8f, 0.25f), Orange = new Color(1f, 0.5f, 0.3f);

    readonly HashSet<string> toppledNames = new HashSet<string>();
    AudioClip shatterClip, thudClip;
    int combo;
    float lastToppleTime = -10f, lastThudTime = -10f, slowUntil;

    void Awake()
    {
        Instance = this;
        Time.timeScale = 1f;
        BannerStart = -100f;
        shatterClip = CatVoice.MakeClip("Shatter", SoundSynth.Shatter());
        thudClip = CatVoice.MakeClip("Thud", SoundSynth.Thud());
    }

    void OnDisable() { Time.timeScale = 1f; }

    void Update()
    {
        if (slowUntil > 0f && Time.unscaledTime > slowUntil)
        {
            slowUntil = 0f;
            Time.timeScale = 1f;
        }
        if (GameInput.Restart())
        {
            Time.timeScale = 1f;
            SceneManager.LoadScene(SceneManager.GetActiveScene().name);
        }
    }

    // ---------- News from the room ----------

    public void RegisterProp() { Total++; }

    public bool IsToppled(string prop) { return toppledNames.Contains(prop); }

    public void OnToppled(string prop, string verb, int points, Vector3 where)
    {
        combo = Time.time - lastToppleTime < 2f ? combo + 1 : 1;
        lastToppleTime = Time.time;
        Toppled++;
        toppledNames.Add(prop);
        Treats += points * combo;
        Notify(prop + " " + verb + "!  +" + points * combo, Color.white);
        if (combo == 3) Notify("CHAIN REACTION x3", Gold);
        if (combo == 6) Notify("YOUR HUMAN'S EYE IS TWITCHING x6", Orange);
        if (owner != null) owner.HearCrash(where, points);
        if (cat != null) cat.Notice(where);
    }

    public void OnShredded(Vector3 where)
    {
        AddTreats(40);
        Notify("Curtain shredded!  +40", Gold);
        if (owner != null) owner.HearCrash(where, 15);
    }

    public void OnGotAway() { Notify("You got away with it", Gold); }

    public void OnOwnerFell(Vector3 where)
    {
        AddTreats(50);
        Notify("OWNER DOWN  +50", Gold);
        AudioSource.PlayClipAtPoint(thudClip, where, 1f);
        if (cat != null) cat.Startle(0.9f);
        SlowMotion(0.45f, 0.6f);
    }

    public void OnPickedUp() { SlowMotion(0.35f, 0.5f); }

    public void OnWriggledFree()
    {
        AddTreats(75);
        Notify("SLIPPERY  +75", Gold);
    }

    public void OnScruffed()
    {
        int lost = Treats / 4;
        Treats -= lost;
        if (cat != null) cat.Respawn();
        SlowMotion(0.3f, 0.8f);
        if (missions == null || !missions.OnScruffed()) Banner("SCRUFFED", lost > 0 ? "The owner confiscated " + lost + " treats." : "Dignity lost. Nothing else to take.", true, 4f);
        else BannerTitle = "SCRUFFED";
    }

    // ---------- Messages ----------

    public void AddTreats(int amount) { Treats += amount; }

    public void Notify(string text, Color color)
    {
        toasts.Add(new Toast { text = text, time = Time.time, color = color });
        if (toasts.Count > 6) toasts.RemoveAt(0);
    }

    public void Banner(string title, string text, bool bad, float seconds)
    {
        BannerTitle = title;
        BannerText = text;
        BannerIsBad = bad;
        BannerStart = Time.unscaledTime;
        BannerLength = seconds;
    }

    public void Say(string line)
    {
        Subtitle = line;
        SubtitleUntil = Time.time + 1.4f + line.Length * 0.055f;
        if (owner != null) owner.Speak(line);
    }

    void SlowMotion(float scale, float seconds)
    {
        Time.timeScale = scale;
        slowUntil = Time.unscaledTime + seconds;
    }

    // ---------- Shared sounds ----------

    public void PlayShatter(Vector3 position)
    {
        AudioSource.PlayClipAtPoint(shatterClip, position, 0.7f);
        CatCamera.Shake(0.12f);
    }

    public void PlayImpact(Vector3 position, float impact)
    {
        if (Time.time - lastThudTime < 0.05f) return;
        lastThudTime = Time.time;
        AudioSource.PlayClipAtPoint(thudClip, position, Mathf.Clamp01(impact / 6f));
    }
}
