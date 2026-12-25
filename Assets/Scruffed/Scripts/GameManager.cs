using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

/// Score, combos, on-screen text and shared sounds.
public class GameManager : MonoBehaviour
{
    public static GameManager Instance;

    class Toast { public string text; public float time; public Color color; }

    readonly List<Toast> toasts = new List<Toast>();
    AudioClip shatterClip, thudClip;
    GUIStyle leftStyle, centerStyle;
    int total, toppled, points, combo;
    float lastToppleTime = -10f, lastThudTime = -10f;

    void Awake()
    {
        Instance = this;
        shatterClip = CatVoice.MakeClip("Shatter", SoundSynth.Shatter());
        thudClip = CatVoice.MakeClip("Thud", SoundSynth.Thud());
    }

    void Update()
    {
        if (GameInput.Restart()) SceneManager.LoadScene(SceneManager.GetActiveScene().name);
    }

    public void RegisterProp() { total++; }

    public void OnToppled(string text, int earned)
    {
        combo = Time.time - lastToppleTime < 2f ? combo + 1 : 1;
        lastToppleTime = Time.time;
        toppled++;
        points += earned * combo;
        Notify(text + "  +" + earned * combo, Color.white);
        if (combo == 3) Notify("CHAIN REACTION x3", new Color(1f, 0.8f, 0.2f));
        if (combo == 6) Notify("YOUR HUMAN'S EYE IS TWITCHING x6", new Color(1f, 0.45f, 0.3f));
    }

    void Notify(string text, Color color)
    {
        toasts.Add(new Toast { text = text, time = Time.time, color = color });
        if (toasts.Count > 6) toasts.RemoveAt(0);
    }

    public void PlayShatter(Vector3 position) { AudioSource.PlayClipAtPoint(shatterClip, position, 0.7f); }

    public void PlayImpact(Vector3 position, float impact)
    {
        if (Time.time - lastThudTime < 0.05f) return;
        lastThudTime = Time.time;
        AudioSource.PlayClipAtPoint(thudClip, position, Mathf.Clamp01(impact / 6f));
    }

    public static void ShadowLabel(Rect r, string text, GUIStyle style, Color color)
    {
        float k = Mathf.Max(1f, Screen.height / 540f);
        style.normal.textColor = new Color(0f, 0f, 0f, color.a * 0.75f);
        GUI.Label(new Rect(r.x + k, r.y + k, r.width, r.height), text, style);
        style.normal.textColor = color;
        GUI.Label(r, text, style);
    }

    void OnGUI()
    {
        if (leftStyle == null)
        {
            leftStyle = new GUIStyle(GUI.skin.label) { fontStyle = FontStyle.Bold, wordWrap = false };
            centerStyle = new GUIStyle(leftStyle) { alignment = TextAnchor.MiddleCenter };
        }
        float o = Screen.height / 1080f;
        float w = Screen.width;

        leftStyle.fontSize = Mathf.RoundToInt(34 * o);
        ShadowLabel(new Rect(30 * o, 24 * o, w, 50 * o), "Mission: Wreck the house", leftStyle, Color.white);
        ShadowLabel(new Rect(30 * o, 68 * o, w, 50 * o), "Toppled: " + toppled + " / " + total + "     Score: " + points, leftStyle, Color.white);

        leftStyle.fontSize = Mathf.RoundToInt(24 * o);
        ShadowLabel(new Rect(30 * o, Screen.height - 54 * o, w, 40 * o),
            "WASD: Move   Shift: Run   Space: Jump   Left click: Swipe   Q: Meow   R: Restart   Esc: Free cursor", leftStyle, new Color(1f, 1f, 1f, 0.85f));

        centerStyle.fontSize = Mathf.RoundToInt(32 * o);
        for (int i = 0; i < toasts.Count; i++)
        {
            float age = Time.time - toasts[i].time;
            if (age > 2.5f) continue;
            Color color = toasts[i].color;
            color.a = Mathf.Clamp01((2.5f - age) * 2f);
            ShadowLabel(new Rect(0, (150 + i * 44) * o, w, 44 * o), toasts[i].text, centerStyle, color);
        }

        if (total > 0 && toppled >= total)
        {
            centerStyle.fontSize = Mathf.RoundToInt(64 * o);
            ShadowLabel(new Rect(0, Screen.height * 0.42f, w, 90 * o), "MISSION COMPLETE: Nothing left standing", centerStyle, new Color(1f, 0.85f, 0.3f));
        }
    }
}
