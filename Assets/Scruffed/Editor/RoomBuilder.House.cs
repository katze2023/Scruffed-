using System.Collections.Generic;
using System.Globalization;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

/// Where everything stands. The plan itself is in tools/art/plan.py. make_house.py turns it into the walls, rooms, doors and
/// collision boxes in Assets/Scruffed/Data, together with the models. docs/floor-plan-drawing.png shows the result.
public static partial class RoomBuilder
{
    const float CeilingHeight = 3f;
    const int SeeThrough = 2;   // Unity's "Ignore Raycast" layer: glass stops the cat, but not anybody's eyes
    static readonly Vector2 HouseMin = new Vector2(-8.18f, -6.54f), HouseMax = new Vector2(7.94f, 5.34f);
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
        // Late afternoon. The house stands on a corner, so the sun reaches both the street and the avenue side.
        Light sun = AddLight("Sun", LightType.Directional, new Vector3(9f, 6f, 8f), "FFE3BC", 2.7f, 10f, LightShadows.Soft);
        sun.transform.rotation = Quaternion.Euler(31f, 222f, 0f);
        sun.shadowStrength = 1f;
        RenderSettings.sun = sun;

        // Daylight spilling in through each window
        AddLight("Living Window Fill", LightType.Point, new Vector3(5f, 1.7f, 4.2f), "D6E6FF", 1.9f, 6f, LightShadows.None);
        AddLight("Reading Window Fill", LightType.Point, new Vector3(1.1f, 1.7f, 4.2f), "D6E6FF", 1.6f, 5.5f, LightShadows.None);
        AddLight("Dining Window Fill", LightType.Point, new Vector3(6.7f, 1.6f, -0.95f), "D6E6FF", 1.9f, 6f, LightShadows.None);
        AddLight("Kitchen Window Fill", LightType.Point, new Vector3(6.9f, 1.8f, -4.85f), "D6E6FF", 1.1f, 4f, LightShadows.None);
        AddLight("Bedroom Window Fill", LightType.Point, new Vector3(-5.6f, 1.7f, 4.2f), "D6E6FF", 1.8f, 5.5f, LightShadows.None);
        AddLight("Study Window Fill", LightType.Point, new Vector3(-1.67f, 1.8f, 4.1f), "D6E6FF", 1.6f, 5f, LightShadows.None);
        AddLight("Court Window Fill", LightType.Point, new Vector3(-3.95f, 1.7f, -4.5f), "DCE4EE", 1.7f, 5f, LightShadows.None);
        AddLight("Floor Bounce", LightType.Point, new Vector3(4.4f, 0.35f, 3.2f), "FFC892", 0.8f, 5f, LightShadows.None);
        AddLight("Television Glow", LightType.Point, new Vector3(6.6f, 1.7f, 2.65f), "8FC4FF", 0.6f, 3f, LightShadows.None);
        AddLight("Fire Glow", LightType.Point, new Vector3(6.85f, 0.4f, 2.65f), "FF8A3C", 1.3f, 3.2f, LightShadows.None).gameObject.AddComponent<Flicker>();

        // Lamps and recessed lights
        AddLight("Fan Light", LightType.Point, new Vector3(5.3f, 2.4f, 2.65f), "FFD9A8", 1.3f, 5.5f, LightShadows.Soft);
        AddLight("Reading Corner Light", LightType.Point, new Vector3(1.4f, 2.5f, 2.4f), "FFDDB4", 1.2f, 5f, LightShadows.None);
        AddLight("Table Light", LightType.Point, new Vector3(5.5f, 1.8f, -0.95f), "FFCF91", 1.5f, 4.5f, LightShadows.Soft);
        AddLight("Island Light", LightType.Point, new Vector3(4.9f, 1.95f, -3.92f), "FFCF91", 1.5f, 4.5f, LightShadows.Soft);
        AddLight("Counter Light", LightType.Point, new Vector3(6.6f, 1.3f, -5.72f), "FFE2B8", 0.5f, 2f, LightShadows.None);
        AddLight("Gallery Light", LightType.Point, new Vector3(1.05f, 2.3f, -3.6f), "FFDDB4", 1.2f, 4.5f, LightShadows.None);
        AddLight("Gallery Light 2", LightType.Point, new Vector3(1.05f, 2.3f, -0.9f), "FFDDB4", 1f, 4f, LightShadows.None);
        AddLight("Hall Light", LightType.Point, new Vector3(-1.6f, 2.3f, -0.445f), "FFDDB4", 0.9f, 4f, LightShadows.None);
        AddLight("Hall Light 2", LightType.Point, new Vector3(-4.6f, 2.3f, -0.445f), "FFDDB4", 0.9f, 4f, LightShadows.None);
        AddLight("Bedroom Light", LightType.Point, new Vector3(-5.6f, 2.5f, 2.2f), "FFD9AE", 1.4f, 5.5f, LightShadows.Soft);
        AddLight("Dressing Light", LightType.Point, new Vector3(-6.7f, 2.3f, -0.445f), "FFE2BE", 0.9f, 3f, LightShadows.None);
        AddLight("Study Light", LightType.Point, new Vector3(-1.67f, 2.5f, 2.6f), "FFD9AE", 1.5f, 5f, LightShadows.Soft);
        AddLight("Cat Room Light", LightType.Point, new Vector3(-3.9f, 2.05f, -3.1f), "FFDDB4", 1.6f, 5f, LightShadows.Soft);
        AddLight("Primary Bath Light", LightType.Point, new Vector3(-6.9f, 2.3f, -2.6f), "FFF0DC", 1.5f, 4.5f, LightShadows.None);
        AddLight("Hall Bath Light", LightType.Point, new Vector3(-0.95f, 2.3f, -2.3f), "FFF0DC", 1.4f, 4f, LightShadows.None);
        AddLight("Laundry Light", LightType.Point, new Vector3(-0.85f, 2.3f, -4.4f), "FFF0DC", 0.8f, 2.8f, LightShadows.None);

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
        foreach (string model in new[] { "House", "WindowPanes", "FrostedPanes", "PartitionPanes", "FireEscape" }) Model(model, shell, Vector3.zero);
        foreach (string model in new[] { "City", "Court" })
            foreach (Renderer r in Model(model, shell, Vector3.zero).GetComponentsInChildren<Renderer>()) r.shadowCastingMode = ShadowCastingMode.Off;
        GameObject street = new GameObject("City Ambience");
        street.AddComponent<AudioSource>().playOnAwake = false;
        street.AddComponent<CityAmbience>();

