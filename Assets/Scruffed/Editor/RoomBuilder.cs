using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

/// Builds the test room and the cat from the top menu: "Scruffed > Build Room".
public static class RoomBuilder
{
    const string Root = "Assets/Scruffed";
    const string ScenePath = Root + "/Scenes/CatRoom.unity";
    static readonly Dictionary<string, Material> materials = new Dictionary<string, Material>();
    static readonly List<Vector4> mapShapes = new List<Vector4>();

    [MenuItem("Scruffed/Build Room")]
    public static void Build()
    {
        if (EditorApplication.isPlaying)
        {
            EditorUtility.DisplayDialog("Scruffed", "Stop the game first (press Play again), then build the room.", "OK");
            return;
        }
        if (File.Exists(ScenePath) && !EditorUtility.DisplayDialog("Scruffed",
            "The room already exists. Rebuilding it discards any changes you made to the scene by hand.", "Rebuild", "Cancel")) return;
        if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;

        Directory.CreateDirectory(Root + "/Scenes");
        Directory.CreateDirectory(Root + "/Materials");
        AssetDatabase.Refresh();
        materials.Clear();
        mapShapes.Clear();

        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        MixPaints();
        BuildLighting();
        BuildRoom();
        PlaceProps();
        CatController cat = BuildCat(new Vector3(0f, 0.03f, -1.6f));
        OwnerBrain owner = BuildOwner(new Vector3(1.0f, 0.03f, 2.3f), cat);
        BuildGame(cat, owner);

        AssetDatabase.SaveAssets();
        EditorSceneManager.SaveScene(scene, ScenePath);
        AddSceneToBuildList();
        EditorUtility.DisplayDialog("Scruffed", "The room is ready. Press Play and make a mess!", "OK");
    }

    static void AddSceneToBuildList()
    {
        List<EditorBuildSettingsScene> list = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
        list.RemoveAll(s => s.path == ScenePath);
        list.Insert(0, new EditorBuildSettingsScene(ScenePath, true));
        EditorBuildSettings.scenes = list.ToArray();
    }

    // ---------- Helpers ----------

    static Material Load(string name)
    {
        Material m;
        if (materials.TryGetValue(name, out m)) return m;
        Debug.LogWarning("Scruffed: no material called " + name + ". Using plain white.");
        return Surface(name, "FFFFFF", 0.3f);
    }

    static Color Hex(string rgb)
    {
        int v = System.Convert.ToInt32(rgb, 16);
        return new Color((v >> 16 & 255) / 255f, (v >> 8 & 255) / 255f, (v & 255) / 255f);
    }

