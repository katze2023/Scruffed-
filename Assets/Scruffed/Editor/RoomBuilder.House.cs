using System.Collections.Generic;
using System.Globalization;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

/// The floor plan: where everything stands. Walls and collision boxes come from Assets/Scruffed/Data,
/// which tools/art/make_house.py writes together with the models. The plan is drawn at the top of that script.
public static partial class RoomBuilder
{
    const float CeilingHeight = 3f;
    static Chore desk, bed;
    static Dictionary<string, List<Vector3[]>> boxes;

    // ---------- Data files ----------

    static Vector3 ParseVector(string text)
    {
        string[] n = text.Split(' ');
        return new Vector3(float.Parse(n[0], CultureInfo.InvariantCulture), float.Parse(n[1], CultureInfo.InvariantCulture), float.Parse(n[2], CultureInfo.InvariantCulture));
    }

    static string[] ReadLines(string file)
    {
        TextAsset text = AssetDatabase.LoadAssetAtPath<TextAsset>(Root + "/Data/" + file);
        if (text != null) return text.text.Split(new[] { '\n', '\r' }, System.StringSplitOptions.RemoveEmptyEntries);
        Debug.LogError("Scruffed: missing " + file + ". Import the whole Assets/Scruffed folder.");
        return new string[0];
    }

    /// A model together with its collision boxes.
    static Transform Furnish(string model, Transform parent, float x, float y, float z, float angle = 0f)
    {
        if (boxes == null)
        {
            boxes = new Dictionary<string, List<Vector3[]>>();
            foreach (string line in ReadLines("Colliders.txt"))
            {
                string[] part = line.Split('|');
                if (!boxes.ContainsKey(part[0])) boxes[part[0]] = new List<Vector3[]>();
                boxes[part[0]].Add(new[] { ParseVector(part[1]), ParseVector(part[2]) });
            }
        }
        Transform t = Model(model, parent, new Vector3(x, y, z), angle).transform;
        List<Vector3[]> list;
        if (boxes.TryGetValue(model, out list))
            foreach (Vector3[] b in list) Solid(model, t, b[0], b[1]);
        return t;
    }

    // ---------- Light ----------

    static void BuildLighting()
    {
        // Late afternoon sun through the balcony door
        Light sun = AddLight("Sun", LightType.Directional, new Vector3(9f, 6f, -2f), "FFE3BC", 2.6f, 10f, LightShadows.Soft);
        sun.transform.rotation = Quaternion.Euler(34f, -66f, 0f);
        sun.shadowStrength = 1f;
        RenderSettings.sun = sun;

        // Daylight spilling in through each window
        AddLight("Balcony Fill", LightType.Point, new Vector3(5.6f, 1.6f, -0.1f), "D6E6FF", 2.4f, 7f, LightShadows.None);
        AddLight("Window Fill", LightType.Point, new Vector3(-0.75f, 1.7f, 2.8f), "D6E6FF", 1.6f, 5.5f, LightShadows.None);
        AddLight("Reading Window Fill", LightType.Point, new Vector3(-4.5f, 1.7f, 2.8f), "D6E6FF", 1.6f, 5.5f, LightShadows.None);
        AddLight("Bedroom Window Fill", LightType.Point, new Vector3(-4.4f, 1.6f, -8.8f), "D6E6FF", 1.7f, 5f, LightShadows.None);
        AddLight("Cat Room Window Fill", LightType.Point, new Vector3(-0.6f, 1.6f, -8.8f), "D6E6FF", 1.7f, 5f, LightShadows.None);
        AddLight("Study Window Fill", LightType.Point, new Vector3(2.8f, 1.7f, -8.7f), "D6E6FF", 1.6f, 5f, LightShadows.None);
        AddLight("Floor Bounce", LightType.Point, new Vector3(4.6f, 0.35f, -0.4f), "FFC892", 0.9f, 5f, LightShadows.None);
        AddLight("Fan Light", LightType.Point, new Vector3(-4.1f, 2.4f, 0.3f), "FFD9A8", 1.5f, 6f, LightShadows.Soft);
        AddLight("Television Glow", LightType.Point, new Vector3(-5.6f, 1.0f, 0.2f), "8FC4FF", 0.7f, 3.5f, LightShadows.None);

        // Lamps
        AddLight("Table Light", LightType.Point, new Vector3(3.9f, 1.78f, -1.55f), "FFCF91", 1.6f, 4.5f, LightShadows.Soft);
        AddLight("Island Light", LightType.Point, new Vector3(3.7f, 1.9f, 1.1f), "FFCF91", 1.5f, 4.5f, LightShadows.None);
        AddLight("Hall Light", LightType.Point, new Vector3(-3.2f, 2.1f, -4.3f), "FFD9A8", 1.3f, 5f, LightShadows.None);
        AddLight("Hall Light 2", LightType.Point, new Vector3(2.6f, 2.1f, -4.3f), "FFD9A8", 1.3f, 5f, LightShadows.None);
        AddLight("Bedroom Light", LightType.Point, new Vector3(-4.3f, 2.05f, -7.1f), "FFD2A0", 1.5f, 5f, LightShadows.Soft);
        AddLight("Cat Room Light", LightType.Point, new Vector3(-0.6f, 2.05f, -7.0f), "FFDDB4", 1.7f, 5f, LightShadows.Soft);
        AddLight("Study Light", LightType.Point, new Vector3(2.8f, 2.05f, -7.0f), "FFD9AE", 1.5f, 5f, LightShadows.Soft);
        AddLight("Bathroom Light", LightType.Point, new Vector3(5.5f, 2.1f, -7.0f), "FFF0DC", 1.6f, 4.5f, LightShadows.None);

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

        // Each room gets its own reflections for glass, metal, mirrors and floors
        AddProbe("Living Room", new Vector3(0f, 1.4f, 0f), new Vector3(13.2f, 3.1f, 7.1f), 256);
        AddProbe("Hall", new Vector3(0f, 1.4f, -4.31f), new Vector3(13.2f, 3f, 1.45f), 128);
        AddProbe("Bedroom", new Vector3(-4.55f, 1.4f, -7.26f), new Vector3(4f, 3f, 4.35f), 128);
        AddProbe("Cat Room", new Vector3(-0.68f, 1.4f, -7.26f), new Vector3(3.7f, 3f, 4.35f), 128);
        AddProbe("Study", new Vector3(2.79f, 1.4f, -7.26f), new Vector3(3.2f, 3f, 4.35f), 128);
        AddProbe("Bathroom", new Vector3(5.48f, 1.4f, -7.26f), new Vector3(2.15f, 3f, 4.35f), 128);
    }

