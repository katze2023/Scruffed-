using UnityEngine;

/// Everything drawn on the screen: the map, anger stars, mission text, subtitles and the big banners.
public class Hud : MonoBehaviour
{
    public CatController cat;
    public OwnerBrain owner;
    public MissionDirector missions;
    [Tooltip("Outlines for the map: x, z, width, depth. Filled in by the Build House menu.")]
    public Vector4[] mapFloors = new Vector4[0], mapWalls = new Vector4[0], mapFurniture = new Vector4[0];
    public Vector2 houseMin, houseMax;

    static readonly Color Red = new Color(0.93f, 0.25f, 0.2f), Gold = new Color(1f, 0.8f, 0.25f), Green = new Color(0.45f, 0.85f, 0.5f), Blue = new Color(0.4f, 0.7f, 1f);
    static readonly Color Panel = new Color(0.05f, 0.06f, 0.08f, 0.62f);

    GUIStyle left, right, center;
    Texture2D star, arrow, dot;
    float unit;

    void Awake()
    {
        // Icons are drawn in code so that they stay sharp and need no extra files.
        star = Icon((x, y) =>
        {
            // Distance from the middle to the edge of a five-pointed star in this direction.
            const float outer = 0.95f, inner = 0.42f, half = Mathf.PI / 5f;
            float angle = Mathf.Abs(Mathf.Repeat(Mathf.Atan2(x, y) + half, half * 2f) - half);
            return outer * inner * Mathf.Sin(half) / (outer * Mathf.Sin(angle) + inner * Mathf.Sin(half - angle)) - Mathf.Sqrt(x * x + y * y);
        });
        arrow = Icon((x, y) => Mathf.Min(0.42f * (0.9f - y) - Mathf.Abs(x), y + 0.8f - Mathf.Max(0f, 0.55f - Mathf.Abs(x) * 0.9f)));
        dot = Icon((x, y) => 0.8f - Mathf.Sqrt(x * x + y * y));
    }

    /// "inside" is positive inside the shape. x and y run from -1 to 1, y up.
    static Texture2D Icon(System.Func<float, float, float> inside)
    {
        const int size = 64;
        Texture2D t = new Texture2D(size, size, TextureFormat.RGBA32, false);
        Color[] pixels = new Color[size * size];
        for (int i = 0; i < pixels.Length; i++)
        {
            float x = (i % size + 0.5f) / size * 2f - 1f, y = (i / size + 0.5f) / size * 2f - 1f;
            pixels[i] = new Color(1f, 1f, 1f, Mathf.Clamp01(inside(x, y) * size * 0.4f));
        }
        t.SetPixels(pixels);
        t.Apply();
        return t;
    }

    public static void Label(Rect r, string text, GUIStyle style, Color color)
    {
        float k = Mathf.Max(1f, Screen.height / 540f);
        style.normal.textColor = new Color(0f, 0f, 0f, color.a * 0.75f);
        GUI.Label(new Rect(r.x + k, r.y + k, r.width, r.height), text, style);
        style.normal.textColor = color;
        GUI.Label(r, text, style);
    }

    static void Fill(Rect r, Color color)
    {
        GUI.color = color;
        GUI.DrawTexture(r, Texture2D.whiteTexture);
        GUI.color = Color.white;
    }

    void Draw(Texture2D icon, float x, float y, float size, Color color, float angle = 0f)
    {
        Matrix4x4 before = GUI.matrix;
        if (angle != 0f) GUIUtility.RotateAroundPivot(angle, new Vector2(x, y));
        GUI.color = color;
        GUI.DrawTexture(new Rect(x - size * 0.5f, y - size * 0.5f, size, size), icon);
        GUI.color = Color.white;
        GUI.matrix = before;
    }

    GUIStyle Sized(GUIStyle style, float size)
    {
        style.fontSize = Mathf.Max(8, Mathf.RoundToInt(size * unit));
        return style;
    }

