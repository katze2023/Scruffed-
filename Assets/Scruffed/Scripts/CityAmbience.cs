using UnityEngine;

/// The city never sleeps, unlike the cat. Quiet traffic with a distant horn now and then.
[RequireComponent(typeof(AudioSource))]
public class CityAmbience : MonoBehaviour
{
    public float volume = 0.12f;

    AudioSource source;
    AudioClip horn;
    float nextHorn;

    void Start()
    {
        source = GetComponent<AudioSource>();
        source.clip = CatVoice.MakeClip("Traffic", SoundSynth.Traffic());
        source.loop = true;
        source.spatialBlend = 0f;
        source.volume = volume;
        source.Play();
        horn = CatVoice.MakeClip("Horn", SoundSynth.Horn());
        nextHorn = Time.time + Random.Range(8f, 20f);
    }

    void Update()
    {
        if (Time.time < nextHorn) return;
        nextHorn = Time.time + Random.Range(12f, 45f);
        source.PlayOneShot(horn, Random.Range(0.1f, 0.35f));
    }
}