    static void AddProbe(string room, Vector3 center, Vector3 size, int resolution)
    {
        ReflectionProbe probe = new GameObject(room + " Reflections").AddComponent<ReflectionProbe>();
        probe.transform.position = center;
        probe.size = size;
        probe.boxProjection = true;
        probe.resolution = resolution;
        probe.mode = ReflectionProbeMode.Realtime;
        probe.refreshMode = ReflectionProbeRefreshMode.OnAwake;
    }

    // ---------- Rooms ----------

    static void BuildHouse()
    {
        boxes = null;
        Transform shell = Group("House", Vector3.zero);
        Model("House", shell, Vector3.zero);
        Model("WindowPanes", shell, Vector3.zero);
        Model("FireEscape", shell, Vector3.zero);
        foreach (Renderer r in Model("City", shell, Vector3.zero).GetComponentsInChildren<Renderer>()) r.shadowCastingMode = ShadowCastingMode.Off;
        GameObject street = new GameObject("City Ambience");
        street.AddComponent<AudioSource>().playOnAwake = false;
        street.AddComponent<CityAmbience>();
        Solid("Floor", shell, new Vector3(0f, -0.1f, -2.95f), new Vector3(13.4f, 0.2f, 13.3f));
        Solid("Ceiling", shell, new Vector3(0f, CeilingHeight + 0.1f, -2.95f), new Vector3(13.4f, 0.2f, 13.3f));
        foreach (string line in ReadLines("Walls.txt"))
        {
            string[] part = line.Split('|');
            Solid("Wall", shell, ParseVector(part[0]), ParseVector(part[1]));
        }
        Furnish("DoorLeaf", shell, -2.83f, 0f, -5.13f);
        Furnish("DoorLeaf", shell, 0.82f, 0f, -5.13f);
        Furnish("DoorLeaf", shell, 4.12f, 0f, -5.13f);
        Furnish("DoorLeaf", shell, 4.73f, 0f, -5.13f);

        BuildLivingRoom();
        BuildKitchen();
        BuildHall();
        BuildBedroom();
        BuildCatRoom();
        BuildStudy();
        BuildBathroom();
    }

    /// "sides" says which curtains hang there: -1 left, 1 right, 0 both.
    static void Curtains(Transform parent, float x, float z, float spread, float angle, float height, int sides = 0)
    {
        Quaternion turn = Quaternion.Euler(0f, angle, 0f);
        Vector3 middle = new Vector3(x, 0f, z), side = turn * new Vector3(spread, 0f, 0f);
        Model("CurtainRail", parent, middle + Vector3.up * height, angle).transform.localScale = new Vector3((spread + 0.3f) / 1.3f, 1f, 1f);
        Vector3 size = new Vector3(1f, (height - 0.02f) / 2.4f, 1f);
        if (sides <= 0) Model("Curtain", parent, middle - side + Vector3.up * 0.01f, angle).transform.localScale = size;
        if (sides >= 0) Model("Curtain", parent, middle + side + Vector3.up * 0.01f, angle + 180f).transform.localScale = size;
    }