        Vector2 middle = (HouseMin + HouseMax) * 0.5f, size = HouseMax - HouseMin;
        Solid("Floor", shell, new Vector3(middle.x, -0.1f, middle.y), new Vector3(size.x, 0.2f, size.y));
        foreach (string line in ReadLines("Rooms.txt"))
        {
            // name | x from, x to, z from, z to | ceiling
            string[] part = line.Split('|'), n = part[1].Split(' ');
            float x0 = ParseNumber(n[0]), x1 = ParseNumber(n[1]), z0 = ParseNumber(n[2]), z1 = ParseNumber(n[3]), top = ParseNumber(part[2]);
            Vector3 center = new Vector3((x0 + x1) * 0.5f, 0f, (z0 + z1) * 0.5f);
            Solid("Ceiling", shell, center + Vector3.up * (top + 0.1f), new Vector3(x1 - x0, 0.2f, z1 - z0));
            // Each room gets its own reflections for glass, metal, mirrors and floors
            AddProbe(part[0], center + Vector3.up * top * 0.47f, new Vector3(x1 - x0 + 0.1f, top + 0.1f, z1 - z0 + 0.1f), (x1 - x0) * (z1 - z0) > 30f ? 256 : 128);
            mapFloors.Add(new Vector4(center.x, center.z, x1 - x0, z1 - z0));
        }
        foreach (string line in ReadLines("Walls.txt"))
        {
            string[] part = line.Split('|');
            GameObject wall = Solid("Wall", shell, ParseVector(part[0]), ParseVector(part[1]));
            if (part[2] == "glass") wall.layer = SeeThrough;
        }
        foreach (string line in ReadLines("Doors.txt"))
        {
            string[] part = line.Split('|');
            Vector3 hinge = ParseVector(part[1]);
            Transform door = Furnish(part[0], shell, hinge.x, hinge.y, hinge.z, ParseNumber(part[2]));
            if (part[0].StartsWith("Glass")) foreach (Collider c in door.GetComponentsInChildren<Collider>()) c.gameObject.layer = SeeThrough;
        }

