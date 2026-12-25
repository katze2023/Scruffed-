using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

/// The cat, the owner and everything they wear.
public static partial class RoomBuilder
{
    // ---------- Cat ----------

    const int FurLayers = 16;

    /// The skin, plus one material per fur layer. Every layer uses the same hair map but cuts away more of it, so hairs taper to a point.
    static void MixFur()
    {
        Material skin = Surface("CatSkin", "B8B4B0", 0.25f);
        skin.mainTexture = LoadTexture("CatFur", false);
        for (int i = 1; i <= FurLayers; i++)
        {
            float t = i / (float)FurLayers;
            Material fur = Surface("CatFur" + i.ToString("00"), "FFFFFF", 0.22f);
            float shade = Mathf.Lerp(0.72f, 1f, t);   // darker towards the roots
            fur.color = new Color(shade, shade, shade);
            MakeCutout(fur, "CatFur", 0.10f + 0.80f * Mathf.Pow(t, 0.9f));
        }
        Material hair = Surface("CatHair", "FFFFFF", 0.3f);   // single hairs take their colour from the coat below them
        hair.mainTexture = LoadTexture("CatFur", false);
        MakeTwoSided(hair);
        MakeMatte(Surface("CatEye", "FFFFFF", 0.7f, "CatEye"));
        MakeTransparent(Surface("CatCornea", "FFFFFF", 0.98f), 0.01f);
        Surface("CatWhisker", "F4F2EE", 0.4f);
        Surface("CatTooth", "F2EBD9", 0.75f);
        Surface("CatTongue", "D9827F", 0.6f);
        Surface("CatClaw", "E9DCCB", 0.6f);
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
        visual.localPosition = new Vector3(0f, -0.015f, 0f);
        Transform model = Model("Cat", visual, Vector3.zero).transform;
        foreach (SkinnedMeshRenderer r in model.GetComponentsInChildren<SkinnedMeshRenderer>())
        {
            r.updateWhenOffscreen = true;
            if (r.name == "CatFur" || r.name == "CatHair" || r.name == "CatWhiskers" || r.name == "CatCornea") r.shadowCastingMode = ShadowCastingMode.Off;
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

    static void DressOwner()
    {
        Surface("OwnerSkin", "FFFFFF", 1f, "OwnerSkin", 1f);
        MakeMatte(Surface("OwnerEye", "FFFFFF", 0.7f, "OwnerEye"));
        MakeTransparent(Surface("OwnerCornea", "FFFFFF", 0.97f), 0.01f);
        Surface("OwnerMouth", "FFFFFF", 1f, "OwnerMouth");
        Material hair = Surface("OwnerHair", "FFFFFF", 0.45f);
        MakeCutout(hair, "OwnerHair", 0.4f);
        MakeTwoSided(hair);
        MakeTwoSided(Surface("OwnerStrand", "2B1E16", 0.3f));
        MakeTwoSided(Surface("OwnerArmHair", "6A5040", 0.3f));
        MakeTwoSided(Surface("OwnerShirt", "FFFFFF", 1f, "Jersey", 0.8f));
        MakeTwoSided(Surface("OwnerTrousers", "FFFFFF", 1f, "Sweatpants", 0.9f));
        MakeTwoSided(Surface("OwnerSocks", "DE9C2E", 1f, "Ribbing", 1f));
        MakeTwoSided(Surface("OwnerCollar", "8C9196", 1f, "Ribbing", 0.8f));
        Material print = Surface("OwnerPrint", "FFFFFF", 1f, "OwnerPrint");   // the same knit with ink on it
        print.SetTexture("_BumpMap", LoadTexture("Jersey_N", true));
        SetFloat(print, "_BumpScale", 0.8f);
        print.EnableKeyword("_NORMALMAP");
        MakeTwoSided(print);
    }

    static OwnerBrain BuildOwner(Vector3 position, CatController cat)
    {
        DressOwner();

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
        Transform model = Model("Owner", visual, Vector3.zero).transform;
        foreach (SkinnedMeshRenderer r in model.GetComponentsInChildren<SkinnedMeshRenderer>())
        {
            r.updateWhenOffscreen = true;
            if (r.name == "OwnerCornea") r.shadowCastingMode = ShadowCastingMode.Off;
        }
        OwnerRig rig = o.AddComponent<OwnerRig>();
        rig.visual = visual;
        rig.carried = Model("PillBottle", o.transform, Vector3.zero);
        rig.carried.name = "Suspicious Bottle";
        GameObject mouth = new GameObject("Voice");
        mouth.transform.SetParent(o.transform, false);
        mouth.transform.localPosition = new Vector3(0f, 1.62f, 0.12f);
        AudioSource speech = mouth.AddComponent<AudioSource>();
        speech.playOnAwake = false;
        speech.spatialBlend = 0.9f;
        speech.minDistance = 1.2f;
        speech.maxDistance = 14f;
        rig.voice = mouth.AddComponent<OwnerVoice>();

        OwnerBrain brain = o.AddComponent<OwnerBrain>();
        brain.cat = cat;
        brain.rig = rig;
        brain.chores = PlaceChores();
        return brain;
    }
}