    static void Lamp(Transform parent, float x, float z, float size)
    {
        Model("PendantLamp", parent, new Vector3(x, CeilingHeight, z)).transform.localScale = Vector3.one * size;
        Solid("Lamp", parent, new Vector3(x, CeilingHeight - 0.9f * size, z), new Vector3(0.32f, 0.2f, 0.32f) * size);
    }

    static void BuildLivingRoom()
    {
        Transform room = Group("Living Room", Vector3.zero);
        // Loft windows with a radiator underneath, curtains only on the outer sides
        Curtains(room, -4.5f, 3.4f, 1.12f, 0f, 2.8f, -1);
        Curtains(room, -0.75f, 3.4f, 1.07f, 0f, 2.8f, 1);
        Curtains(room, 6.4f, -0.1f, 1.72f, 90f, 2.8f);
        Furnish("Radiator", room, -4.5f, 0f, 3.39f);
        Furnish("Radiator", room, -0.75f, 0f, 3.39f);

        // Everything faces the television, which hangs out by the brick wall
        Model("Rug", room, new Vector3(-4.55f, 0f, 0.35f)).transform.localScale = new Vector3(1.15f, 1f, 1.2f);
        Furnish("TvUnit", room, -6.28f, 0f, 0.2f, -90f);
        Furnish("Sectional", room, -2.75f, 0f, 0.2f, -90f);
        Furnish("TrunkTable", room, -4.4f, 0f, 0.35f);
        Furnish("Recliner", room, -4.75f, 0f, 2.35f, 200f);
        Furnish("SideTable", room, -2.75f, 0f, 1.86f);
        BuildBookshelf(new Vector3(-2.62f, 0f, 3.3f), 0f);
        Model("FrameSkyline", room, new Vector3(-6.47f, 2.05f, 0.2f), -90f);
        Model("FrameTransit", room, new Vector3(-3.6f, 1.62f, -3.482f), 180f);
        Model("FrameWanted", room, new Vector3(-2.65f, 1.62f, -3.484f), 180f);
        Model("CeilingFan", room, new Vector3(-4.1f, CeilingHeight, 0.3f));
        Model("FanBlades", room, new Vector3(-4.1f, CeilingHeight - 0.285f, 0.3f)).AddComponent<Spin>();

        // Dining table by the big window
        Transform table = Group("Dining Table", new Vector3(3.9f, 0f, -1.55f));
        Model("DiningTable", table, Vector3.zero);
        Solid("Top", table, new Vector3(0f, 0.7f, 0f), new Vector3(1.7f, 0.05f, 0.95f));
        for (int i = 0; i < 4; i++)
            Solid("Leg", table, new Vector3(i % 2 == 0 ? -0.77f : 0.77f, 0.3375f, i < 2 ? -0.4f : 0.4f), new Vector3(0.07f, 0.675f, 0.07f));
        Lamp(room, 3.9f, -1.55f, 1.15f);
        BuildChair(new Vector3(3.5f, 0f, -2.5f), 172f);
        BuildChair(new Vector3(4.4f, 0f, -2.5f), 187f);
        BuildChair(new Vector3(3.45f, 0f, -0.6f), 7f);
        BuildChair(new Vector3(4.4f, 0f, -0.6f), -5f);
    }