    void OnGUI()
    {
        GameManager game = GameManager.Instance;
        if (game == null || cat == null || Event.current.type != EventType.Repaint) return;
        if (left == null)
        {
            left = new GUIStyle(GUI.skin.label) { fontStyle = FontStyle.Bold, wordWrap = false };
            right = new GUIStyle(left) { alignment = TextAnchor.UpperRight };
            center = new GUIStyle(left) { alignment = TextAnchor.MiddleCenter };
        }
        unit = Screen.height / 1080f;
        float w = Screen.width, h = Screen.height;

        DrawMap(h);
        DrawStatus(game, w);
        DrawMission(w);
        DrawToasts(game, w);

        if (Time.time < game.SubtitleUntil)
            Label(new Rect(0f, h - 176f * unit, w, 50f * unit), "Owner:  " + game.Subtitle, Sized(center, 34), new Color(1f, 0.95f, 0.8f));

        if (cat.Held) DrawWriggle(w, h);
        else if (cat.Climbing) Label(new Rect(0f, h - 236f * unit, w, 44f * unit), "W/S Climb    SPACE Leap", Sized(center, 28), Color.white);
        else if (cat.Sneaking && !cat.Hidden) Label(new Rect(0f, h - 236f * unit, w, 44f * unit), "SNEAKING", Sized(center, 26), new Color(1f, 1f, 1f, 0.75f));
        else if (cat.Hidden) Label(new Rect(0f, h - 236f * unit, w, 44f * unit), "HIDDEN", Sized(center, 30), Green);

        Label(new Rect(0f, h - 46f * unit, w - 28f * unit, 34f * unit), "WASD Move    Shift Run    C Sneak    Space Jump    Left click Swipe    Q Meow or hiss    Sit still to hide    R Restart    Esc Cursor",
            Sized(right, 20), new Color(1f, 1f, 1f, 0.6f));
        DrawBanner(game, w, h);
    }

    void DrawMap(float h)
    {
        float scale = 20f * unit, width = (houseMax.x - houseMin.x) * scale, depth = (houseMax.y - houseMin.y) * scale;
        float x0 = 28f * unit, y0 = h - depth - 52f * unit;
        bool wanted = owner != null && owner.Stars > 0;
        float pulse = wanted ? 0.5f + 0.5f * Mathf.Sin(Time.time * 6f) : 0f;
        Fill(new Rect(x0 - 5f * unit, y0 - 5f * unit, width + 10f * unit, depth + 10f * unit), wanted ? new Color(0.5f + 0.3f * pulse, 0.08f, 0.08f, 0.75f) : Panel);
        Fill(new Rect(x0, y0, width, depth), new Color(0.05f, 0.06f, 0.08f, 0.75f));
        System.Action<Vector4[], Color> draw = (shapes, color) =>
        {
            foreach (Vector4 s in shapes)
                Fill(new Rect(x0 + (s.x - s.z * 0.5f - houseMin.x) * scale, y0 + (houseMax.y - s.y - s.w * 0.5f) * scale, s.z * scale, s.w * scale), color);
        };
        draw(mapFloors, wanted ? new Color(0.42f, 0.17f, 0.17f, 0.85f) : new Color(0.25f, 0.27f, 0.31f, 0.85f));
        draw(mapFurniture, new Color(0.7f, 0.72f, 0.76f, 0.3f));
        draw(mapWalls, new Color(0.92f, 0.93f, 0.95f, 0.8f));

        System.Func<Vector3, Vector2> at = p => new Vector2(x0 + (p.x - houseMin.x) * scale, y0 + (houseMax.y - p.z) * scale);
        if (missions != null && missions.HasMarker && missions.marker != null)
        {
            Vector2 m = at(missions.marker.position);
            Draw(dot, m.x, m.y, 24f * unit, Gold);
        }
        if (owner != null)
        {
            Vector2 o = at(owner.transform.position);
            // The direction he is looking in matters, so the map shows it.
            Draw(arrow, o.x, o.y, 28f * unit, owner.Stars > 0 ? Red : Blue, owner.transform.eulerAngles.y);
        }
        Vector2 c = at(cat.transform.position);
        Draw(arrow, c.x, c.y, 30f * unit, cat.Hidden ? Green : Color.white, cat.transform.eulerAngles.y);

        float bar = 8f * unit, y = y0 + depth + 11f * unit;
        Fill(new Rect(x0, y, width, bar), new Color(0f, 0f, 0f, 0.6f));
        Fill(new Rect(x0, y, width * cat.Stamina, bar), cat.Exhausted ? Red : Green);
    }

