using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

/// Builds the apartment, the cat and the owner from the top menu: "Scruffed > Build House".
/// The floor plan and furniture are in RoomBuilder.House.cs.
public static partial class RoomBuilder
{
    const string Root = "Assets/Scruffed";
    const string ScenePath = Root + "/Scenes/House.unity";
    static readonly Dictionary<string, Material> materials = new Dictionary<string, Material>();
    static readonly List<Vector4> mapFloors = new List<Vector4>(), mapWalls = new List<Vector4>(), mapFurniture = new List<Vector4>();

    [MenuItem("Scruffed/Build House")]
    public static void Build()
    {
        if (EditorApplication.isPlaying)
        {
            EditorUtility.DisplayDialog("Scruffed", "Stop the game first (press Play again), then build the house.", "OK");
            return;
        }
        if (File.Exists(ScenePath) && !EditorUtility.DisplayDialog("Scruffed",
            "The house already exists. Rebuilding it discards any changes you made to the scene by hand.", "Rebuild", "Cancel")) return;
        if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;

        Directory.CreateDirectory(Root + "/Scenes");
        Directory.CreateDirectory(Root + "/Materials");
        AssetDatabase.Refresh();
        materials.Clear();
        mapFloors.Clear();
        mapWalls.Clear();
        mapFurniture.Clear();

        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        MixPaints();
        BuildLighting();
        BuildHouse();
        PlaceProps();
        CatController cat = BuildCat(new Vector3(3f, 0.03f, 1.2f));
        OwnerBrain owner = BuildOwner(new Vector3(3.6f, 0.03f, -2.1f), cat);
        BuildGame(cat, owner);

        AssetDatabase.SaveAssets();
        EditorSceneManager.SaveScene(scene, ScenePath);
        AddSceneToBuildList();
        EditorUtility.DisplayDialog("Scruffed", "The house is ready. Press Play and make a mess!", "OK");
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

    /// A picture that lights itself, such as a television.
    static void MakeScreen(Material m, float strength)
    {
        m.SetTexture("_EmissionMap", m.mainTexture as Texture2D);
        m.SetColor("_EmissionColor", Color.white * strength);
        m.EnableKeyword("_EMISSION");
    }

    /// Every material name used by the models in tools/art.
    static void MixPaints()
    {
        Surface("Walnut", "9A6A48", 0.9f, "Wood", 0.5f);
        Surface("Oak", "E0B88C", 0.85f, "Wood", 0.5f);
        Surface("Wall", "F1EEE7", 1f, "Plaster", 0.12f);
        Surface("Ceiling", "F5F3EE", 0.7f, "Plaster", 0.1f);
        Surface("WhitePaint", "F1EEE7", 0.55f);
        Surface("Tiles", "FFFFFF", 1f, "Tiles", 0.7f);
        Surface("Quartz", "FFFFFF", 1f, "Quartz");
        Surface("Cabinet", "24344D", 0.48f);
        Surface("Rug", "FFFFFF", 1f, "Rug", 1f);
        Surface("RugEdge", "2A1512", 0.05f);
        Surface("Fringe", "D9CBAC", 0.05f);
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
        MakeTransparent(Surface("AmberPlastic", "C96A12", 0.85f), 0.72f);
        MakeGlow(Surface("Bulb", "FFE2B0", 0.5f), 6f);

        // The rest of the house
        Surface("WallBed", "D2CFC6", 1f, "Plaster", 0.12f);
        Surface("WallCat", "E6CFC0", 1f, "Plaster", 0.12f);
        Surface("WallStudy", "51676A", 1f, "Plaster", 0.12f);
        Surface("PlayMat", "FFFFFF", 1f, "PlayMat", 0.5f);
        Surface("Cork", "FFFFFF", 1f, "Cork");
        Surface("GlobeMap", "FFFFFF", 1f, "GlobeMap");
        Surface("PrintBoss", "FFFFFF", 1f, "PrintBoss");
        Surface("PrintEmployee", "FFFFFF", 1f, "PrintEmployee");
        Surface("PrintCatstle", "FFFFFF", 1f, "PrintCatstle");
        MakeScreen(Surface("TvScreen", "FFFFFF", 1f, "TvScreen"), 1.3f);
        MakeScreen(Surface("WorkScreen", "FFFFFF", 1f, "WorkScreen"), 0.9f);
        MakeGlow(Surface("ClockGlow", "7FE0D0", 0.6f), 2.2f);
        Surface("Linen", "B9AE9C", 1f, "Fabric", 0.8f);
        Surface("Duvet", "E9E6DF", 1f, "Fabric", 0.4f);
        Surface("OfficeMesh", "2B2D31", 1f, "Fabric", 0.8f);
        Surface("Sisal", "C9A673", 1f, "Fabric", 1.4f);
        Surface("Rope", "CDAE7E", 1f, "Fabric", 1.2f);
        Surface("Wicker", "B88E5A", 1f, "Fabric", 1.6f);
        Surface("Towel", "DCE4E2", 0.5f, "Fabric", 1.2f);
        Surface("FeltPink", "D98A95", 0.5f, "Fabric", 0.6f);
        Surface("FeltTeal", "4E9C97", 0.5f, "Fabric", 0.6f);
        Surface("FeltYellow", "E2B040", 0.5f, "Fabric", 0.6f);
        Surface("Porcelain", "F5F4F0", 0.92f);
        Surface("Mirror", "E8ECEE", 0.99f, null, 0f, 1f);
        Surface("LampLinen", "F0E2C6", 0.2f);

        // New York
        Surface("Brick", "FFFFFF", 1f, "Brick", 0.9f);
        Surface("WallBath", "B9CBD0", 1f, "Plaster", 0.12f);
        Surface("HexFloor", "FFFFFF", 1f, "HexFloor", 0.5f);
        Surface("DoorPaint", "2E3B36", 0.5f);
        Surface("RustyBlack", "26211F", 0.25f, null, 0f, 0.3f);
        Surface("FacadeRed", "FFFFFF", 0.6f, "FacadeRed");
        Surface("FacadeTan", "FFFFFF", 0.6f, "FacadeTan");
        Surface("FacadeGlass", "FFFFFF", 0.8f, "FacadeGlass");
        Surface("SkylineMid", "8D9BB0", 0.1f);
        Surface("SkylineFar", "AEBBCB", 0.1f);
        Surface("Cornice", "8A8175", 0.1f);
        Surface("Asphalt", "3B3C3F", 0.1f);
        Surface("WaterTower", "7A5A40", 0.4f, "Wood", 0.5f);
        Surface("TaxiYellow", "F2B21B", 0.7f);
        Surface("CabinetWhite", "F1EEE6", 0.55f);
        Surface("SectionalFabric", "A9A59C", 1f, "Fabric", 0.9f);
        Surface("Plaid", "FFFFFF", 1f, "Plaid", 0.8f);
        Surface("Leather", "7A4526", 1f, "Leather", 0.8f);
        Surface("RadiatorPaint", "C9C6BD", 0.55f, null, 0f, 0.2f);
        Surface("FishFabric", "FFFFFF", 1f, "FishFabric");
        Surface("PaperBrown", "B98A58", 0.1f);
        Surface("Popcorn", "FBEFC6", 0.1f);
        Surface("PrintTransit", "FFFFFF", 1f, "PrintTransit");
        Surface("PrintSkyline", "FFFFFF", 1f, "PrintSkyline");
        Surface("PrintPizza", "FFFFFF", 1f, "PrintPizza");
        Surface("PrintDonuts", "FFFFFF", 1f, "PrintDonuts");
        MakeTransparent(Surface("WineGlass", "1D3A22", 0.94f), 0.88f);

        // The renovation
        Surface("Herringbone", "FFFFFF", 1f, "Herringbone", 0.6f);
        Surface("Terrazzo", "FFFFFF", 1f, "Terrazzo", 0.4f);
        Surface("Slate", "3B3D40", 0.45f);
        Surface("Charred", "3A2A20", 0.5f, "Wood", 0.8f);
        Surface("RugBerber", "FFFFFF", 1f, "RugBerber", 1f);
        Surface("RugAbstract", "FFFFFF", 1f, "RugAbstract", 1f);
        Surface("RugRunner", "FFFFFF", 1f, "RugRunner", 0.8f);
        Surface("PrintRestroom", "FFFFFF", 1f, "PrintRestroom");
        MakeScreen(Surface("Flames", "FFFFFF", 0.2f, "Flames"), 2.2f);
        MakeGlow(Surface("Ember", "FF5A1E", 0.1f), 1.6f);
        MakeGlow(Surface("Downlight", "FFEAC8", 0.4f), 2.6f);
        MakeTransparent(Surface("FrostedGlass", "EDF3F4", 0.35f), 0.82f);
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
    static GameObject Solid(string name, Transform parent, Vector3 position, Vector3 size)
    {
        GameObject o = new GameObject(name + " Collider");
        o.transform.SetParent(parent, false);
        o.transform.localPosition = position;
        o.AddComponent<BoxCollider>().size = size;
        o.isStatic = true;

        // Walls and furniture that is big enough to matter also go on the map.
        Vector3 across = o.transform.rotation * new Vector3(size.x, 0f, 0f), along = o.transform.rotation * new Vector3(0f, 0f, size.z), p = o.transform.position;
        float width = Mathf.Abs(across.x) + Mathf.Abs(along.x), depth = Mathf.Abs(across.z) + Mathf.Abs(along.z), bottom = p.y - size.y * 0.5f;
        if (name == "Floor" || name == "Ceiling" || bottom > 1.2f) return o;
        if (name != "Wall" && width * depth > 0.1f) mapFurniture.Add(new Vector4(p.x, p.z, width, depth));
        if (name == "Wall" && bottom < 0.1f) mapWalls.Add(new Vector4(p.x, p.z, width, depth));
        return o;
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
        c.farClipPlane = 450f;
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
        brain.chores = PlaceChores();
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
        PlaceHidingSpots();
        PlaceClimbSurfaces();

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
        missions.deskChore = desk;
        missions.bedChore = bed;
        hud.mapFloors = mapFloors.ToArray();
        hud.mapWalls = mapWalls.ToArray();
        hud.mapFurniture = mapFurniture.ToArray();
        hud.houseMin = owner.houseMin = HouseMin;
        hud.houseMax = owner.houseMax = HouseMax;
    }

    /// Film-like image settings. They live in their own assembly because they only compile when URP is installed.
    static void ApplyLook(GameObject cam)
    {
        System.Type look = System.Type.GetType("UrpLook, Scruffed.Urp.Editor");
        if (look != null) look.GetMethod("Apply").Invoke(null, new object[] { cam, Root + "/Materials/Look.asset" });
        else Debug.LogWarning("Scruffed: URP was not found, so image effects are off. Use the 3D (URP) template for the intended look.");
    }
}