    /// Creates or updates a material. Texture files keep smoothness in alpha and have an optional "_N" normal map next to them.
    static Material Surface(string name, string color, float smoothness, string texture = null, float bump = 0f, float metallic = 0f)
    {
        string path = Root + "/Materials/" + name + ".mat";
        Shader shader = Shader.Find(GraphicsSettings.currentRenderPipeline != null ? "Universal Render Pipeline/Lit" : "Standard");
        Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null)
        {
            m = new Material(shader);
            AssetDatabase.CreateAsset(m, path);
        }
        m.shader = shader;
        m.color = Hex(color);
        SetFloat(m, "_Smoothness", smoothness);
        SetFloat(m, "_Glossiness", smoothness);
        SetFloat(m, "_Metallic", metallic);
        if (texture != null)
        {
            m.mainTexture = LoadTexture(texture, false);
            SetFloat(m, "_SmoothnessTextureChannel", 1f);
            m.EnableKeyword("_SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A");
        }
        if (texture != null && bump > 0f)
        {
            m.SetTexture("_BumpMap", LoadTexture(texture + "_N", true));
            SetFloat(m, "_BumpScale", bump);
            m.EnableKeyword("_NORMALMAP");
        }
        EditorUtility.SetDirty(m);
        materials[name] = m;
        return m;
    }

    static void SetFloat(Material m, string property, float value)
    {
        if (m.HasProperty(property)) m.SetFloat(property, value);
    }

    static Texture2D LoadTexture(string name, bool normalMap)
    {
        string path = Root + "/Textures/" + name + ".png";
        TextureImporter importer = AssetImporter.GetAtPath(path) as TextureImporter;
        TextureImporterType type = normalMap ? TextureImporterType.NormalMap : TextureImporterType.Default;
        if (importer != null && (importer.textureType != type || importer.anisoLevel != 8))
        {
            importer.textureType = type;
            importer.anisoLevel = 8;
            importer.SaveAndReimport();
        }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    /// Turns a material into see-through glass or liquid.
    static void MakeTransparent(Material m, float alpha)
    {
        Color c = m.color;
        c.a = alpha;
        m.color = c;
        SetFloat(m, "_Surface", 1f);
        SetFloat(m, "_Blend", 0f);
        SetFloat(m, "_BlendModePreserveSpecular", 1f);
        SetFloat(m, "_SrcBlend", (float)BlendMode.One);
        SetFloat(m, "_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
        SetFloat(m, "_SrcBlendAlpha", (float)BlendMode.One);
        SetFloat(m, "_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
        SetFloat(m, "_ZWrite", 0f);
        m.SetOverrideTag("RenderType", "Transparent");
        m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
        m.EnableKeyword("_ALPHAPREMULTIPLY_ON");
        m.renderQueue = (int)RenderQueue.Transparent;
    }

    static void MakeGlow(Material m, float strength)
    {
        m.SetColor("_EmissionColor", m.color * strength);
        m.EnableKeyword("_EMISSION");
        m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
    }

    /// Every material name used by the models in tools/art.
    static void MixPaints()
    {
        Surface("FloorOak", "FFFFFF", 1f, "FloorOak", 0.8f);
        Surface("Walnut", "9A6A48", 0.9f, "Wood", 0.5f);
        Surface("Oak", "E0B88C", 0.85f, "Wood", 0.5f);
        Surface("Wall", "E9E2D4", 1f, "Plaster", 0.35f);
        Surface("Ceiling", "F4F1EA", 0.7f, "Plaster", 0.3f);
        Surface("WhitePaint", "F1EEE7", 0.55f);
        Surface("Tiles", "FFFFFF", 1f, "Tiles", 0.7f);
        Surface("Quartz", "FFFFFF", 1f, "Quartz");
        Surface("Cabinet", "3F5A5C", 0.48f);
        Surface("Rug", "FFFFFF", 1f, "Rug", 1f);
        Surface("RugEdge", "2A1512", 0.05f);
        Surface("Fringe", "D9CBAC", 0.05f);
        Surface("Sofa", "5B7F80", 1f, "Fabric", 1f);
        Surface("Cushion", "D9A24A", 1f, "Fabric", 1f);
        Surface("CushionDark", "E6DECF", 1f, "Fabric", 1f);
        Surface("Curtain", "F2EADB", 1f, "Fabric", 0.6f);
        Surface("Cardboard", "FFFFFF", 1f, "Cardboard", 0.6f);
        Surface("Tape", "C79B62", 0.75f);
        Surface("CerealBox", "FFFFFF", 1f, "CerealBox");
        Surface("CerealSide", "D69426", 0.45f);
        Surface("PillLabel", "FFFFFF", 1f, "PillLabel");
        Surface("PrintHills", "FFFFFF", 1f, "PrintHills");
        Surface("PrintWanted", "FFFFFF", 1f, "PrintWanted");

        Surface("Steel", "C4C6C8", 0.78f, null, 0f, 1f);
        Surface("Brass", "C9A25A", 0.72f, null, 0f, 1f);
        Surface("Gold", "E8B84A", 0.86f, null, 0f, 1f);
        Surface("BlackMetal", "1C1C1E", 0.5f, null, 0f, 0.6f);
        Surface("BlackPlastic", "18181A", 0.45f);
        Surface("BlackGlass", "0B0C0E", 0.95f);
        Surface("WhitePlastic", "EFEFEC", 0.6f);
        Surface("RedPlastic", "B3261E", 0.5f);
        Surface("Rubber", "3A3A3E", 0.25f);
        Surface("SinkShadow", "2B2C2E", 0.4f);
        Surface("CeramicWhite", "F0EDE5", 0.88f);
        Surface("CeramicRed", "A8281F", 0.88f);
        Surface("CeramicBlue", "1E3F7A", 0.92f);
        Surface("Terracotta", "B5623F", 0.2f);
        Surface("Soil", "2E2119", 0.05f);
        Surface("Leaf", "3E6B35", 0.5f);
        Surface("Cookie", "B57B3E", 0.15f);
        Surface("Coffee", "24140B", 0.92f);
        Surface("Paper", "EFE9DA", 0.15f);
        Surface("BookRed", "8E2B25", 0.3f);
        Surface("BookGreen", "2F5D46", 0.3f);
        Surface("BookMustard", "C8932F", 0.3f);
        Surface("BookNavy", "22355A", 0.3f);
        Surface("LampShade", "20302F", 0.6f);

        MakeTransparent(Surface("Glass", "DCECEF", 0.96f), 0.14f);
        MakeTransparent(Surface("WindowGlass", "E4F0F4", 0.97f), 0.06f);
        MakeTransparent(Surface("Water", "BFDDE4", 0.95f), 0.22f);
        MakeTransparent(Surface("Tea", "A33A0C", 0.93f), 0.8f);
        MakeTransparent(Surface("AmberPlastic", "C96A12", 0.85f), 0.72f);
        MakeGlow(Surface("Bulb", "FFE2B0", 0.5f), 6f);
    }

    /// Puts one of the models from Assets/Scruffed/Models into the scene and gives it our materials.
    static GameObject Model(string name, Transform parent, Vector3 position, float angle = 0f)
    {
        GameObject source = AssetDatabase.LoadAssetAtPath<GameObject>(Root + "/Models/" + name + ".fbx");
        // The holder carries our position, so whatever root rotation the importer adds is left alone.
        GameObject holder = new GameObject(name);
        holder.transform.SetParent(parent, false);
        holder.transform.localPosition = position;
        holder.transform.localRotation = Quaternion.Euler(0f, angle, 0f);
        if (source == null)
        {
            Debug.LogError("Scruffed: missing model " + name + ". Import the whole Assets/Scruffed folder.");
            return holder;
        }
        GameObject o = (GameObject)PrefabUtility.InstantiatePrefab(source);
        o.transform.SetParent(holder.transform, false);
        foreach (Renderer r in o.GetComponentsInChildren<Renderer>())
        {
            Material[] list = r.sharedMaterials;
            for (int i = 0; i < list.Length; i++)
                if (list[i] != null) list[i] = Load(list[i].name);
            r.sharedMaterials = list;
            // Transparent surfaces would otherwise cast solid shadows.
            if (list.Length == 1 && list[0] != null && list[0].renderQueue >= (int)RenderQueue.Transparent) r.shadowCastingMode = ShadowCastingMode.Off;
        }
        return holder;
    }

    /// An invisible box the cat can stand on or bump into.
    static void Solid(string name, Transform parent, Vector3 position, Vector3 size)
    {
        GameObject o = new GameObject(name + " Collider");
        o.transform.SetParent(parent, false);
        o.transform.localPosition = position;
        o.AddComponent<BoxCollider>().size = size;
        o.isStatic = true;

        // Furniture big enough to matter also goes on the map.
        Vector3 across = o.transform.rotation * new Vector3(size.x, 0f, 0f), along = o.transform.rotation * new Vector3(0f, 0f, size.z);
        float width = Mathf.Abs(across.x) + Mathf.Abs(along.x), depth = Mathf.Abs(across.z) + Mathf.Abs(along.z);
        if (width * depth > 0.12f && width < 9f && depth < 6.9f) mapShapes.Add(new Vector4(o.transform.position.x, o.transform.position.z, width, depth));
    }

    static Transform Group(string name, Vector3 position, float angle = 0f)
    {
        Transform t = new GameObject(name).transform;
        t.position = position;
        t.rotation = Quaternion.Euler(0f, angle, 0f);
        return t;
    }

    // ---------- Room ----------

    static Light AddLight(string name, LightType type, Vector3 position, string color, float intensity, float range, LightShadows shadows)
    {
        Light l = new GameObject(name).AddComponent<Light>();
        l.type = type;
        l.transform.position = position;
        l.color = Hex(color);
        l.intensity = intensity;
        l.range = range;
        l.shadows = shadows;
        return l;
    }

    static void BuildLighting()
    {
        // Late afternoon sun through the balcony door
        Light sun = AddLight("Sun", LightType.Directional, new Vector3(6f, 5f, -2f), "FFE3BC", 2.6f, 10f, LightShadows.Soft);
        sun.transform.rotation = Quaternion.Euler(36f, -64f, 0f);
        sun.shadowStrength = 1f;
        RenderSettings.sun = sun;

        // Daylight spilling in from both windows, and the sun bouncing off the floor
        AddLight("Balcony Fill", LightType.Point, new Vector3(3.6f, 1.6f, -0.1f), "D6E6FF", 2.2f, 7f, LightShadows.None);
        AddLight("Window Fill", LightType.Point, new Vector3(-0.75f, 1.7f, 2.8f), "D6E6FF", 1.4f, 5f, LightShadows.None);
        AddLight("Floor Bounce", LightType.Point, new Vector3(2.6f, 0.35f, -0.4f), "FFC892", 0.9f, 5f, LightShadows.None);
        AddLight("Pendant Light", LightType.Point, new Vector3(1.9f, 1.76f, 0.2f), "FFCF91", 1.6f, 4.5f, LightShadows.Soft);

        string skyPath = Root + "/Materials/Sky.mat";
        Shader skyShader = Shader.Find("Skybox/Procedural");
        Material sky = AssetDatabase.LoadAssetAtPath<Material>(skyPath);
        if (sky == null && skyShader != null)
        {
            sky = new Material(skyShader);
            AssetDatabase.CreateAsset(sky, skyPath);
        }
        if (sky != null)
        {
            SetFloat(sky, "_Exposure", 1.25f);
            SetFloat(sky, "_AtmosphereThickness", 0.85f);
            RenderSettings.skybox = sky;
        }
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(0.58f, 0.58f, 0.60f);
        RenderSettings.ambientEquatorColor = new Color(0.50f, 0.48f, 0.45f);
        RenderSettings.ambientGroundColor = new Color(0.38f, 0.30f, 0.23f);

        // Gives glass, metal and the floor a real room to reflect
        ReflectionProbe probe = new GameObject("Reflection Probe").AddComponent<ReflectionProbe>();
        probe.transform.position = new Vector3(0f, 1.3f, 0f);
        probe.size = new Vector3(9.2f, 3f, 7.2f);
        probe.center = new Vector3(0f, 0.1f, 0f);
        probe.boxProjection = true;
        probe.resolution = 256;
        probe.mode = ReflectionProbeMode.Realtime;
        probe.refreshMode = ReflectionProbeRefreshMode.OnAwake;
    }

    static void BuildRoom()
    {
        // 9 x 7 metres, 2.8 metres high.
        Transform room = Group("Room", Vector3.zero);
        Model("Room", room, Vector3.zero);
        Model("WindowPanes", room, Vector3.zero);
        Solid("Floor", room, new Vector3(0f, -0.1f, 0f), new Vector3(9.4f, 0.2f, 7.4f));
        Solid("Ceiling", room, new Vector3(0f, 2.9f, 0f), new Vector3(9.4f, 0.2f, 7.4f));
        Solid("Wall Back", room, new Vector3(0f, 1.4f, 3.6f), new Vector3(9.4f, 2.8f, 0.2f));
        Solid("Wall Front", room, new Vector3(0f, 1.4f, -3.6f), new Vector3(9.4f, 2.8f, 0.2f));
        Solid("Wall Right", room, new Vector3(4.6f, 1.4f, 0f), new Vector3(0.2f, 2.8f, 7f));
        Solid("Wall Left", room, new Vector3(-4.6f, 1.4f, 0f), new Vector3(0.2f, 2.8f, 7f));
        Solid("Window Sill", room, new Vector3(-0.75f, 0.935f, 3.44f), new Vector3(1.76f, 0.03f, 0.2f));
        Model("Rug", room, new Vector3(-2.2f, 0f, 0.2f));

        // Curtains
        Model("CurtainRail", room, new Vector3(-0.75f, 2.42f, 3.4f));
        Model("Curtain", room, new Vector3(-1.62f, 0.01f, 3.4f));
        Model("Curtain", room, new Vector3(0.13f, 0.01f, 3.4f), 180f);
        Model("CurtainRail", room, new Vector3(4.4f, 2.42f, -0.1f), 90f).transform.localScale = new Vector3(1.22f, 1f, 1f);
        Model("Curtain", room, new Vector3(4.4f, 0.01f, -1.44f), 90f);
        Model("Curtain", room, new Vector3(4.4f, 0.01f, 1.24f), -90f);

        // Pictures
        Model("FrameHills", room, new Vector3(-4.484f, 1.62f, 0.62f), -90f);
        Model("FrameWanted", room, new Vector3(-4.484f, 1.62f, -0.18f), -90f);

        // Kitchen counter and the shelf above it
        Transform kitchen = Group("Kitchen", new Vector3(2.4f, 0f, 3.18f));
        Model("Kitchen", kitchen, Vector3.zero);
        Model("WallShelf", kitchen, new Vector3(0f, 1.6f, 0.15f));
        Solid("Cabinet", kitchen, new Vector3(0f, 0.43f, 0f), new Vector3(3.6f, 0.86f, 0.6f));
        Solid("Countertop", kitchen, new Vector3(0f, 0.88f, -0.02f), new Vector3(3.7f, 0.04f, 0.64f));
        Solid("Shelf", kitchen, new Vector3(0f, 1.6f, 0.15f), new Vector3(2.4f, 0.04f, 0.3f));
        Solid("Tap", kitchen, new Vector3(0.62f, 1.05f, 0.15f), new Vector3(0.05f, 0.3f, 0.16f));

        // Dining table, chairs and lamp
        Transform table = Group("Dining Table", new Vector3(1.9f, 0f, 0.2f));
        Model("DiningTable", table, Vector3.zero);
        Solid("Top", table, new Vector3(0f, 0.7f, 0f), new Vector3(1.7f, 0.05f, 0.95f));
        for (int i = 0; i < 4; i++)
            Solid("Leg", table, new Vector3(i % 2 == 0 ? -0.77f : 0.77f, 0.3375f, i < 2 ? -0.4f : 0.4f), new Vector3(0.07f, 0.675f, 0.07f));
        Model("PendantLamp", table, new Vector3(0f, 2.8f, 0f));
        Solid("Lamp", table, new Vector3(0f, 1.9f, 0f), new Vector3(0.32f, 0.2f, 0.32f));
        BuildChair(new Vector3(1.5f, 0f, -0.75f), 172f);
        BuildChair(new Vector3(2.4f, 0f, 1.15f), 6f);

        // Sofa: back against the wall, facing the room
        Transform sofa = Group("Sofa", new Vector3(-3.95f, 0f, 0.2f), 90f);
        Model("Sofa", sofa, Vector3.zero);
        Solid("Seat", sofa, new Vector3(0f, 0.27f, 0f), new Vector3(2.1f, 0.3f, 0.85f));
        Solid("Backrest", sofa, new Vector3(0f, 0.61f, -0.29f), new Vector3(2.1f, 0.4f, 0.27f));
        Solid("Arm Right", sofa, new Vector3(0.97f, 0.5f, 0f), new Vector3(0.16f, 0.17f, 0.85f));
        Solid("Arm Left", sofa, new Vector3(-0.97f, 0.5f, 0f), new Vector3(0.16f, 0.17f, 0.85f));
        Solid("Pillow Right", sofa, new Vector3(0.68f, 0.6f, -0.06f), new Vector3(0.38f, 0.36f, 0.2f));
        Solid("Pillow Left", sofa, new Vector3(-0.66f, 0.6f, -0.06f), new Vector3(0.38f, 0.36f, 0.2f));
        for (int i = 0; i < 4; i++)
            Solid("Leg", sofa, new Vector3(i % 2 == 0 ? -0.93f : 0.93f, 0.06f, i < 2 ? -0.34f : 0.34f), new Vector3(0.06f, 0.12f, 0.06f));

        Transform coffee = Group("Coffee Table", new Vector3(-2.2f, 0f, 0.2f));
        Model("CoffeeTable", coffee, new Vector3(0f, 0.012f, 0f)).transform.localScale = new Vector3(1f, 0.974f, 1f);
        Solid("Top", coffee, new Vector3(0f, 0.45f, 0f), new Vector3(0.6f, 0.04f, 1.1f));
        Solid("Lower Shelf", coffee, new Vector3(0f, 0.18f, 0f), new Vector3(0.46f, 0.03f, 0.92f));

        // Bookshelf: the cat can climb it shelf by shelf
        Transform shelf = Group("Bookshelf", new Vector3(-2.75f, 0f, 3.3f));
        Model("Bookshelf", shelf, Vector3.zero);
        Solid("Side Right", shelf, new Vector3(0.78f, 0.8f, 0f), new Vector3(0.04f, 1.6f, 0.34f));
        Solid("Side Left", shelf, new Vector3(-0.78f, 0.8f, 0f), new Vector3(0.04f, 1.6f, 0.34f));
        for (int i = 0; i < 3; i++)
            Solid("Shelf", shelf, new Vector3(0f, 0.1f + i * 0.74f, 0f), new Vector3(1.52f, 0.04f, 0.34f));
        Solid("Bottom Row", shelf, new Vector3(-0.38f, 0.25f, 0.03f), new Vector3(0.74f, 0.26f, 0.19f));
        Solid("Basket", shelf, new Vector3(0.45f, 0.225f, 0.01f), new Vector3(0.46f, 0.21f, 0.27f));
    }

    static void BuildChair(Vector3 position, float angle)
    {
        Transform s = Group("Chair", position, angle);
        Model("Chair", s, Vector3.zero);
        Solid("Seat", s, new Vector3(0f, 0.465f, 0f), new Vector3(0.42f, 0.05f, 0.42f));
        Solid("Backrest", s, new Vector3(0f, 0.72f, 0.2f), new Vector3(0.4f, 0.46f, 0.05f));
        for (int i = 0; i < 4; i++)
            Solid("Leg", s, new Vector3(i % 2 == 0 ? -0.18f : 0.18f, 0.22f, i < 2 ? -0.18f : 0.19f), new Vector3(0.04f, 0.44f, 0.04f));
    }

    // ---------- Things to knock over ----------

    /// "basePoint" is where the bottom of the prop touches the surface. "size" is its box collider.
    static void Prop(string model, string label, Vector3 basePoint, Vector3 size, float mass, int points, bool breakable, float angle = 0f)
    {
        GameObject o = new GameObject(label);
        o.transform.position = basePoint + Vector3.up * (size.y * 0.5f + 0.003f);
        o.transform.rotation = Quaternion.Euler(0f, angle, 0f);
        o.AddComponent<BoxCollider>().size = size;
        Model(model, o.transform, Vector3.up * (size.y * -0.5f));
        Rigidbody rb = o.AddComponent<Rigidbody>();
        rb.mass = mass;
        rb.interpolation = RigidbodyInterpolation.Interpolate;
        rb.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
        Toppleable t = o.AddComponent<Toppleable>();
        t.displayName = label;
        t.points = points;
        t.breakable = breakable;
    }

    static void PlaceProps()
    {
        // Dining table (top at 0.725 m)
        Vector3 glass = new Vector3(0.068f, 0.13f, 0.068f);
        Prop("Glass", "Glass", new Vector3(1.3f, 0.725f, -0.05f), glass, 0.2f, 10, true);
        Prop("Glass", "Glass", new Vector3(1.6f, 0.725f, 0.5f), glass, 0.2f, 10, true);
        Prop("Glass", "Glass", new Vector3(2.5f, 0.725f, 0.45f), glass, 0.2f, 10, true);
        Prop("WaterJug", "Water jug", new Vector3(2f, 0.725f, 0.2f), new Vector3(0.11f, 0.26f, 0.11f), 0.6f, 20, true, 40f);
        Prop("SaltShaker", "Salt shaker", new Vector3(2.25f, 0.725f, 0f), new Vector3(0.044f, 0.1f, 0.044f), 0.12f, 10, false);

        // Counter (top at 0.90 m) and wall shelf (top at 1.62 m)
        Prop("Mug", "Coffee mug", new Vector3(0.85f, 0.9f, 3f), new Vector3(0.082f, 0.1f, 0.082f), 0.3f, 10, true, 130f);
        Prop("CookieJar", "Cookie jar", new Vector3(1.85f, 0.9f, 3.15f), new Vector3(0.108f, 0.2f, 0.108f), 0.5f, 15, true);
        Prop("CerealBox", "Cereal box", new Vector3(2.2f, 0.9f, 3.2f), new Vector3(0.2f, 0.3f, 0.07f), 0.35f, 10, false, -8f);
        Prop("PillBottle", "Pill bottle", new Vector3(2.5f, 0.9f, 3f), new Vector3(0.054f, 0.12f, 0.054f), 0.15f, 25, false, 190f);
        Prop("Toaster", "Toaster", new Vector3(3.7f, 0.9f, 3.15f), new Vector3(0.28f, 0.19f, 0.165f), 1.6f, 25, false, -6f);
        Prop("Vase", "Grandma's vase", new Vector3(2.4f, 1.62f, 3.3f), new Vector3(0.125f, 0.32f, 0.125f), 0.7f, 50, true);
        Prop("PlateStack", "Stack of plates", new Vector3(3.1f, 1.62f, 3.3f), new Vector3(0.18f, 0.136f, 0.18f), 0.9f, 40, true);

        // Coffee table (top at 0.47 m)
        Prop("Remote", "TV remote", new Vector3(-2.2f, 0.47f, 0f), new Vector3(0.048f, 0.022f, 0.168f), 0.12f, 10, false, 24f);
        Prop("TeaGlass", "Tea glass", new Vector3(-2.1f, 0.47f, 0.5f), new Vector3(0.072f, 0.11f, 0.072f), 0.18f, 10, true);

        // Bookshelf (shelf tops at 0.12, 0.86 and 1.60 m)
        string[] books = { "BookRed", "BookGreen", "BookMustard", "BookNavy" };
        for (int i = 0; i < 4; i++)
            Prop(books[i], "Book", new Vector3(-3.25f + i * 0.07f, 0.86f, 3.28f), new Vector3(0.045f, 0.26f, 0.18f), 0.4f, 5, false);
        Prop("PottedPlant", "Potted plant", new Vector3(-2.35f, 0.86f, 3.27f), new Vector3(0.145f, 0.17f, 0.145f), 0.8f, 20, true);
        Prop("Trophy", "First place trophy", new Vector3(-2.75f, 1.6f, 3.28f), new Vector3(0.1f, 0.28f, 0.1f), 0.6f, 30, false);

        // Delivery boxes in the corner
        Prop("BoxLarge", "Delivery box", new Vector3(3.8f, 0f, -2.7f), new Vector3(0.5f, 0.402f, 0.5f), 1.5f, 10, false, 5f);
        Prop("BoxMedium", "Delivery box", new Vector3(3.8f, 0.407f, -2.7f), new Vector3(0.38f, 0.302f, 0.38f), 0.9f, 10, false, -11f);
        Prop("BoxSmall", "Delivery box", new Vector3(3.8f, 0.714f, -2.7f), new Vector3(0.25f, 0.222f, 0.25f), 0.5f, 10, false, 17f);
    }

    // ---------- Cat ----------

    const int FurLayers = 16;

    /// The skin, plus one material per fur layer. Every layer uses the same hair map but cuts away more of it, so hairs taper to a point.
    static void MixFur()
    {
        Texture2D coat = LoadTexture("CatFur", false);
        TextureImporter importer = AssetImporter.GetAtPath(Root + "/Textures/CatFur.png") as TextureImporter;
        if (importer != null && !importer.mipMapsPreserveCoverage)
        {
            importer.mipMapsPreserveCoverage = true;
            importer.alphaTestReferenceValue = 0.5f;
            importer.SaveAndReimport();
        }

        Material skin = Surface("CatSkin", "B8B4B0", 0.25f);
        skin.mainTexture = coat;
        for (int i = 1; i <= FurLayers; i++)
        {
            float t = i / (float)FurLayers;
            Material fur = Surface("CatFur" + i.ToString("00"), "FFFFFF", 0.22f);
            float shade = Mathf.Lerp(0.72f, 1f, t);   // darker towards the roots
            fur.color = new Color(shade, shade, shade);
            fur.mainTexture = coat;
            SetFloat(fur, "_AlphaClip", 1f);
            SetFloat(fur, "_AlphaToMask", 1f);
            SetFloat(fur, "_Cutoff", 0.10f + 0.80f * Mathf.Pow(t, 0.9f));
            fur.SetOverrideTag("RenderType", "TransparentCutout");
            fur.EnableKeyword("_ALPHATEST_ON");
            fur.renderQueue = (int)RenderQueue.AlphaTest;
        }
        Surface("CatEye", "FFFFFF", 0.96f).mainTexture = LoadTexture("CatEye", false);
        Surface("CatWhisker", "F4F2EE", 0.4f);
    }

    static CatController BuildCat(Vector3 position)
    {
        MixFur();

        GameObject cat = new GameObject("Cat");
        cat.transform.position = position;
        cat.layer = 2;   // Ignore Raycast, so the camera does not collide with the cat itself
        CharacterController cc = cat.AddComponent<CharacterController>();
        cc.radius = 0.15f;
        cc.height = 0.36f;
        cc.center = new Vector3(0f, 0.18f, 0f);
        cc.skinWidth = 0.015f;
        cc.stepOffset = 0.08f;
        cc.minMoveDistance = 0f;
        AudioSource source = cat.AddComponent<AudioSource>();
        source.playOnAwake = false;
        source.spatialBlend = 0.4f;
        cat.AddComponent<CatVoice>();

        Transform visual = new GameObject("Visual").transform;
        visual.SetParent(cat.transform, false);
        visual.localPosition = new Vector3(0f, -0.015f, 0.02f);
        Transform model = Model("Cat", visual, Vector3.zero).transform;
        foreach (SkinnedMeshRenderer r in model.GetComponentsInChildren<SkinnedMeshRenderer>())
        {
            r.updateWhenOffscreen = true;
            if (r.name == "CatFur" || r.name == "CatWhiskers") r.shadowCastingMode = ShadowCastingMode.Off;
        }
        CatRig rig = cat.AddComponent<CatRig>();
        rig.visual = visual;
        CatController controller = cat.AddComponent<CatController>();
        controller.rig = rig;

        GameObject cam = new GameObject("Main Camera");
        cam.tag = "MainCamera";
        Camera c = cam.AddComponent<Camera>();
        c.nearClipPlane = 0.03f;
        c.farClipPlane = 60f;
        c.fieldOfView = 55f;
        c.clearFlags = CameraClearFlags.Skybox;
        cam.AddComponent<AudioListener>();
        cam.transform.position = position + new Vector3(0f, 0.95f, -1.7f);
        cam.transform.rotation = Quaternion.Euler(18f, 0f, 0f);
        cam.AddComponent<CatCamera>().target = cat.transform;
        controller.cameraTransform = cam.transform;
        ApplyLook(cam);
        return controller;
    }

    // ---------- Owner ----------

    static OwnerBrain BuildOwner(Vector3 position, CatController cat)
    {
        Surface("OwnerSkin", "FFFFFF", 1f, "OwnerSkin");
        Surface("OwnerEye", "FFFFFF", 0.93f).mainTexture = LoadTexture("OwnerEye", false);
        Surface("OwnerHair", "3B2A20", 0.28f);
        Surface("OwnerShirt", "8E959C", 1f, "Fabric", 0.35f);
        Surface("OwnerTrousers", "3C4354", 1f, "Fabric", 0.4f);
        Surface("OwnerSocks", "E4DFD2", 1f, "Fabric", 0.5f);
        Surface("OwnerSlippers", "8A4A3C", 1f, "Fabric", 1f);

        GameObject o = new GameObject("Owner");
        o.transform.position = position;
        o.transform.rotation = Quaternion.Euler(0f, 180f, 0f);
        o.layer = 2;   // Ignore Raycast, so he does not block the camera or his own view
        CharacterController cc = o.AddComponent<CharacterController>();
        cc.radius = 0.22f;
        cc.height = 1.76f;
        cc.center = new Vector3(0f, 0.88f, 0f);
        cc.skinWidth = 0.02f;
        cc.stepOffset = 0.1f;
        AudioSource feet = o.AddComponent<AudioSource>();
        feet.playOnAwake = false;
        feet.spatialBlend = 1f;
        feet.minDistance = 0.8f;
        feet.maxDistance = 9f;

        Transform visual = new GameObject("Visual").transform;
        visual.SetParent(o.transform, false);
        Transform model = Model("Owner", visual, new Vector3(0f, -0.02f, 0f)).transform;
        foreach (SkinnedMeshRenderer r in model.GetComponentsInChildren<SkinnedMeshRenderer>()) r.updateWhenOffscreen = true;
        OwnerRig rig = o.AddComponent<OwnerRig>();
        rig.visual = visual;
        rig.carried = Model("PillBottle", o.transform, Vector3.zero);
        rig.carried.name = "Suspicious Bottle";

        OwnerBrain brain = o.AddComponent<OwnerBrain>();
        brain.cat = cat;
        brain.rig = rig;
        Vector3[] spots = { new Vector3(1.4f, 0f, 2.45f), new Vector3(3.0f, 0f, 2.45f), new Vector3(-2.6f, 0f, 2.7f), new Vector3(-0.75f, 0f, 2.9f), new Vector3(-2.9f, 0f, -0.7f), new Vector3(3.8f, 0f, -0.9f) };
        Transform chores = Group("Chores", Vector3.zero);
        brain.chores = new Transform[spots.Length];
        for (int i = 0; i < spots.Length; i++)
        {
            Transform t = new GameObject("Chore " + (i + 1)).transform;
            t.SetParent(chores, false);
            t.localPosition = spots[i];
            brain.chores[i] = t;
        }
        return brain;
    }

    // ---------- Rules ----------

    static void HidingPlace(Transform parent, string name, Vector3 position, float radius)
    {
        GameObject o = new GameObject(name);
        o.transform.SetParent(parent, false);
        o.transform.localPosition = position;
        o.AddComponent<HidingSpot>().radius = radius;
    }

    static void BuildGame(CatController cat, OwnerBrain owner)
    {
        Transform hiding = Group("Hiding Spots", Vector3.zero);
        HidingPlace(hiding, "Behind the left curtain", new Vector3(-1.62f, 0f, 3.3f), 0.38f);
        HidingPlace(hiding, "Behind the right curtain", new Vector3(0.13f, 0f, 3.3f), 0.38f);
        HidingPlace(hiding, "Balcony curtain by the boxes", new Vector3(4.25f, 0f, -1.44f), 0.4f);
        HidingPlace(hiding, "Balcony curtain by the kitchen", new Vector3(4.25f, 0f, 1.24f), 0.4f);
        HidingPlace(hiding, "Corner by the bookshelf", new Vector3(-4.05f, 0f, 3.2f), 0.42f);
        HidingPlace(hiding, "Behind the delivery boxes", new Vector3(4.25f, 0f, -3.2f), 0.45f);

        // The mission marker: a soft column of light
        Material glow = Surface("Marker", "FFC838", 0.2f);
        MakeTransparent(glow, 0.32f);
        MakeGlow(glow, 1.6f);
        GameObject marker = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        marker.name = "Mission Marker";
        Object.DestroyImmediate(marker.GetComponent<Collider>());
        Renderer look = marker.GetComponent<Renderer>();
        look.sharedMaterial = glow;
        look.shadowCastingMode = ShadowCastingMode.Off;
        Transform holder = new GameObject("Marker").transform;
        marker.transform.SetParent(holder, false);
        marker.transform.localPosition = new Vector3(0f, 0.09f, 0f);
        marker.transform.localScale = new Vector3(0.8f, 0.08f, 0.8f);

        GameObject game = new GameObject("GameManager");
        GameManager manager = game.AddComponent<GameManager>();
        MissionDirector missions = game.AddComponent<MissionDirector>();
        Hud hud = game.AddComponent<Hud>();
        manager.cat = missions.cat = hud.cat = cat;
        manager.owner = missions.owner = hud.owner = owner;
        manager.missions = hud.missions = missions;
        missions.marker = holder;
        hud.mapShapes = mapShapes.ToArray();
    }

    /// Film-like image settings. They live in their own assembly because they only compile when URP is installed.
    static void ApplyLook(GameObject cam)
    {
        System.Type look = System.Type.GetType("UrpLook, Scruffed.Urp.Editor");
        if (look != null) look.GetMethod("Apply").Invoke(null, new object[] { cam, Root + "/Materials/Look.asset" });
        else Debug.LogWarning("Scruffed: URP was not found, so image effects are off. Use the 3D (URP) template for the intended look.");
    }
}
