using System;

/// Placeholder sounds generated in code, so no audio files are needed yet. To be replaced with recordings.
public static class SoundSynth
{
    public const int SampleRate = 44100;

    static double Smooth(double a, double b, double t)
    {
        t = Math.Max(0.0, Math.Min(1.0, t));
        t = t * t * (3.0 - 2.0 * t);
        return a + (b - a) * t;
    }

    static double Peak(double f, double center, double width)
    {
        double x = (f - center) / width;
        return 1.0 / (1.0 + x * x);
    }

    /// "Mee-ow": the mouth starts closed, opens wide, then closes again.
    public static float[] Meow()
    {
        double duration = 0.75;
        int n = (int)(duration * SampleRate);
        float[] data = new float[n];
        const int harmonics = 14;
        double phase = 0.0;
        for (int i = 0; i < n; i++)
        {
            double t = (double)i / n;
            double pitch = t < 0.35 ? Smooth(430, 720, t / 0.35) : Smooth(720, 380, (t - 0.35) / 0.65);
            pitch *= 1.0 + 0.012 * Math.Sin(2 * Math.PI * 7.0 * t * duration);
            phase += 2 * Math.PI * pitch / SampleRate;

            double f1 = t < 0.4 ? Smooth(350, 1000, t / 0.4) : Smooth(1000, 420, (t - 0.55) / 0.45);
            double f2 = t < 0.4 ? Smooth(2500, 1700, t / 0.4) : Smooth(1700, 900, (t - 0.55) / 0.45);

            double total = 0.0;
            for (int k = 1; k <= harmonics; k++)
            {
                double f = pitch * k;
                double g = Peak(f, f1, 260) + 0.7 * Peak(f, f2, 320) + 0.12 * Peak(f, 3800, 600);
                total += Math.Sin(phase * k) * g / Math.Sqrt(k);
            }
            double envelope = Smooth(0, 1, t / 0.12) * Smooth(1, 0, (t - 0.6) / 0.4);
            data[i] = (float)(total * envelope);
        }
        return NormalizePeak(data, 0.8f);
    }

    public static float[] Shatter()
    {
        int n = (int)(0.6 * SampleRate);
        float[] data = new float[n];
        Random r = new Random(7);
        double[] freqs = new double[12], starts = new double[12], decays = new double[12];
        for (int j = 0; j < 12; j++)
        {
            freqs[j] = 2200 + r.NextDouble() * 6000;
            starts[j] = j < 4 ? 0.0 : r.NextDouble() * 0.25;
            decays[j] = 14 + r.NextDouble() * 22;
        }
        for (int i = 0; i < n; i++)
        {
            double s = (double)i / SampleRate;
            double x = (r.NextDouble() * 2 - 1) * Math.Exp(-s * 38) * 1.6;
            for (int j = 0; j < 12; j++)
                if (s >= starts[j]) x += Math.Sin(2 * Math.PI * freqs[j] * (s - starts[j])) * Math.Exp(-(s - starts[j]) * decays[j]) * 0.4;
            data[i] = (float)x;
        }
        return NormalizePeak(data, 0.7f);
    }

    public static float[] Thud()
    {
        int n = (int)(0.16 * SampleRate);
        float[] data = new float[n];
        Random r = new Random(3);
        double phase = 0.0;
        for (int i = 0; i < n; i++)
        {
            double s = (double)i / SampleRate;
            phase += 2 * Math.PI * (90 + 120 * Math.Exp(-s * 45)) / SampleRate;
            data[i] = (float)(Math.Sin(phase) * Math.Exp(-s * 28) + (r.NextDouble() * 2 - 1) * Math.Exp(-s * 130) * 0.4);
        }
        return NormalizePeak(data, 0.7f);
    }

    /// One syllable of a grown man who has had enough: a, e, i, o or u.
    public static float[] Vowel(int which)
    {
        double[,] formants = { { 730, 1090, 2440 }, { 530, 1840, 2480 }, { 300, 2250, 2950 }, { 550, 850, 2410 }, { 330, 900, 2240 } };
        double duration = 0.15, phase = 0.0;
        int n = (int)(duration * SampleRate);
        float[] data = new float[n];
        for (int i = 0; i < n; i++)
        {
            double t = (double)i / n, pitch = Smooth(124, 108, t);
            phase += 2 * Math.PI * pitch / SampleRate;
            double total = 0.0;
            for (int k = 1; k <= 28; k++)
            {
                double f = pitch * k, g = 0.02 + Peak(f, formants[which, 0], 90) + 0.6 * Peak(f, formants[which, 1], 110) + 0.3 * Peak(f, formants[which, 2], 160);
                total += Math.Sin(phase * k) * g / Math.Sqrt(k);
            }
            data[i] = (float)(total * Smooth(0, 1, t / 0.14) * Smooth(1, 0, (t - 0.5) / 0.5));
        }
        return NormalizePeak(data, 0.7f);
    }