    /// The cat can climb it shelf by shelf. The back is on the +z side.
    static void BuildBookshelf(Vector3 position, float angle)
    {
        Transform shelf = Group("Bookshelf", position, angle);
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

    static void BuildKitchen()
    {
        Transform room = Group("Kitchen", Vector3.zero);
        Furnish("AmericanKitchen", room, 3.35f, 0f, 3.18f);
        Furnish("Refrigerator", room, 6.0f, 0f, 3.13f);

        // The breakfast bar opens the kitchen to the living room
        Furnish("Island", room, 3.7f, 0f, 1.15f);
        Furnish("Stool", room, 2.9f, 0f, 0.42f);
        Furnish("Stool", room, 3.7f, 0f, 0.42f);
        Furnish("Stool", room, 4.5f, 0f, 0.42f);
        Lamp(room, 3.15f, 1.1f, 1f);
        Lamp(room, 4.25f, 1.1f, 1f);
    }

    static void BuildHall()
    {
        Transform room = Group("Hall", Vector3.zero);
        Furnish("Console", room, -3.2f, 0f, -3.79f);
        Model("MirrorWide", room, new Vector3(-3.2f, 1.5f, -3.64f));
        Model("CoatRack", room, new Vector3(-5.3f, 0f, -3.625f));
        Furnish("ShoeRack", room, -5.3f, 0f, -3.77f);
        Model("Rug", room, new Vector3(0f, 0f, -4.35f)).transform.localScale = new Vector3(1.15f, 1f, 0.42f);
        Furnish("UmbrellaStand", room, -5.55f, 0f, -4.8f);
        Lamp(room, -3.2f, -4.3f, 0.65f);
        Lamp(room, 2.6f, -4.3f, 0.65f);
    }

    static void BuildBedroom()
    {
        Transform room = Group("Bedroom", Vector3.zero);
        Furnish("Bed", room, -5.38f, 0f, -7.4f, -90f);
        Furnish("Nightstand", room, -6.29f, 0f, -6.2f, -90f);
        Furnish("Nightstand", room, -6.29f, 0f, -8.6f, -90f);
        Furnish("Closet", room, -2.91f, 0f, -7.08f, 90f);
        Furnish("Dresser", room, -4.4f, 0f, -9.17f, 180f);
        Model("MirrorTall", room, new Vector3(-5.2f, 0.95f, -5.14f));
        Curtains(room, -4.4f, -9.28f, 1.06f, 180f, 2.68f);
        Furnish("WindowUnit", room, -4.85f, 0.9f, -9.42f, 180f);
        Model("Rug", room, new Vector3(-4.6f, 0f, -7.4f), 90f).transform.localScale = new Vector3(1.05f, 1f, 0.85f);
        Lamp(room, -4.3f, -7.1f, 0.6f);
    }

    static void BuildCatRoom()
    {
        Transform room = Group("Cat Room", Vector3.zero);
        Furnish("ClimbingWall", room, -2.46f, 0f, -6.9f, -90f);
        Furnish("CatTree", room, 0.66f, 0f, -8.97f);
        Furnish("WindowPerch", room, -0.75f, 0.77f, -9.2f, 180f);
        Furnish("Catstle", room, -0.95f, 0f, -8.68f, 180f);
        Furnish("CatTunnel", room, -0.7f, 0f, -7.05f, 35f);
        Furnish("LitterBox", room, -2.18f, 0f, -9.08f, 180f);
        Furnish("ScratchPost", room, 0.8f, 0f, -7.85f);
        Furnish("CatBowls", room, -0.7f, 0f, -5.36f);
        Model("PosterBoss", room, new Vector3(-1.5f, 1.5f, -5.14f));
        Lamp(room, -0.6f, -7f, 0.6f);
    }

    static void BuildStudy()
    {
        Transform room = Group("Study", Vector3.zero);
        Furnish("Desk", room, 2.75f, 0f, -9.02f, 180f);
        Furnish("OfficeChair", room, 2.85f, 0f, -8.3f, 180f);
        Furnish("FilingCabinet", room, 4.08f, 0f, -9.1f, 180f);
        Model("Corkboard", room, new Vector3(4.325f, 1.5f, -7.9f), 90f);
        BuildBookshelf(new Vector3(1.42f, 0f, -5.95f), -90f);
        Model("FrameHills", room, new Vector3(2.45f, 1.6f, -5.14f));
        Model("Rug", room, new Vector3(2.8f, 0f, -7.1f)).transform.localScale = new Vector3(0.75f, 1f, 0.75f);
        Lamp(room, 2.8f, -7f, 0.6f);
    }

    static void BuildBathroom()
    {
        Transform room = Group("Bathroom", Vector3.zero);
        Furnish("Bathtub", room, 5.55f, 0f, -8.97f);
        Model("ShowerCurtain", room, new Vector3(5.5f, 0f, -8.53f));
        Model("ShowerHead", room, new Vector3(6.488f, 1.98f, -8.97f), 90f);
        Furnish("Toilet", room, 6.15f, 0f, -6.75f, 90f);
        Furnish("Vanity", room, 4.72f, 0f, -7.6f, -90f);
        Furnish("MedicineCabinet", room, 4.56f, 1.55f, -7.6f, -90f);
        Furnish("LaundryStack", room, 6.15f, 0f, -5.6f, 90f);
        Model("BathMat", room, new Vector3(5.5f, 0f, -8.2f));
        Model("TowelRail", room, new Vector3(6.48f, 0.98f, -7.6f), 90f);
        Lamp(room, 5.5f, -7f, 0.55f);
    }

    // ---------- Things to knock over ----------

    /// "basePoint" is where the bottom of the prop touches the surface. "size" is its collider.
    static Toppleable Prop(string model, string label, Vector3 basePoint, Vector3 size, float mass, int points, bool breakable, float angle = 0f)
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
        return t;
    }

