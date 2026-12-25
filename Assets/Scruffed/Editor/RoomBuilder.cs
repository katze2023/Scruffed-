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

        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        BuildLighting();
        BuildRoom();
        PlaceProps();
        BuildCat(new Vector3(0f, 0.03f, -1.6f));
        new GameObject("GameManager").AddComponent<GameManager>();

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

    static Material Paint(string name, float r, float g, float b, float smoothness = 0.15f)
    {
        Material m;
        if (materials.TryGetValue(name, out m)) return m;
        string path = Root + "/Materials/" + name + ".mat";
        Shader shader = Shader.Find(GraphicsSettings.currentRenderPipeline != null ? "Universal Render Pipeline/Lit" : "Standard");
        m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null)
        {
            m = new Material(shader);
            AssetDatabase.CreateAsset(m, path);
        }
        m.shader = shader;
        m.color = new Color(r, g, b);
        if (m.HasProperty("_Smoothness")) m.SetFloat("_Smoothness", smoothness);
        if (m.HasProperty("_Glossiness")) m.SetFloat("_Glossiness", smoothness);
        EditorUtility.SetDirty(m);
        materials[name] = m;
        return m;
    }

    static GameObject Shape(PrimitiveType type, string name, Transform parent, Vector3 position, Vector3 size, Material m, bool collides)
    {
        GameObject o = GameObject.CreatePrimitive(type);
        o.name = name;
        o.transform.SetParent(parent, false);
        o.transform.localPosition = position;
        // Unity's cylinder is 2 units tall, so halve the height to let callers pass real-world sizes.
        o.transform.localScale = type == PrimitiveType.Cylinder ? new Vector3(size.x, size.y * 0.5f, size.z) : size;
        o.GetComponent<Renderer>().sharedMaterial = m;
        if (!collides) Object.DestroyImmediate(o.GetComponent<Collider>());
        return o;
    }

    static GameObject Box(string name, Transform parent, Vector3 position, Vector3 size, Material m)
    {
        GameObject o = Shape(PrimitiveType.Cube, name, parent, position, size, m, true);
        o.isStatic = true;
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

    static void BuildLighting()
    {
        Light sun = new GameObject("Sun").AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.intensity = 1.1f;
        sun.color = new Color(1f, 0.95f, 0.86f);
        sun.shadows = LightShadows.Soft;
        sun.transform.rotation = Quaternion.Euler(58f, -35f, 0f);
        RenderSettings.ambientMode = AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(0.52f, 0.53f, 0.58f);
    }

    static void BuildRoom()
    {
        Material floor = Paint("Parquet", 0.62f, 0.44f, 0.29f, 0.3f);
        Material wall = Paint("Wall", 0.86f, 0.82f, 0.74f);
        Material wood = Paint("Wood", 0.45f, 0.29f, 0.17f, 0.25f);
        Material sofa = Paint("Sofa", 0.24f, 0.42f, 0.46f);
        Material cabinet = Paint("Cabinet", 0.36f, 0.48f, 0.60f);
        Material marble = Paint("Countertop", 0.88f, 0.88f, 0.86f, 0.5f);
        Material rug = Paint("Rug", 0.70f, 0.30f, 0.26f, 0.02f);

        // 9 x 7 metres, no ceiling.
        Transform room = Group("Room", Vector3.zero);
        Box("Floor", room, new Vector3(0f, -0.1f, 0f), new Vector3(9.4f, 0.2f, 7.4f), floor);
        Box("Wall Back", room, new Vector3(0f, 1.4f, 3.6f), new Vector3(9.4f, 2.8f, 0.2f), wall);
        Box("Wall Front", room, new Vector3(0f, 1.4f, -3.6f), new Vector3(9.4f, 2.8f, 0.2f), wall);
        Box("Wall Right", room, new Vector3(4.6f, 1.4f, 0f), new Vector3(0.2f, 2.8f, 7f), wall);
        Box("Wall Left", room, new Vector3(-4.6f, 1.4f, 0f), new Vector3(0.2f, 2.8f, 7f), wall);
        Shape(PrimitiveType.Cube, "Rug", room, new Vector3(-2.2f, 0.005f, 0.2f), new Vector3(2.6f, 0.01f, 2.2f), rug, false);

        // Kitchen counter and the shelf above it
        Transform kitchen = Group("Kitchen", new Vector3(2.4f, 0f, 3.18f));
        Box("Cabinet", kitchen, new Vector3(0f, 0.43f, 0f), new Vector3(3.6f, 0.86f, 0.6f), cabinet);
        Box("Countertop", kitchen, new Vector3(0f, 0.88f, -0.02f), new Vector3(3.7f, 0.04f, 0.64f), marble);
        Box("Shelf", kitchen, new Vector3(0f, 1.6f, 0.15f), new Vector3(2.4f, 0.04f, 0.3f), wood);

        // Dining table and chairs
        Transform table = Group("Table", new Vector3(1.9f, 0f, 0.2f));
        Box("Top", table, new Vector3(0f, 0.7f, 0f), new Vector3(1.7f, 0.05f, 0.95f), wood);
        for (int i = 0; i < 4; i++)
            Box("Leg", table, new Vector3(i % 2 == 0 ? -0.77f : 0.77f, 0.3375f, i < 2 ? -0.4f : 0.4f), new Vector3(0.07f, 0.675f, 0.07f), wood);
        BuildChair(new Vector3(1.5f, 0f, -0.75f), 180f, wood);
        BuildChair(new Vector3(2.4f, 0f, 1.15f), 0f, wood);

        // Sofa: back against the wall, facing the room
        Transform k = Group("Sofa", new Vector3(-3.95f, 0f, 0.2f), 90f);
        Box("Seat", k, new Vector3(0f, 0.27f, 0f), new Vector3(2.1f, 0.3f, 0.85f), sofa);
        Box("Backrest", k, new Vector3(0f, 0.62f, -0.34f), new Vector3(2.1f, 0.4f, 0.17f), sofa);
        Box("Arm Right", k, new Vector3(0.97f, 0.5f, 0.08f), new Vector3(0.16f, 0.16f, 0.67f), sofa);
        Box("Arm Left", k, new Vector3(-0.97f, 0.5f, 0.08f), new Vector3(0.16f, 0.16f, 0.67f), sofa);
        for (int i = 0; i < 4; i++)
            Box("Leg", k, new Vector3(i % 2 == 0 ? -0.95f : 0.95f, 0.06f, i < 2 ? -0.35f : 0.35f), new Vector3(0.07f, 0.12f, 0.07f), wood);

        Transform s = Group("Coffee Table", new Vector3(-2.2f, 0f, 0.2f));
        Box("Top", s, new Vector3(0f, 0.45f, 0f), new Vector3(0.6f, 0.04f, 1.1f), wood);
        for (int i = 0; i < 4; i++)
            Box("Leg", s, new Vector3(i % 2 == 0 ? -0.25f : 0.25f, 0.215f, i < 2 ? -0.48f : 0.48f), new Vector3(0.05f, 0.43f, 0.05f), wood);

        // Bookshelf: the cat can climb it shelf by shelf
        Transform bookshelf = Group("Bookshelf", new Vector3(-2.4f, 0f, 3.3f));
        Box("Side Right", bookshelf, new Vector3(0.78f, 0.8f, 0f), new Vector3(0.04f, 1.6f, 0.34f), wood);
        Box("Side Left", bookshelf, new Vector3(-0.78f, 0.8f, 0f), new Vector3(0.04f, 1.6f, 0.34f), wood);
        for (int i = 0; i < 3; i++)
            Box("Shelf", bookshelf, new Vector3(0f, 0.1f + i * 0.74f, 0f), new Vector3(1.52f, 0.04f, 0.34f), wood);
    }

    static void BuildChair(Vector3 position, float angle, Material m)
    {
        Transform s = Group("Chair", position, angle);
        Box("Seat", s, new Vector3(0f, 0.46f, 0f), new Vector3(0.42f, 0.04f, 0.42f), m);
        Box("Backrest", s, new Vector3(0f, 0.72f, 0.19f), new Vector3(0.42f, 0.48f, 0.04f), m);
        for (int i = 0; i < 4; i++)
            Box("Leg", s, new Vector3(i % 2 == 0 ? -0.18f : 0.18f, 0.22f, i < 2 ? -0.18f : 0.18f), new Vector3(0.04f, 0.44f, 0.04f), m);
    }

    // ---------- Things to knock over ----------

    /// "basePoint" is where the bottom of the prop touches the surface.
    static void Prop(PrimitiveType type, string name, Vector3 basePoint, Vector3 size, Material m, float mass, int points, bool breakable)
    {
        GameObject o = Shape(type, name, null, basePoint + Vector3.up * (size.y * 0.5f + 0.003f), size, m, true);
        if (type == PrimitiveType.Cylinder)
        {
            // The default cylinder has a round-bottomed collider and will not stand up, so swap it for a box.
            Object.DestroyImmediate(o.GetComponent<Collider>());
            o.AddComponent<BoxCollider>().size = new Vector3(0.85f, 2f, 0.85f);
        }
        Rigidbody rb = o.AddComponent<Rigidbody>();
        rb.mass = mass;
        rb.interpolation = RigidbodyInterpolation.Interpolate;
        rb.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
        Toppleable d = o.AddComponent<Toppleable>();
        d.displayName = name;
        d.points = points;
        d.breakable = breakable;
    }

    static void PlaceProps()
    {
        Material glass = Paint("Glass", 0.62f, 0.84f, 0.92f, 0.9f);
        Material ceramic = Paint("Ceramic", 0.93f, 0.92f, 0.88f, 0.7f);
        Material blue = Paint("Vase", 0.18f, 0.35f, 0.70f, 0.8f);
        Material red = Paint("Red", 0.80f, 0.20f, 0.18f, 0.4f);
        Material yellow = Paint("Yellow", 0.93f, 0.73f, 0.22f, 0.3f);
        Material green = Paint("Green", 0.25f, 0.55f, 0.32f, 0.2f);
        Material black = Paint("Black", 0.10f, 0.10f, 0.12f, 0.5f);
        Material cardboard = Paint("Cardboard", 0.74f, 0.56f, 0.36f, 0.02f);
        PrimitiveType cylinder = PrimitiveType.Cylinder, box = PrimitiveType.Cube;

        // Dining table (top at 0.725 m)
        Prop(cylinder, "Glass", new Vector3(1.3f, 0.725f, -0.05f), new Vector3(0.08f, 0.13f, 0.08f), glass, 0.2f, 10, true);
        Prop(cylinder, "Glass", new Vector3(1.6f, 0.725f, 0.5f), new Vector3(0.08f, 0.13f, 0.08f), glass, 0.2f, 10, true);
        Prop(cylinder, "Glass", new Vector3(2.5f, 0.725f, 0.45f), new Vector3(0.08f, 0.13f, 0.08f), glass, 0.2f, 10, true);
        Prop(cylinder, "Water jug", new Vector3(2.0f, 0.725f, 0.2f), new Vector3(0.13f, 0.26f, 0.13f), glass, 0.6f, 20, true);
        Prop(box, "Salt shaker", new Vector3(2.25f, 0.725f, 0.0f), new Vector3(0.05f, 0.1f, 0.05f), ceramic, 0.12f, 10, false);

        // Counter (top at 0.90 m) and wall shelf (top at 1.62 m)
        Prop(cylinder, "Coffee mug", new Vector3(1.0f, 0.9f, 3.0f), new Vector3(0.09f, 0.1f, 0.09f), red, 0.3f, 10, true);
        Prop(cylinder, "Cookie jar", new Vector3(1.6f, 0.9f, 3.1f), new Vector3(0.12f, 0.2f, 0.12f), yellow, 0.5f, 15, true);
        Prop(box, "Cereal box", new Vector3(2.2f, 0.9f, 3.15f), new Vector3(0.2f, 0.3f, 0.07f), yellow, 0.35f, 10, false);
        Prop(cylinder, "Pill bottle", new Vector3(2.8f, 0.9f, 3.0f), new Vector3(0.06f, 0.12f, 0.06f), red, 0.15f, 25, false);
        Prop(box, "Toaster", new Vector3(3.5f, 0.9f, 3.1f), new Vector3(0.28f, 0.2f, 0.17f), black, 1.6f, 25, false);
        Prop(cylinder, "Grandma's vase", new Vector3(2.4f, 1.62f, 3.3f), new Vector3(0.14f, 0.32f, 0.14f), blue, 0.7f, 50, true);
        Prop(cylinder, "Stack of plates", new Vector3(3.1f, 1.62f, 3.3f), new Vector3(0.2f, 0.14f, 0.2f), ceramic, 0.9f, 40, true);

        // Coffee table (top at 0.47 m)
        Prop(box, "TV remote", new Vector3(-2.2f, 0.47f, 0.0f), new Vector3(0.05f, 0.025f, 0.17f), black, 0.12f, 10, false);
        Prop(cylinder, "Tea glass", new Vector3(-2.1f, 0.47f, 0.5f), new Vector3(0.07f, 0.11f, 0.07f), red, 0.18f, 10, true);

        // Bookshelf (shelf tops at 0.12, 0.86 and 1.60 m)
        Material[] colors = { red, green, yellow, blue };
        for (int i = 0; i < 4; i++)
            Prop(box, "Book", new Vector3(-2.9f + i * 0.07f, 0.86f, 3.28f), new Vector3(0.045f, 0.26f, 0.18f), colors[i], 0.4f, 5, false);
        Prop(cylinder, "Potted plant", new Vector3(-2.0f, 0.86f, 3.28f), new Vector3(0.16f, 0.2f, 0.16f), green, 0.8f, 20, true);
        Prop(cylinder, "First place trophy", new Vector3(-2.4f, 1.6f, 3.28f), new Vector3(0.12f, 0.28f, 0.12f), yellow, 0.6f, 30, false);

        // Delivery boxes in the corner
        Prop(box, "Delivery box", new Vector3(3.8f, 0f, -2.7f), new Vector3(0.5f, 0.4f, 0.5f), cardboard, 1.5f, 10, false);
        Prop(box, "Delivery box", new Vector3(3.8f, 0.405f, -2.7f), new Vector3(0.38f, 0.3f, 0.38f), cardboard, 0.9f, 10, false);
        Prop(box, "Delivery box", new Vector3(3.8f, 0.71f, -2.7f), new Vector3(0.25f, 0.22f, 0.25f), cardboard, 0.5f, 10, false);
    }

    // ---------- Cat ----------

    static Transform Pivot(string name, Transform parent, Vector3 position)
    {
        Transform t = new GameObject(name).transform;
        t.SetParent(parent, false);
        t.localPosition = position;
        return t;
    }

    static void BuildCat(Vector3 position)
    {
        Material white = Paint("CatWhite", 0.95f, 0.94f, 0.91f, 0.05f);
        Material black = Paint("CatBlack", 0.09f, 0.09f, 0.10f, 0.1f);
        Material pink = Paint("CatPink", 0.92f, 0.60f, 0.60f, 0.2f);
        Material eye = Paint("CatEye", 0.55f, 0.75f, 0.30f, 0.9f);
        PrimitiveType sphere = PrimitiveType.Sphere, cube = PrimitiveType.Cube;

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
        CatController k = cat.AddComponent<CatController>();

        Transform g = Pivot("Visual", cat.transform, new Vector3(0f, -0.015f, 0f));
        k.visual = g;

        // Chubby body with black patches
        Shape(sphere, "Body", g, new Vector3(0f, 0.21f, -0.02f), new Vector3(0.25f, 0.23f, 0.42f), white, false);
        Shape(sphere, "Patch", g, new Vector3(0.05f, 0.265f, -0.1f), new Vector3(0.17f, 0.14f, 0.2f), black, false);
        Shape(sphere, "Patch", g, new Vector3(-0.07f, 0.245f, 0.03f), new Vector3(0.12f, 0.13f, 0.14f), black, false);

        // Head
        Transform head = Pivot("Head", g, new Vector3(0f, 0.28f, 0.17f));
        k.head = head;
        Shape(sphere, "Face", head, new Vector3(0f, 0.03f, 0.05f), new Vector3(0.2f, 0.18f, 0.18f), white, false);
        Shape(sphere, "Nose", head, new Vector3(0f, 0.015f, 0.138f), new Vector3(0.026f, 0.018f, 0.02f), pink, false);
        for (int i = -1; i <= 1; i += 2)
        {
            Shape(sphere, "Mask", head, new Vector3(0.052f * i, 0.06f, 0.055f), new Vector3(0.1f, 0.13f, 0.15f), black, false);
            Shape(sphere, "Eye", head, new Vector3(0.045f * i, 0.045f, 0.122f), new Vector3(0.036f, 0.036f, 0.026f), eye, false);
            Shape(sphere, "Pupil", head, new Vector3(0.045f * i, 0.045f, 0.134f), new Vector3(0.012f, 0.028f, 0.01f), black, false);
            Shape(sphere, "Cheek", head, new Vector3(0.028f * i, 0.0f, 0.12f), new Vector3(0.062f, 0.05f, 0.05f), white, false);
            GameObject ear = Shape(cube, "Ear", head, new Vector3(0.06f * i, 0.115f, 0.04f), new Vector3(0.055f, 0.055f, 0.022f), black, false);
            ear.transform.localRotation = Quaternion.Euler(0f, 0f, 45f);
        }

        // Legs: 0 front right, 1 front left, 2 back right, 3 back left
        k.legs = new Transform[4];
        for (int i = 0; i < 4; i++)
        {
            float x = i % 2 == 0 ? 0.07f : -0.07f;
            Transform b = Pivot("Leg", g, new Vector3(x, 0.15f, i < 2 ? 0.1f : -0.14f));
            Shape(PrimitiveType.Cylinder, "Limb", b, new Vector3(0f, -0.065f, 0f), new Vector3(0.055f, 0.13f, 0.055f), white, false);
            Shape(sphere, "Paw", b, new Vector3(0f, -0.128f, 0.012f), new Vector3(0.07f, 0.045f, 0.085f), white, false);
            k.legs[i] = b;
        }

        // Tail: a chain of three joints
        k.tail = new Transform[3];
        Transform previous = g;
        for (int i = 0; i < 3; i++)
        {
            Transform e = Pivot("Tail", previous, i == 0 ? new Vector3(0f, 0.25f, -0.2f) : new Vector3(0f, 0f, -0.1f));
            e.localRotation = Quaternion.Euler(i == 0 ? 35f : 18f, 0f, 0f);
            Shape(sphere, "Segment", e, new Vector3(0f, 0f, -0.05f), new Vector3(0.05f, 0.05f, 0.14f), black, false);
            k.tail[i] = e;
            previous = e;
        }

        // Camera
        GameObject cam = new GameObject("Main Camera");
        cam.tag = "MainCamera";
        Camera c = cam.AddComponent<Camera>();
        c.nearClipPlane = 0.03f;
        c.farClipPlane = 60f;
        c.fieldOfView = 62f;
        c.clearFlags = CameraClearFlags.SolidColor;
        c.backgroundColor = new Color(0.66f, 0.80f, 0.90f);
        cam.AddComponent<AudioListener>();
        cam.transform.position = position + new Vector3(0f, 0.95f, -1.7f);
        cam.transform.rotation = Quaternion.Euler(18f, 0f, 0f);
        cam.AddComponent<CatCamera>().target = cat.transform;
        k.cameraTransform = cam.transform;
    }
}