        BuildLivingRoom();
        BuildKitchen();
        BuildGallery();
        BuildBedroom();
        BuildCatRoom();
        BuildStudy();
        BuildBathrooms();
    }

    static float ParseNumber(string text)
    {
        return float.Parse(text, CultureInfo.InvariantCulture);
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
        // The seating faces the fireplace and leaves a way through behind the sofa
        Furnish("ChimneyBreast", room, 7.4f, 0f, 2.65f, 90f);
        Furnish("AlcoveSouth", room, 7.43f, 0f, 1.07f, 90f);
        Furnish("AlcoveNorth", room, 7.43f, 0f, 4.15f, 90f);
        Model("RugBerber", room, new Vector3(5.35f, 0f, 2.65f));
        Furnish("Sectional", room, 4.15f, 0f, 2.65f, 90f);
        Furnish("TrunkTable", room, 5.8f, 0f, 2.5f);
        Furnish("SideTable", room, 4f, 0f, 0.98f);
        Model("CeilingFan", room, new Vector3(5.3f, CeilingHeight, 2.65f));
        Model("FanBlades", room, new Vector3(5.3f, CeilingHeight - 0.285f, 2.65f)).AddComponent<Spin>();
        Curtains(room, 5f, 4.9f, 1.45f, 0f, 2.72f);
        Furnish("Radiator", room, 5f, 0f, 4.9f);

        Furnish("Console", room, 3.44f, 0f, 2.65f, 90f);   // a sofa table, so the back of the sofa is not the first thing you see

        // Reading corner between the two windows
        Furnish("Recliner", room, 2.8f, 0f, 4.1f, 205f);
        BuildBookshelf(new Vector3(0.19f, 0f, 1.15f), -90f);
        Furnish("Radiator", room, 1.1f, 0f, 4.9f);
        Model("FrameHills", room, new Vector3(2.85f, 1.72f, 4.985f));
        Model("FrameSkyline", room, new Vector3(0.016f, 2.15f, 1.15f), -90f);

        // Dining table by the big window, next to the kitchen
        Transform table = Group("Dining Table", new Vector3(5.5f, 0f, -0.95f), 90f);
        Model("DiningTable", table, Vector3.zero);
        Solid("Top", table, new Vector3(0f, 0.7f, 0f), new Vector3(1.7f, 0.05f, 0.95f));
        for (int i = 0; i < 4; i++)
            Solid("Leg", table, new Vector3(i % 2 == 0 ? -0.77f : 0.77f, 0.3375f, i < 2 ? -0.4f : 0.4f), new Vector3(0.07f, 0.675f, 0.07f));
        Lamp(room, 5.5f, -0.95f, 1.15f);
        BuildChair(new Vector3(4.56f, 0f, -1.38f), -93f);
        BuildChair(new Vector3(4.52f, 0f, -0.5f), -86f);
        BuildChair(new Vector3(6.44f, 0f, -1.4f), 88f);
        BuildChair(new Vector3(6.5f, 0f, -0.52f), 97f);
        Furnish("Sideboard", room, 2.43f, 0f, -0.68f, -90f);
        Model("FrameTransit", room, new Vector3(2.236f, 1.62f, -0.68f), -90f);
        Curtains(room, 7.5f, -0.95f, 1.18f, 90f, 2.72f, 1);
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
        Furnish("Kitchen", room, 5.39f, 0f, -5.88f, 180f);
        Furnish("Refrigerator", room, 2.72f, 0f, -5.84f, 180f);

        // The island is all that is left between the kitchen and the living room
        Furnish("Island", room, 4.9f, 0f, -3.925f, 180f);
        Furnish("Stool", room, 4.1f, 0f, -3.2f);
        Furnish("Stool", room, 4.9f, 0f, -3.2f);
        Furnish("Stool", room, 5.7f, 0f, -3.2f);
        Lamp(room, 4.3f, -3.92f, 0.95f);
        Lamp(room, 5.5f, -3.92f, 0.95f);
    }

    static void BuildGallery()
    {
        Transform room = Group("Gallery and Hall", Vector3.zero);
        Furnish("Console", room, 1.93f, 0f, -3.4f, 90f);
        Model("MirrorWide", room, new Vector3(2.085f, 1.5f, -3.4f), 90f);
        Model("CoatRack", room, new Vector3(0.004f, 0f, -2.9f), -90f);
        Furnish("ShoeRack", room, 0.155f, 0f, -2.9f, -90f);
        Furnish("UmbrellaStand", room, 0.2f, 0f, -3.8f);
        Model("RugRunner", room, new Vector3(1.05f, 0f, -2f), 90f);
        // Something to look at while you walk down the hall
        Model("FrameWanted", room, new Vector3(-5.784f, 1.6f, -0.445f), -90f);
        Model("FrameHills", room, new Vector3(-4.1f, 1.6f, 0.164f));
        Model("FrameSkyline", room, new Vector3(-1.05f, 1.62f, 0.164f));

        Furnish("LaundryStack", room, -1.625f, 0f, -4.155f, -90f);
        Model("Hooks", room, new Vector3(-0.72f, 0f, -3.836f));
    }

    static void BuildBedroom()
    {
        Transform room = Group("Bedroom", Vector3.zero);
        Furnish("Bed", room, -6.86f, 0f, 2.75f, -90f);
        Furnish("Nightstand", room, -7.73f, 0f, 1.62f, -90f);
        Furnish("Nightstand", room, -7.73f, 0f, 3.88f, -90f);
        Furnish("Dresser", room, -3.58f, 0f, 3f, 90f);
        Model("MirrorTall", room, new Vector3(-3.37f, 0.95f, 4.2f), 90f);
        Curtains(room, -5.5f, 4.9f, 1.8f, 0f, 2.72f);
        Furnish("Radiator", room, -4.63f, 0f, 4.9f);
        Model("RugAbstract", room, new Vector3(-5.75f, 0f, 2.75f), 90f);
        Furnish("Wardrobe", room, -7.67f, 0f, -0.445f, -90f);
    }

    static void BuildCatRoom()
    {
        Transform room = Group("Cat Room", Vector3.zero);
        Furnish("ClimbingWall", room, -5.79f, 0f, -3.75f, -90f);
        Furnish("CatTree", room, -2.62f, 0f, -3.72f);
        Furnish("WindowPerch", room, -3.95f, 0.69f, -5.02f, 180f);
        Furnish("WindowUnit", room, -4.36f, 0.751f, -5.28f, 180f);
        Furnish("Catstle", room, -4.4f, 0f, -4.5f, 180f);
        Furnish("CatTunnel", room, -3.6f, 0f, -3.3f, 0f);
        Furnish("ScratchPost", room, -2.42f, 0f, -2.55f);
        Furnish("CatBowls", room, -3.62f, 0f, -1.36f);
        Model("PosterBoss", room, new Vector3(-3.66f, 1.5f, -1.206f));
        // Two bunks and a private restroom, in what used to be a closet
        Furnish("CatCloset", room, -5.025f, 0f, -1.495f);
        Furnish("LitterBox", room, -4.62f, 0f, -1.5f);
        Lamp(room, -3.9f, -3.1f, 0.6f);
    }

    static void BuildStudy()
    {
        Transform room = Group("Study", Vector3.zero);
        Furnish("Desk", room, -1.67f, 0f, 4.59f);
        Furnish("OfficeChair", room, -1.72f, 0f, 3.88f);
        Furnish("FilingCabinet", room, -2.8f, 0f, 4.7f);
        BuildBookshelf(new Vector3(-3.03f, 0f, 2.85f), -90f);
        Model("Corkboard", room, new Vector3(-3.2f, 2.12f, 2.85f), -90f);
        Model("Rug", room, new Vector3(-1.62f, 0f, 2.65f), 90f).transform.localScale = new Vector3(0.72f, 1f, 0.72f);
        Furnish("CoatCloset", room, -0.92f, 0f, 0.55f, 180f);
    }

    static void BuildBathrooms()
    {
        Transform room = Group("Bathrooms", Vector3.zero);
        // Off the hall: this is where the cat gets washed
        Furnish("Bathtub", room, -1.035f, 0f, -3.28f);
        Model("ShowerCurtain", room, new Vector3(-1.035f, 0f, -2.84f));
        Model("ShowerHead", room, new Vector3(-0.13f, 1.98f, -3.28f), 90f);
        Furnish("Toilet", room, -1.61f, 0f, -2.48f, -90f);
        Furnish("Vanity", room, -1.71f, 0f, -1.62f, -90f);
        Furnish("MedicineCabinet", room, -1.87f, 1.55f, -1.62f, -90f);
        Model("BathMat", room, new Vector3(-0.8f, 0f, -2.52f));
        Model("TowelRail", room, new Vector3(-0.13f, 1f, -2.3f), 90f);

        // Off the bedroom
        Furnish("Shower", room, -7.465f, 0f, -3.8f, -90f);
        Model("ShowerPanes", room, new Vector3(-7.465f, 0f, -3.8f), -90f);
        Furnish("Vanity", room, -7.7f, 0f, -2.15f, -90f);
        Furnish("MedicineCabinet", room, -7.86f, 1.55f, -2.15f, -90f);
        Furnish("Toilet", room, -6.27f, 0f, -2.86f, 90f);
        Model("BathMat", room, new Vector3(-6.66f, 0f, -3.55f), 90f);
        Model("TowelRail", room, new Vector3(-5.93f, 1f, -3.85f), 90f);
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
        Vector3 lamp = new Vector3(0.18f, 0.335f, 0.18f), book = new Vector3(0.045f, 0.26f, 0.18f), plant = new Vector3(0.145f, 0.17f, 0.145f);
        Vector3 bigPlant = new Vector3(0.34f, 0.9f, 0.34f), bottle = new Vector3(0.07f, 0.3f, 0.07f), globe = new Vector3(0.09f, 0.112f, 0.09f);

        // Dining table (top at 0.725 m) and sideboard (0.75 m)
        Prop("Glass", "Glass", new Vector3(5.25f, 0.725f, -0.35f), glass, 0.2f, 10, true);
        Prop("Glass", "Glass", new Vector3(5.8f, 0.725f, -0.65f), glass, 0.2f, 10, true);
        Prop("Glass", "Glass", new Vector3(5.75f, 0.725f, -1.55f), glass, 0.2f, 10, true);
        Prop("WaterJug", "Water jug", new Vector3(5.5f, 0.725f, -1.05f), new Vector3(0.11f, 0.26f, 0.11f), 0.6f, 20, true, 40f);
        Prop("SaltShaker", "Salt shaker", new Vector3(5.3f, 0.725f, -1.3f), new Vector3(0.044f, 0.1f, 0.044f), 0.12f, 10, false);
        Prop("WineBottle", "Backup wine", new Vector3(2.4f, 0.75f, -1.14f), bottle, 0.9f, 30, true);
        Prop("WineBottle", "Backup wine", new Vector3(2.47f, 0.75f, -1.02f), bottle, 0.9f, 30, true);
        Prop("PottedPlant", "Potted plant", new Vector3(2.43f, 0.75f, -0.22f), plant, 0.8f, 20, true);

        // Kitchen counter (top at 0.90 m), range (0.952 m), floating shelves (1.48 and 1.90 m) and window sill (1.08 m)
        Prop("CoffeeMaker", "Coffee maker", new Vector3(7.2f, 0.9f, -5.93f), new Vector3(0.2f, 0.365f, 0.27f), 1.7f, 30, true, 180f);
        Prop("Mug", "Coffee mug", new Vector3(6.88f, 0.9f, -5.75f), mug, 0.3f, 10, true, -50f);
        Prop("StandMixer", "Stand mixer", new Vector3(6.35f, 0.9f, -5.88f), new Vector3(0.2f, 0.39f, 0.35f), 3.2f, 45, false, 192f);
        Prop("CookieJar", "Cookie jar", new Vector3(6.02f, 0.9f, -5.9f), new Vector3(0.108f, 0.2f, 0.108f), 0.5f, 15, true);
        Prop("Kettle", "Kettle", new Vector3(5.62f, 0.952f, -6.0f), new Vector3(0.2f, 0.23f, 0.2f), 0.9f, 20, false, 20f);
        Prop("CerealBox", "Cereal box", new Vector3(4.82f, 0.9f, -5.98f), new Vector3(0.2f, 0.3f, 0.07f), 0.35f, 10, false, 172f);
        Prop("PillBottle", "Pill bottle", new Vector3(4.74f, 0.9f, -5.7f), new Vector3(0.054f, 0.12f, 0.054f), 0.15f, 25, false, 10f);
        Prop("Toaster", "Toaster", new Vector3(3.5f, 0.9f, -5.9f), new Vector3(0.28f, 0.19f, 0.165f), 1.6f, 25, false, 174f);
        Prop("Vase", "Grandma's vase", new Vector3(4.36f, 1.48f, -6.08f), new Vector3(0.125f, 0.32f, 0.125f), 0.7f, 50, true);
        Prop("PlateStack", "Stack of plates", new Vector3(3.56f, 1.48f, -6.08f), new Vector3(0.18f, 0.136f, 0.18f), 0.9f, 40, true);
        for (int i = 0; i < 3; i++) Prop("Glass", "Good glass", new Vector3(3.42f + i * 0.11f, 1.9f, -6.08f), glass, 0.2f, 15, true);
        Prop("Mug", "World's okayest mug", new Vector3(4.2f, 1.9f, -6.08f), mug, 0.3f, 15, true, 150f);
        Prop("PottedPlant", "Basil", new Vector3(7.65f, 1.085f, -4.95f), plant, 0.8f, 20, true);

        // Island (0.945 m)
        Prop("FruitBowl", "Fruit bowl", new Vector3(4.85f, 0.945f, -3.925f), new Vector3(0.25f, 0.12f, 0.25f), 0.8f, 20, true);
        Prop("WineBottle", "Good wine", new Vector3(4.1f, 0.945f, -4.02f), bottle, 0.9f, 40, true);
        Prop("DonutBox", "Dozen donuts", new Vector3(5.55f, 0.945f, -3.97f), new Vector3(0.36f, 0.082f, 0.225f), 0.7f, 25, false, 194f);
        Prop("CoffeeToGo", "Eight dollar latte", new Vector3(5.22f, 0.945f, -3.7f), new Vector3(0.076f, 0.134f, 0.076f), 0.3f, 20, false);

        // Living room: trunk (0.42 m), side table (0.595 m), mantel (1.23 m) and window sill (0.72 m)
        Prop("PizzaBox", "Pizza box", new Vector3(5.82f, 0.42f, 2.23f), new Vector3(0.41f, 0.043f, 0.41f), 0.5f, 20, false, 99f);
        Prop("TakeoutBox", "Takeout", new Vector3(5.62f, 0.42f, 2.65f), new Vector3(0.095f, 0.14f, 0.08f), 0.3f, 15, false, 240f);
        Prop("TakeoutBox", "Takeout", new Vector3(5.7f, 0.42f, 2.79f), new Vector3(0.095f, 0.14f, 0.08f), 0.3f, 15, false, 280f);
        Prop("Remote", "TV remote", new Vector3(5.98f, 0.42f, 2.67f), new Vector3(0.048f, 0.022f, 0.168f), 0.12f, 10, false, 24f);
        Prop("Popcorn", "Popcorn", new Vector3(5.92f, 0.42f, 2.91f), new Vector3(0.2f, 0.125f, 0.2f), 0.4f, 20, true);
        Prop("TableLamp", "Reading lamp", new Vector3(4f, 0.595f, 0.98f), lamp, 0.8f, 25, true);
        Prop("SnowGlobe", "Snow globe", new Vector3(7.09f, 1.23f, 1.98f), globe, 0.5f, 30, true, 90f);
        Prop("TreatJar", "Treat jar", new Vector3(7.09f, 1.23f, 3.3f), new Vector3(0.094f, 0.142f, 0.094f), 0.4f, 35, true);
        Prop("PottedPlant", "Potted plant", new Vector3(0.62f, 0.721f, 5.06f), plant, 0.8f, 20, true);
        Prop("PottedPlant", "Potted plant", new Vector3(0.86f, 0.721f, 5.08f), plant, 0.8f, 20, true, 70f);
        Prop("FloorLamp", "Floor lamp", new Vector3(2.0f, 0f, 4.62f), new Vector3(0.27f, 1.58f, 0.27f), 2.2f, 30, false);
        Prop("BigPlant", "Big plant", new Vector3(0.36f, 0f, 4.55f), bigPlant, 5f, 35, false);
        Prop("BigPlant", "Big plant", new Vector3(7.2f, 0f, -2.6f), bigPlant, 5f, 35, false, 70f);

        Prop("RecordPlayer", "Record player", new Vector3(3.43f, 0.8175f, 2.88f), new Vector3(0.4f, 0.135f, 0.3f), 3f, 45, false, 90f);
        Prop("TableLamp", "Sofa lamp", new Vector3(3.44f, 0.8175f, 2.26f), lamp, 0.8f, 25, true);

        // Built-in shelves next to the fireplace: cabinet top at 0.63 m, then every 0.40 m from 1.038 m
        Prop("SodaCans", "Tower of soda", new Vector3(7.4f, 0.63f, 1.3f), new Vector3(0.2f, 0.366f, 0.066f), 0.7f, 30, false, 90f);
        Prop("PhotoFrame", "Family photo", new Vector3(7.45f, 1.038f, 1.42f), frame, 0.3f, 15, false, 84f);
        Prop("Trophy", "First place trophy", new Vector3(7.45f, 1.438f, 0.74f), new Vector3(0.1f, 0.28f, 0.1f), 0.6f, 30, false, 90f);
        Prop("PottedPlant", "Potted plant", new Vector3(7.45f, 1.838f, 1.4f), plant, 0.8f, 20, true);
        Prop("KeyBowl", "Pottery class bowl", new Vector3(7.4f, 0.63f, 4.4f), new Vector3(0.15f, 0.05f, 0.15f), 0.4f, 15, true);
        Prop("SnowGlobe", "Another snow globe", new Vector3(7.45f, 1.038f, 3.84f), globe, 0.5f, 30, true, 90f);
        Prop("PhotoFrame", "Cat photo", new Vector3(7.45f, 1.438f, 4.4f), frame, 0.3f, 15, false, 96f);
        Prop("Mug", "Pencil mug", new Vector3(7.45f, 1.838f, 3.84f), mug, 0.3f, 15, true);

        // Bookshelves (shelf tops at 0.12, 0.86 and 1.60 m)
        string[] books = { "BookRed", "BookGreen", "BookMustard", "BookNavy" };
        for (int i = 0; i < 4; i++) Prop(books[i], "Book", new Vector3(0.21f, 0.86f, 0.65f + i * 0.07f), book, 0.4f, 5, false, -90f);
        Prop("PottedPlant", "Potted plant", new Vector3(0.22f, 0.86f, 1.55f), plant, 0.8f, 20, true);
        for (int i = 0; i < 3; i++) Prop(books[i + 1], "Book", new Vector3(-3.01f, 0.86f, 2.35f + i * 0.07f), book, 0.4f, 5, false, -90f);
        Prop("PottedPlant", "Potted plant", new Vector3(-3f, 0.86f, 3.2f), plant, 0.8f, 20, true);
        Prop("PhotoFrame", "Cat photo", new Vector3(-3f, 1.6f, 2.85f), frame, 0.3f, 15, false, -85f);

        // Delivery boxes nobody has opened, right behind the front door
        Prop("BoxLarge", "Delivery box", new Vector3(1.76f, 0f, -4.66f), new Vector3(0.5f, 0.402f, 0.5f), 1.5f, 10, false, 4f);
        Prop("BoxMedium", "Delivery box", new Vector3(1.76f, 0.407f, -4.66f), new Vector3(0.38f, 0.302f, 0.38f), 0.9f, 10, false, -11f);
        Prop("BoxSmall", "Delivery box", new Vector3(1.76f, 0.714f, -4.66f), new Vector3(0.25f, 0.222f, 0.25f), 0.5f, 10, false, 17f);

        // Gallery console (0.8175 m)
        Prop("KeyBowl", "Key bowl", new Vector3(1.92f, 0.8175f, -3.7f), new Vector3(0.15f, 0.05f, 0.15f), 0.4f, 15, true);
        Prop("PhotoFrame", "Holiday photo", new Vector3(1.94f, 0.8175f, -3.1f), frame, 0.3f, 15, false, 98f);

        // Bedroom: nightstands (0.50 m) and dresser (0.82 m)
        Prop("TableLamp", "Bedside lamp", new Vector3(-7.76f, 0.5f, 1.55f), lamp, 0.8f, 25, true);
        Prop("AlarmClock", "Alarm clock", new Vector3(-7.62f, 0.5f, 1.75f), new Vector3(0.09f, 0.11f, 0.05f), 0.25f, 20, false, -105f);
        Prop("Glass", "Glass of water", new Vector3(-7.66f, 0.5f, 3.88f), glass, 0.2f, 15, true);
        Prop("Perfume", "Perfume", new Vector3(-3.52f, 0.82f, 2.7f), new Vector3(0.06f, 0.1f, 0.03f), 0.2f, 20, true, 80f);
        Prop("PhotoFrame", "Wedding photo", new Vector3(-3.52f, 0.82f, 3.3f), frame, 0.3f, 15, false, 95f);
        Prop("LaundryBasket", "Laundry basket", new Vector3(-6.12f, 0f, -0.12f), new Vector3(0.36f, 0.47f, 0.36f), 1.6f, 25, false);

        // Study: desk (0.7525 m) and filing cabinet (1.05 m)
        Prop("Monitor", "Monitor", new Vector3(-1.67f, 0.7525f, 4.67f), new Vector3(0.6f, 0.485f, 0.17f), 2.4f, 60, false);
        Prop("Keyboard", "Keyboard", new Vector3(-1.72f, 0.7525f, 4.4f), new Vector3(0.42f, 0.023f, 0.135f), 0.5f, 15, false, 1f);
        Prop("Mug", "Work mug", new Vector3(-1.3f, 0.7525f, 4.43f), mug, 0.3f, 15, true, 240f);
        Prop("DeskLamp", "Desk lamp", new Vector3(-1.08f, 0.7525f, 4.69f), new Vector3(0.14f, 0.42f, 0.16f), 0.9f, 25, false, 25f);
        Prop("PenCup", "Pen cup", new Vector3(-2.14f, 0.7525f, 4.65f), new Vector3(0.076f, 0.16f, 0.076f), 0.2f, 10, false);
        Prop("PaperStack", "Tax documents", new Vector3(-2.24f, 0.7525f, 4.43f), new Vector3(0.21f, 0.06f, 0.297f), 0.6f, 20, false, 6f);
        Prop("Globe", "Globe", new Vector3(-2.8f, 1.05f, 4.68f), new Vector3(0.2f, 0.3f, 0.2f), 0.7f, 25, false);

        // Bathrooms: washbasins (0.825 m) and toilet tank (0.87 m)
        Prop("ToothbrushCup", "Guest toothbrushes", new Vector3(-1.8f, 0.825f, -1.92f), new Vector3(0.072f, 0.16f, 0.072f), 0.25f, 15, true);
        Prop("SoapPump", "Soap", new Vector3(-1.8f, 0.825f, -1.32f), new Vector3(0.068f, 0.2f, 0.068f), 0.4f, 10, false, -90f);
        Prop("ToiletRolls", "Toilet paper tower", new Vector3(-1.85f, 0.87f, -2.39f), new Vector3(0.11f, 0.302f, 0.11f), 0.3f, 25, false);
        Prop("Shampoo", "Cat shampoo", new Vector3(-1.85f, 0.87f, -2.58f), new Vector3(0.068f, 0.19f, 0.068f), 0.4f, 10, false);
        Prop("ToothbrushCup", "Toothbrush cup", new Vector3(-7.79f, 0.825f, -2.45f), new Vector3(0.072f, 0.16f, 0.072f), 0.25f, 15, true);
        Prop("SoapPump", "Fancy soap", new Vector3(-7.79f, 0.825f, -1.85f), new Vector3(0.068f, 0.2f, 0.068f), 0.4f, 10, false, -90f);
        Prop("Perfume", "Eye cream", new Vector3(-6.03f, 0.87f, -2.86f), new Vector3(0.06f, 0.1f, 0.03f), 0.2f, 20, true, 90f);

        // It is only asleep
        Prop("Vacuum", "The vacuum", new Vector3(-0.4f, 0f, -4.08f), new Vector3(0.3f, 1.14f, 0.36f), 4f, 50, false, 200f);

        // Cat toys roll away instead of falling over
        Toy("YarnBall", "Yarn ball", new Vector3(-3.2f, 0f, -2.2f), 0.055f);
        Toy("YarnBall", "Yarn ball", new Vector3(-4.95f, 0f, -3.35f), 0.055f);
        Toy("Baseball", "Baseball", new Vector3(3.05f, 0f, 1.9f), 0.0365f);
        Toy("ToyMouse", "Toy mouse", new Vector3(-4.6f, 0f, -2.6f), 0f);
        Toy("ToyMouse", "Toy mouse", new Vector3(-3.1f, 0f, -4.5f), 0f);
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

    static Chore AddChore(Transform parent, string name, float x, float z, float angle, Chore.Pose pose, OwnerRig.Act act, params string[] lines)
    {
        Chore c = new GameObject(name).AddComponent<Chore>();
        c.transform.SetParent(parent, false);
        c.transform.localPosition = new Vector3(x, 0f, z);
        c.transform.localRotation = Quaternion.Euler(0f, angle, 0f);
        c.pose = pose;
        c.act = act;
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
        desk = Seat(AddChore(p, "Work at the desk", -0.95f, 3.3f, 0f, Chore.Pose.Sit, OwnerRig.Act.Type, "Why is the cat in the budget twice?", "Per my last email...", "Yes, I can hear you. No, that was the cat."), -1.72f, 3.94f, 0f, 0.51f);
        bed = Seat(AddChore(p, "Sleep", -5.45f, 3.95f, 180f, Chore.Pose.Lie, OwnerRig.Act.None, "Zzz...", "Five more minutes.", "Zzz... not the vase... zzz..."), -5.88f, 3.16f, 90f, 0.70f);
        return new[]
        {
            desk,
            bed,
            Seat(AddChore(p, "Watch the game", 5f, 1.1f, 0f, Chore.Pose.Sit, OwnerRig.Act.Lounge, "Who hangs a television this high? My neck.", "Finally. Peace and quiet.", "Forty eight hundred a month and I can hear his TV."), 4.32f, 1.8f, 90f, 0.47f),
            AddChore(p, "Cook", 5.43f, -4.98f, 180f, Chore.Pose.Stand, OwnerRig.Act.Stir, "Smells fine. Probably.", "Or I could just order in."),
            AddChore(p, "Make a sandwich", 4.2f, -4.86f, 0f, Chore.Pose.Stand, OwnerRig.Act.Chop, "Nobody touch the donuts."),
            AddChore(p, "Raid the fridge", 2.72f, -4.9f, 180f, Chore.Pose.Stand, OwnerRig.Act.Open, "Just looking."),
            AddChore(p, "Look for a shirt", -6.92f, -0.445f, -90f, Chore.Pose.Stand, OwnerRig.Act.Browse, "Why is everything covered in hair?"),
            AddChore(p, "Brush teeth", -7.05f, -2.15f, -90f, Chore.Pose.Stand, OwnerRig.Act.Brush, "It is too quiet."),
            AddChore(p, "Do the laundry", -0.93f, -4.45f, -90f, Chore.Pose.Crouch, OwnerRig.Act.Scrub, "Laundry. Always laundry."),
            AddChore(p, "Clean the litter box", -4.62f, -2.3f, 0f, Chore.Pose.Crouch, OwnerRig.Act.Scrub, "How? You are so small.", "I gave up my closet for this."),
            AddChore(p, "Look for a book", -2.42f, 2.85f, -90f, Chore.Pose.Stand, OwnerRig.Act.Shelf, "I had four of these."),
            AddChore(p, "Look out of the window", 1.3f, 4.3f, 0f, Chore.Pose.Stand, OwnerRig.Act.Gaze, "Someone is moving a couch down there.", "The super said he would fix that radiator."),
            AddChore(p, "Warm up by the fire", 6.5f, 2.65f, 90f, Chore.Pose.Stand, OwnerRig.Act.Warm, "It is electric. It is still a fireplace.", "The broker said working fireplace. The broker lied."),
            AddChore(p, "Check the thermostat", -3.62f, -0.35f, 0f, Chore.Pose.Stand, OwnerRig.Act.Press, "Who keeps touching this?"),
            AddChore(p, "Answer the intercom", 0.35f, -4.5f, 180f, Chore.Pose.Stand, OwnerRig.Act.Press, "Seventh floor. No, the other seventh floor.", "It is open. It says it is open."),
        };
    }

    /// Rugs and mats are where a running cat finds its feet again.
    static void Soft(Transform parent, string name, float x, float z, float width, float depth, float angle = 0f)
    {
        GameObject o = new GameObject(name);
        o.transform.SetParent(parent, false);
        o.transform.localPosition = new Vector3(x, 0f, z);
        o.transform.localRotation = Quaternion.Euler(0f, angle, 0f);
        o.AddComponent<SoftFloor>().size = new Vector2(width, depth);
    }

    static void PlaceSoftFloors()
    {
        Transform p = new GameObject("Soft Floors").transform;
        Soft(p, "Living room rug", 5.35f, 2.65f, 3f, 2.145f);
        Soft(p, "Runner", 1.05f, -2f, 3.2f, 0.8f, 90f);
        Soft(p, "Bedroom rug", -5.75f, 2.75f, 2.7f, 1.93f, 90f);
        Soft(p, "Study rug", -1.62f, 2.65f, 1.87f, 1.58f, 90f);
        Soft(p, "Play mat", -3.95f, -3.2f, 3.7f, 4f);
        Soft(p, "Hall bath mat", -0.8f, -2.52f, 0.8f, 0.5f);
        Soft(p, "Primary bath mat", -6.66f, -3.55f, 0.8f, 0.5f, 90f);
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
        HidingPlace(p, "Behind the living room curtain", 3.56f, 0f, 4.8f, 0.34f);
        HidingPlace(p, "Behind the curtain next to the fireplace", 6.45f, 0f, 4.8f, 0.34f);
        HidingPlace(p, "Behind the recliner", 2.95f, 0f, 4.76f, 0.28f);
        HidingPlace(p, "Behind the dining room curtain", 7.4f, 0f, -2.12f, 0.32f);
        HidingPlace(p, "Under the bed", -6.86f, 0f, 2.75f, 0.8f);
        HidingPlace(p, "Behind the bedroom curtain", -7.3f, 0f, 4.8f, 0.32f);
        HidingPlace(p, "Under the shirts", -7.7f, 0f, -0.7f, 0.34f);
        HidingPlace(p, "Behind the study door", -3.08f, 0f, 0.72f, 0.3f);
        HidingPlace(p, "In the study closet", -1.3f, 0f, 0.58f, 0.36f);
        HidingPlace(p, "Under the desk", -1.42f, 0f, 4.66f, 0.35f);
        HidingPlace(p, "In the tunnel", -3.6f, 0f, -3.3f, 0.35f);
        HidingPlace(p, "In the Catstle", -4.4f, 0f, -4.5f, 0.26f);
        HidingPlace(p, "In the Catstle tower", -4.4f, 0.58f, -4.5f, 0.26f);
        HidingPlace(p, "On the bottom bunk", -4.9f, 0.82f, -1.5f, 0.6f);
        HidingPlace(p, "Next to the washing machine", -1.62f, 0f, -4.75f, 0.26f);
        HidingPlace(p, "Behind the shower curtain", -1.035f, 0.42f, -3.28f, 0.7f);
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

    /// Surfaces face -z before turning, so 0 hangs on the street side and 180 on the court side.
    static void PlaceClimbSurfaces()
    {
        Transform p = Group("Climbing", Vector3.zero);
        Climbable(p, "Sisal wall", -5.75f, 0.12f, -4.7f, -90f, 0.66f, 2.0f, false);
        Climbable(p, "Curtain", 3.55f, 0f, 4.86f, 0f, 0.46f, 2.62f, true);
        Climbable(p, "Curtain", 6.45f, 0f, 4.86f, 0f, 0.46f, 2.62f, true);
        Climbable(p, "Curtain", 7.46f, 0f, -2.13f, 90f, 0.46f, 2.62f, true);
        Climbable(p, "Curtain", -7.3f, 0f, 4.86f, 0f, 0.46f, 2.62f, true);
        Climbable(p, "Curtain", -3.7f, 0f, 4.86f, 0f, 0.46f, 2.62f, true);
        Climbable(p, "Shower curtain", -1.485f, 0.15f, -2.81f, 180f, 0.9f, 1.85f, true);
    }
}