    static void PlaceProps()
    {
        Vector3 glass = new Vector3(0.068f, 0.13f, 0.068f), mug = new Vector3(0.082f, 0.1f, 0.082f), frame = new Vector3(0.15f, 0.2f, 0.07f);
        Vector3 lamp = new Vector3(0.18f, 0.335f, 0.18f), book = new Vector3(0.045f, 0.26f, 0.18f);

        // Dining table (top at 0.725 m)
        Prop("Glass", "Glass", new Vector3(3.3f, 0.725f, -1.8f), glass, 0.2f, 10, true);
        Prop("Glass", "Glass", new Vector3(3.6f, 0.725f, -1.25f), glass, 0.2f, 10, true);
        Prop("Glass", "Glass", new Vector3(4.5f, 0.725f, -1.3f), glass, 0.2f, 10, true);
        Prop("WaterJug", "Water jug", new Vector3(4f, 0.725f, -1.55f), new Vector3(0.11f, 0.26f, 0.11f), 0.6f, 20, true, 40f);
        Prop("SaltShaker", "Salt shaker", new Vector3(4.25f, 0.725f, -1.75f), new Vector3(0.044f, 0.1f, 0.044f), 0.12f, 10, false);

        // Kitchen counter (top at 0.90 m), range (0.952 m), open shelf (1.62 m) and breakfast bar (0.945 m)
        Prop("CoffeeMaker", "Coffee maker", new Vector3(1.45f, 0.9f, 3.2f), new Vector3(0.2f, 0.365f, 0.27f), 1.7f, 30, true);
        Prop("Mug", "Coffee mug", new Vector3(1.85f, 0.9f, 3f), mug, 0.3f, 10, true, 130f);
        Prop("Kettle", "Kettle", new Vector3(2.77f, 0.952f, 3.3f), new Vector3(0.2f, 0.23f, 0.2f), 0.9f, 20, false, 200f);
        Prop("CookieJar", "Cookie jar", new Vector3(3.12f, 0.9f, 3.15f), new Vector3(0.108f, 0.2f, 0.108f), 0.5f, 15, true);
        Prop("StandMixer", "Stand mixer", new Vector3(3.48f, 0.9f, 3.17f), new Vector3(0.2f, 0.39f, 0.35f), 3.2f, 45, false, 12f);
        Prop("CerealBox", "Cereal box", new Vector3(4.68f, 0.9f, 3.2f), new Vector3(0.2f, 0.3f, 0.07f), 0.35f, 10, false, -8f);
        Prop("PillBottle", "Pill bottle", new Vector3(4.92f, 0.9f, 3f), new Vector3(0.054f, 0.12f, 0.054f), 0.15f, 25, false, 190f);
        Prop("Toaster", "Toaster", new Vector3(5.24f, 0.9f, 3.15f), new Vector3(0.28f, 0.19f, 0.165f), 1.6f, 25, false, -6f);
        Prop("Vase", "Grandma's vase", new Vector3(4.3f, 1.62f, 3.3f), new Vector3(0.125f, 0.32f, 0.125f), 0.7f, 50, true);
        Prop("PlateStack", "Stack of plates", new Vector3(5.05f, 1.62f, 3.3f), new Vector3(0.18f, 0.136f, 0.18f), 0.9f, 40, true);
        Prop("FruitBowl", "Fruit bowl", new Vector3(3.75f, 0.945f, 1.15f), new Vector3(0.25f, 0.12f, 0.25f), 0.8f, 20, true);
        Prop("WineBottle", "Good wine", new Vector3(4.5f, 0.945f, 1.25f), new Vector3(0.07f, 0.3f, 0.07f), 0.9f, 40, true);
        Prop("DonutBox", "Dozen donuts", new Vector3(3.05f, 0.945f, 1.2f), new Vector3(0.36f, 0.082f, 0.225f), 0.7f, 25, false, 14f);
        Prop("CoffeeToGo", "Eight dollar latte", new Vector3(3.35f, 0.945f, 0.92f), new Vector3(0.076f, 0.134f, 0.076f), 0.3f, 20, false);

        // Living room: trunk (0.42 m), side table (0.595 m) and television stand (0.47 m)
        Prop("PizzaBox", "Pizza box", new Vector3(-4.42f, 0.42f, 0.62f), new Vector3(0.41f, 0.043f, 0.41f), 0.5f, 20, false, 9f);
        Prop("TakeoutBox", "Takeout", new Vector3(-4.22f, 0.42f, 0.2f), new Vector3(0.095f, 0.14f, 0.08f), 0.3f, 15, false, 60f);
        Prop("TakeoutBox", "Takeout", new Vector3(-4.3f, 0.42f, 0.06f), new Vector3(0.095f, 0.14f, 0.08f), 0.3f, 15, false, 100f);
        Prop("Remote", "TV remote", new Vector3(-4.58f, 0.42f, 0.18f), new Vector3(0.048f, 0.022f, 0.168f), 0.12f, 10, false, 24f);
        Prop("Popcorn", "Popcorn", new Vector3(-4.52f, 0.42f, -0.06f), new Vector3(0.2f, 0.125f, 0.2f), 0.4f, 20, true);
        Prop("TableLamp", "Reading lamp", new Vector3(-2.75f, 0.595f, 1.86f), lamp, 0.8f, 25, true);
        Prop("SnowGlobe", "Snow globe", new Vector3(-6.22f, 0.47f, 0.95f), new Vector3(0.09f, 0.112f, 0.09f), 0.5f, 30, true);
        Prop("PhotoFrame", "Family photo", new Vector3(-6.22f, 0.47f, 0.72f), frame, 0.3f, 15, false, -100f);
        Prop("TreatJar", "Treat jar", new Vector3(-6.22f, 0.47f, -0.62f), new Vector3(0.094f, 0.142f, 0.094f), 0.4f, 35, true);
        Prop("SodaCans", "Tower of soda", new Vector3(-6.22f, 0.47f, -0.36f), new Vector3(0.2f, 0.366f, 0.066f), 0.7f, 30, false, -90f);
        Prop("FloorLamp", "Floor lamp", new Vector3(-5.72f, 0f, 2.65f), new Vector3(0.27f, 1.58f, 0.27f), 2.2f, 30, false);
        Prop("BigPlant", "Big plant", new Vector3(-6.15f, 0f, 3.0f), new Vector3(0.34f, 0.9f, 0.34f), 5f, 35, false);
        Prop("BigPlant", "Big plant", new Vector3(6.05f, 0f, 2.18f), new Vector3(0.34f, 0.9f, 0.34f), 5f, 35, false, 70f);

        // Bookshelf (shelf tops at 0.12, 0.86 and 1.60 m)
        string[] books = { "BookRed", "BookGreen", "BookMustard", "BookNavy" };
        for (int i = 0; i < 4; i++) Prop(books[i], "Book", new Vector3(-3.12f + i * 0.07f, 0.86f, 3.28f), book, 0.4f, 5, false);
        Prop("PottedPlant", "Potted plant", new Vector3(-2.22f, 0.86f, 3.27f), new Vector3(0.145f, 0.17f, 0.145f), 0.8f, 20, true);
        Prop("Trophy", "First place trophy", new Vector3(-2.62f, 1.6f, 3.28f), new Vector3(0.1f, 0.28f, 0.1f), 0.6f, 30, false);

        // Delivery boxes nobody has opened
        Prop("BoxLarge", "Delivery box", new Vector3(5.85f, 0f, -2.85f), new Vector3(0.5f, 0.402f, 0.5f), 1.5f, 10, false, 5f);
        Prop("BoxMedium", "Delivery box", new Vector3(5.85f, 0.407f, -2.85f), new Vector3(0.38f, 0.302f, 0.38f), 0.9f, 10, false, -11f);
        Prop("BoxSmall", "Delivery box", new Vector3(5.85f, 0.714f, -2.85f), new Vector3(0.25f, 0.222f, 0.25f), 0.5f, 10, false, 17f);

        // Hall
        Prop("KeyBowl", "Key bowl", new Vector3(-3.5f, 0.8175f, -3.8f), new Vector3(0.15f, 0.05f, 0.15f), 0.4f, 15, true);
        Prop("PhotoFrame", "Holiday photo", new Vector3(-2.9f, 0.8175f, -3.8f), frame, 0.3f, 15, false, 8f);

        // Bedroom: nightstands (0.50 m) and dresser (0.82 m)
        Prop("TableLamp", "Bedside lamp", new Vector3(-6.32f, 0.5f, -6.26f), lamp, 0.8f, 25, true);
        Prop("AlarmClock", "Alarm clock", new Vector3(-6.19f, 0.5f, -6.07f), new Vector3(0.09f, 0.11f, 0.05f), 0.25f, 20, false, -105f);
        Prop("Glass", "Glass of water", new Vector3(-6.22f, 0.5f, -8.6f), glass, 0.2f, 15, true);
        Prop("Perfume", "Perfume", new Vector3(-4.65f, 0.82f, -9.1f), new Vector3(0.06f, 0.1f, 0.03f), 0.2f, 20, true, 170f);
        Prop("PhotoFrame", "Wedding photo", new Vector3(-4.1f, 0.82f, -9.15f), frame, 0.3f, 15, false, 172f);
        Prop("LaundryBasket", "Laundry basket", new Vector3(-4.2f, 0f, -5.42f), new Vector3(0.36f, 0.47f, 0.36f), 1.6f, 25, false);

        // Study: desk (0.7525 m), filing cabinet (1.05 m) and shelves
        Prop("Monitor", "Monitor", new Vector3(2.75f, 0.7525f, -9.1f), new Vector3(0.6f, 0.485f, 0.17f), 2.4f, 60, false, 180f);
        Prop("Keyboard", "Keyboard", new Vector3(2.8f, 0.7525f, -8.83f), new Vector3(0.42f, 0.023f, 0.135f), 0.5f, 15, false, 181f);
        Prop("Mug", "Work mug", new Vector3(2.38f, 0.7525f, -8.86f), mug, 0.3f, 15, true, 60f);
        Prop("DeskLamp", "Desk lamp", new Vector3(2.16f, 0.7525f, -9.12f), new Vector3(0.14f, 0.42f, 0.16f), 0.9f, 25, false, 205f);
        Prop("PenCup", "Pen cup", new Vector3(3.22f, 0.7525f, -9.08f), new Vector3(0.076f, 0.16f, 0.076f), 0.2f, 10, false);
        Prop("PaperStack", "Tax documents", new Vector3(3.32f, 0.7525f, -8.86f), new Vector3(0.21f, 0.06f, 0.297f), 0.6f, 20, false, 186f);
        Prop("Globe", "Globe", new Vector3(4.08f, 1.05f, -9.08f), new Vector3(0.2f, 0.3f, 0.2f), 0.7f, 25, false);
        for (int i = 0; i < 3; i++) Prop(books[i + 1], "Book", new Vector3(1.44f, 0.86f, -6.45f + i * 0.07f), book, 0.4f, 5, false, -90f);
        Prop("PottedPlant", "Potted plant", new Vector3(1.45f, 0.86f, -5.6f), new Vector3(0.145f, 0.17f, 0.145f), 0.8f, 20, true);
        Prop("PhotoFrame", "Cat photo", new Vector3(1.45f, 1.6f, -5.95f), frame, 0.3f, 15, false, -85f);

        // Bathroom: washbasin (0.825 m) and toilet tank (0.87 m)
        Prop("ToothbrushCup", "Toothbrush cup", new Vector3(4.62f, 0.825f, -7.9f), new Vector3(0.072f, 0.16f, 0.072f), 0.25f, 15, true);
        Prop("SoapPump", "Soap", new Vector3(4.62f, 0.825f, -7.3f), new Vector3(0.068f, 0.2f, 0.068f), 0.4f, 10, false, -90f);
        Prop("ToiletRolls", "Toilet paper tower", new Vector3(6.39f, 0.87f, -6.66f), new Vector3(0.11f, 0.302f, 0.11f), 0.3f, 25, false);
        Prop("Shampoo", "Shampoo", new Vector3(6.39f, 0.87f, -6.87f), new Vector3(0.068f, 0.19f, 0.068f), 0.4f, 10, false);

        // Cat toys roll away instead of falling over
        Toy("YarnBall", "Yarn ball", new Vector3(-0.1f, 0f, -6.25f), 0.055f);
        Toy("YarnBall", "Yarn ball", new Vector3(-1.5f, 0f, -7.9f), 0.055f);
        Toy("Baseball", "Baseball", new Vector3(-3.4f, 0f, -1.9f), 0.0365f);
        Toy("ToyMouse", "Toy mouse", new Vector3(-1.1f, 0f, -6.0f), 0f);
        Toy("ToyMouse", "Toy mouse", new Vector3(0.25f, 0f, -8.15f), 0f);
    }

