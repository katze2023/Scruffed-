using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// Camera and image settings for the Universal Render Pipeline. RoomBuilder calls this if URP is installed.
public static class UrpLook
{
    public static void Apply(GameObject cam, string profilePath)
    {
        UniversalAdditionalCameraData data = cam.GetComponent<Camera>().GetUniversalAdditionalCameraData();
        data.renderPostProcessing = true;
        data.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
        data.antialiasingQuality = AntialiasingQuality.High;

        // The room is small, so spend the whole shadow map on it.
        UniversalRenderPipelineAsset pipeline = UniversalRenderPipeline.asset;
        if (pipeline != null)
        {
            pipeline.shadowDistance = 16f;
            pipeline.msaaSampleCount = 4;
            pipeline.supportsHDR = true;
            EditorUtility.SetDirty(pipeline);
        }

        AssetDatabase.DeleteAsset(profilePath);
        VolumeProfile profile = ScriptableObject.CreateInstance<VolumeProfile>();
        AssetDatabase.CreateAsset(profile, profilePath);

        Tonemapping tone = Add<Tonemapping>(profile);
        tone.mode.Override(TonemappingMode.ACES);
        ColorAdjustments color = Add<ColorAdjustments>(profile);
        color.postExposure.Override(0.35f);
        color.contrast.Override(6f);
        color.saturation.Override(4f);
        Bloom bloom = Add<Bloom>(profile);
        bloom.threshold.Override(1.05f);
        bloom.intensity.Override(0.35f);
        bloom.scatter.Override(0.65f);
        Vignette vignette = Add<Vignette>(profile);
        vignette.intensity.Override(0.2f);
        vignette.smoothness.Override(0.5f);
        AssetDatabase.SaveAssets();

        Volume volume = new GameObject("Look").AddComponent<Volume>();
        volume.isGlobal = true;
        volume.sharedProfile = profile;
    }

    static T Add<T>(VolumeProfile profile) where T : VolumeComponent
    {
        T part = profile.Add<T>(false);
        part.name = typeof(T).Name;
        AssetDatabase.AddObjectToAsset(part, profile);
        return part;
    }
}