    void DrawStatus(GameManager game, float w)
    {
        float size = 46f * unit, x = w - 40f * unit - size * 0.5f, y = 52f * unit;
        int stars = owner != null ? owner.Stars : 0;
        // Stars blink while he has lost sight of the cat.
        bool blink = owner != null && !owner.SeesCat && stars > 0 && Mathf.Repeat(Time.time * 2.4f, 1f) < 0.45f;
        for (int i = 0; i < 5; i++)
            Draw(star, x - i * size * 1.05f, y, size, i < stars ? (blink ? new Color(1f, 1f, 1f, 0.35f) : Gold) : new Color(0f, 0f, 0f, 0.4f));
        Label(new Rect(0f, 84f * unit, w - 36f * unit, 50f * unit), game.Treats + " treats", Sized(right, 38), Color.white);
        Label(new Rect(0f, 130f * unit, w - 36f * unit, 40f * unit), "Toppled " + game.Toppled + " / " + game.Total, Sized(right, 24), new Color(1f, 1f, 1f, 0.75f));
    }

    void DrawMission(float w)
    {
        if (missions == null) return;
        float x = 32f * unit;
        if (missions.Title != null) Label(new Rect(x, 24f * unit, w, 44f * unit), missions.Title, Sized(left, 34), Gold);
        Label(new Rect(x, (missions.Title != null ? 66f : 28f) * unit, w, 40f * unit), missions.Objective, Sized(left, 27), Color.white);
        if (missions.TimeLeft < 0f) return;
        int s = Mathf.CeilToInt(missions.TimeLeft);
        Label(new Rect(x, 104f * unit, w, 48f * unit), s / 60 + ":" + (s % 60).ToString("00"), Sized(left, 38), s <= 10 ? Red : Color.white);
    }

    void DrawToasts(GameManager game, float w)
    {
        for (int i = 0; i < game.toasts.Count; i++)
        {
            float age = Time.time - game.toasts[i].time;
            if (age > 2.5f) continue;
            Color color = game.toasts[i].color;
            color.a = Mathf.Clamp01((2.5f - age) * 2f);
            Label(new Rect(0f, (170f + i * 42f) * unit, w, 42f * unit), game.toasts[i].text, Sized(center, 30), color);
        }
    }

    void DrawWriggle(float w, float h)
    {
        float width = 420f * unit, x = (w - width) * 0.5f, y = h * 0.72f;
        Label(new Rect(0f, y - 56f * unit, w, 48f * unit), "Mash SPACE to wriggle free", Sized(center, 34), Color.white);
        Fill(new Rect(x - 4f * unit, y - 4f * unit, width + 8f * unit, 30f * unit), Panel);
        Fill(new Rect(x, y, width * Mathf.Clamp01(owner.Wriggle), 22f * unit), Gold);
    }

    void DrawBanner(GameManager game, float w, float h)
    {
        float t = Time.unscaledTime - game.BannerStart;
        if (game.BannerTitle == null || t > game.BannerLength) return;
        float alpha = Mathf.Clamp01(t * 4f) * Mathf.Clamp01((game.BannerLength - t) * 2f);
        float height = 210f * unit, y = h * 0.36f;
        Fill(new Rect(0f, y, w, height), new Color(0f, 0f, 0f, 0.55f * alpha));
        Color title = game.BannerIsBad ? Red : Gold;
        title.a = alpha;
        float grow = 1f + 0.12f * Mathf.Exp(-t * 6f);
        Label(new Rect(0f, y + 14f * unit, w, 118f * unit), game.BannerTitle, Sized(center, 92f * grow), title);
        Label(new Rect(0f, y + 132f * unit, w, 52f * unit), game.BannerText, Sized(center, 34), new Color(1f, 1f, 1f, alpha));
    }
}