    /// A radius makes it a ball.
    static void Toy(string model, string label, Vector3 position, float radius)
    {
        Vector3 size = radius > 0f ? Vector3.one * radius * 2f : new Vector3(0.045f, 0.045f, 0.1f);
        Toppleable t = Prop(model, label, position, size, 0.06f, 5, false, position.x * 200f);
        t.verb = "batted away";
        t.tips = false;
        if (radius <= 0f) return;
        Object.DestroyImmediate(t.GetComponent<BoxCollider>());
        t.gameObject.AddComponent<SphereCollider>().radius = radius;
    }

    // ---------- What the house is used for ----------

    static Chore AddChore(Transform parent, string name, float x, float z, float angle, Chore.Pose pose, params string[] lines)
    {
        Chore c = new GameObject(name).AddComponent<Chore>();
        c.transform.SetParent(parent, false);
        c.transform.localPosition = new Vector3(x, 0f, z);
        c.transform.localRotation = Quaternion.Euler(0f, angle, 0f);
        c.pose = pose;
        c.lines = lines;
        return c;
    }

    static Chore Seat(Chore c, float x, float z, float angle, float height)
    {
        c.seat = new Vector3(x, 0f, z);
        c.seatAngle = angle;
        c.seatHeight = height;
        return c;
    }