    /// Air pressed through teeth.
    public static float[] Hiss()
    {
        int n = (int)(0.95 * SampleRate);
        float[] data = new float[n];
        Random r = new Random(21);
        double low = 0.0, lower = 0.0;
        for (int i = 0; i < n; i++)
        {
            double s = (double)i / SampleRate, x = r.NextDouble() * 2 - 1;
            low += (x - low) * 0.62;
            lower += (low - lower) * 0.16;
            double envelope = Smooth(0, 1, s / 0.05) * Smooth(1, 0, (s - 0.45) / 0.5) * (0.85 + 0.15 * Math.Sin(2 * Math.PI * 31 * s));
            data[i] = (float)((low - lower) * envelope);
        }
        return NormalizePeak(data, 0.75f);
    }

    /// One claw on a wooden floor.
    public static float[] Tick()
    {
        int n = (int)(0.035 * SampleRate);
        float[] data = new float[n];
        Random r = new Random(5);
        for (int i = 0; i < n; i++)
        {
            double s = (double)i / SampleRate;
            data[i] = (float)(Math.Sin(2 * Math.PI * 2600 * s) * Math.Exp(-s * 260) * 0.6 + Math.Sin(2 * Math.PI * 940 * s) * Math.Exp(-s * 190) + (r.NextDouble() * 2 - 1) * Math.Exp(-s * 420) * 0.8);
        }
        return NormalizePeak(data, 0.6f);
    }

    /// Eighteen claws that all want to be somewhere else.
    public static float[] Scrabble()
    {
        int n = (int)(0.62 * SampleRate);
        float[] data = new float[n], tick = Tick();
        Random r = new Random(9);
        for (double at = 0.0; at < 0.55; at += 0.012 + r.NextDouble() * 0.02)
        {
            int start = (int)(at * SampleRate);
            float loud = (float)((0.35 + 0.65 * r.NextDouble()) * Smooth(1, 0.2, (at - 0.3) / 0.25));
            double pitch = 0.8 + r.NextDouble() * 0.5;
            for (int i = 0; start + i < n && i * pitch < tick.Length; i++) data[start + i] += tick[(int)(i * pitch)] * loud;
        }
        return NormalizePeak(data, 0.6f);
    }

    /// Ten seconds of far-off traffic that loops without a seam.
    public static float[] Traffic()
    {
        int n = 10 * SampleRate, fade = SampleRate;
        float[] raw = new float[n + fade], data = new float[n];
        Random r = new Random(11);
        double low = 0.0, lower = 0.0;
        for (int i = 0; i < raw.Length; i++)
        {
            double s = (double)i / SampleRate;
            double swell = 0.7 + 0.3 * Math.Sin(2 * Math.PI * s / 10.0 * 3) * Math.Sin(2 * Math.PI * s / 10.0);
            low += ((r.NextDouble() * 2 - 1) - low) * 0.035;
            lower += (low - lower) * 0.02;
            raw[i] = (float)((lower * 6 + low * 0.5) * swell);
        }
        for (int i = 0; i < n; i++)
        {
            // Blend the overhang into the start so the end runs into the beginning.
            float t = i < fade ? (float)i / fade : 1f;
            data[i] = raw[i] * t + (i < fade ? raw[n + i] * (1f - t) : 0f);
        }
        float max = 0.0001f;
        for (int i = 0; i < n; i++) max = Math.Max(max, Math.Abs(data[i]));
        for (int i = 0; i < n; i++) data[i] *= 0.7f / max;
        return data;
    }

    /// Someone's horn, several blocks away.
    public static float[] Horn()
    {
        int n = (int)(0.9 * SampleRate);
        float[] data = new float[n];
        double soft = 0.0;
        for (int i = 0; i < n; i++)
        {
            double s = (double)i / SampleRate, x = 0.0;
            for (int k = 1; k <= 6; k++) x += (Math.Sin(2 * Math.PI * 392 * k * s) + Math.Sin(2 * Math.PI * 494 * k * s)) / k;
            double envelope = Smooth(0, 1, s / 0.03) * Smooth(1, 0, (s - 0.35) / 0.5) * (s < 0.35 ? 1.0 : 0.5);
            soft += (x * envelope - soft) * 0.08;
            data[i] = (float)soft;
        }
        return NormalizePeak(data, 0.6f);
    }

    static float[] NormalizePeak(float[] data, float peak)
    {
        float max = 0.0001f;
        for (int i = 0; i < data.Length; i++) max = Math.Max(max, Math.Abs(data[i]));
        for (int i = 0; i < data.Length; i++) data[i] = data[i] / max * peak;
        int fade = Math.Min(200, data.Length);
        for (int i = 0; i < fade; i++) data[data.Length - 1 - i] *= (float)i / fade;   // avoids a click at the end
        return data;
    }
}