    static Chore[] PlaceChores()
    {
        Transform p = Group("Chores", Vector3.zero);
        desk = Seat(AddChore(p, "Work at the desk", 3.55f, -7.75f, 180f, Chore.Pose.Sit, "Why is the cat in the budget twice?", "Per my last email...", "Yes, I can hear you. No, that was the cat."), 2.85f, -8.36f, 180f, 0.51f);
        bed = Seat(AddChore(p, "Sleep", -4.05f, -6.2f, 180f, Chore.Pose.Lie, "Zzz...", "Five more minutes.", "Zzz... not the vase... zzz..."), -4.62f, -7.1f, 90f, 0.70f);
        return new[]
        {
            desk,
            bed,
            Seat(AddChore(p, "Watch the game", -3.6f, 1.75f, 180f, Chore.Pose.Sit, "Is this channel only fish?", "Finally. Peace and quiet.", "Forty eight hundred a month and I can hear his TV."), -2.92f, 1.05f, -90f, 0.47f),
            AddChore(p, "Cook", 2.58f, 2.45f, 0f, Chore.Pose.Stand, "Smells fine. Probably.", "Or I could just order in."),
            AddChore(p, "Make a sandwich", 3.7f, 2.0f, 180f, Chore.Pose.Stand, "Nobody touch the donuts."),
            AddChore(p, "Raid the fridge", 6.0f, 2.4f, 0f, Chore.Pose.Stand, "Just looking."),
            AddChore(p, "Look for a shirt", -3.55f, -7.1f, 90f, Chore.Pose.Stand, "Why is everything covered in hair?"),
            AddChore(p, "Brush teeth", 5.25f, -7.6f, -90f, Chore.Pose.Stand, "It is too quiet."),
            AddChore(p, "Do the laundry", 5.5f, -5.62f, 90f, Chore.Pose.Crouch, "Laundry. Always laundry."),
            AddChore(p, "Clean the litter box", -1.98f, -8.35f, 180f, Chore.Pose.Crouch, "How? You are so small."),
            AddChore(p, "Look for a book", 2.1f, -5.95f, -90f, Chore.Pose.Stand, "I had four of these."),
            AddChore(p, "Look out of the window", -0.75f, 2.85f, 0f, Chore.Pose.Stand, "Someone is moving a couch down there.", "The super said he would fix that radiator."),
        };
    }

    static void HidingPlace(Transform parent, string name, float x, float y, float z, float radius)
    {
        GameObject o = new GameObject(name);
        o.transform.SetParent(parent, false);
        o.transform.localPosition = new Vector3(x, y, z);
        o.AddComponent<HidingSpot>().radius = radius;
    }

    static void PlaceHidingSpots()
    {
        Transform p = Group("Hiding Spots", Vector3.zero);
        HidingPlace(p, "Behind the kitchen side curtain", 0.32f, 0f, 3.3f, 0.36f);
        HidingPlace(p, "Behind the corner curtain", -5.62f, 0f, 3.3f, 0.36f);
        HidingPlace(p, "Behind the recliner", -4.55f, 0f, 3.02f, 0.3f);
        HidingPlace(p, "Behind the big window curtain, dining side", 6.28f, 0f, -1.82f, 0.38f);
        HidingPlace(p, "Behind the big window curtain, kitchen side", 6.28f, 0f, 1.62f, 0.38f);
        HidingPlace(p, "Behind the delivery boxes", 6.25f, 0f, -3.25f, 0.4f);
        HidingPlace(p, "Under the bed", -5.4f, 0f, -7.4f, 0.8f);
        HidingPlace(p, "Behind the bedroom curtain", -5.46f, 0f, -9.18f, 0.34f);
        HidingPlace(p, "Behind the study door", 4.24f, 0f, -5.55f, 0.35f);
        HidingPlace(p, "In the tunnel", -0.7f, 0f, -7.05f, 0.35f);
        HidingPlace(p, "In the Catstle", -0.95f, 0f, -8.68f, 0.26f);
        HidingPlace(p, "In the Catstle tower", -0.95f, 0.58f, -8.68f, 0.26f);
        HidingPlace(p, "Under the desk", 3.0f, 0f, -9.1f, 0.35f);
        HidingPlace(p, "Behind the shower curtain", 5.55f, 0.42f, -8.97f, 0.7f);
    }

    static void Climbable(Transform parent, string name, float x, float y, float z, float angle, float width, float height, bool curtain)
    {
        ClimbSurface s = new GameObject(name).AddComponent<ClimbSurface>();
        s.transform.SetParent(parent, false);
        s.transform.localPosition = new Vector3(x, y, z);
        s.transform.localRotation = Quaternion.Euler(0f, angle, 0f);
        s.width = width;
        s.height = height;
        s.curtain = curtain;
    }

    /// Surfaces face -z before turning, so 0 faces the front of the house and 180 the back.
    static void PlaceClimbSurfaces()
    {
        Transform p = Group("Climbing", Vector3.zero);
        Climbable(p, "Sisal wall", -2.42f, 0.12f, -7.85f, -90f, 0.66f, 2.0f, false);
        Climbable(p, "Curtain", -5.62f, 0f, 3.36f, 0f, 0.46f, 2.7f, true);
        Climbable(p, "Curtain", 0.32f, 0f, 3.36f, 0f, 0.46f, 2.7f, true);
        Climbable(p, "Curtain", 6.36f, 0f, -1.82f, 90f, 0.46f, 2.7f, true);
        Climbable(p, "Curtain", 6.36f, 0f, 1.62f, 90f, 0.46f, 2.7f, true);
        Climbable(p, "Curtain", -5.46f, 0f, -9.24f, 180f, 0.46f, 2.6f, true);
        Climbable(p, "Curtain", -3.34f, 0f, -9.24f, 180f, 0.46f, 2.6f, true);
        Climbable(p, "Shower curtain", 5.05f, 0.15f, -8.5f, 180f, 0.9f, 1.85f, true);
    }
}
