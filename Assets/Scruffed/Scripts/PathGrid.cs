using System;
using System.Collections.Generic;
using UnityEngine;

/// A small walkable grid with A* search, so the owner can find his way around the furniture.
public class PathGrid
{
    const float Cell = 0.15f;
    readonly int width, depth;
    readonly Vector2 origin;
    readonly bool[] blocked;

    public PathGrid(Vector2 min, Vector2 max, Func<Vector3, bool> isBlocked)
    {
        origin = min;
        width = Mathf.CeilToInt((max.x - min.x) / Cell);
        depth = Mathf.CeilToInt((max.y - min.y) / Cell);
        blocked = new bool[width * depth];
        for (int i = 0; i < blocked.Length; i++) blocked[i] = isBlocked(Center(i));
    }

    Vector3 Center(int i)
    {
        return new Vector3(origin.x + (i % width + 0.5f) * Cell, 0f, origin.y + (i / width + 0.5f) * Cell);
    }

    int Index(Vector3 p)
    {
        int x = Mathf.Clamp(Mathf.FloorToInt((p.x - origin.x) / Cell), 0, width - 1);
        int z = Mathf.Clamp(Mathf.FloorToInt((p.z - origin.y) / Cell), 0, depth - 1);
        return z * width + x;
    }

    /// The closest free cell, searched outwards in rings.
    int NearestFree(Vector3 p)
    {
        int start = Index(p);
        if (!blocked[start]) return start;
        int best = -1;
        float bestDistance = float.MaxValue;
        for (int i = 0; i < blocked.Length; i++)
        {
            if (blocked[i]) continue;
            Vector3 d = Center(i) - p;
            float distance = d.x * d.x + d.z * d.z;
            if (distance >= bestDistance) continue;
            bestDistance = distance;
            best = i;
        }
        return best;
    }

    /// True if someone can walk straight from a to b.
    bool Clear(Vector3 a, Vector3 b)
    {
        Vector3 d = b - a;
        int steps = Mathf.CeilToInt(d.magnitude / (Cell * 0.5f));
        for (int i = 0; i <= steps; i++)
            if (blocked[Index(a + d * (i / (float)Mathf.Max(steps, 1)))]) return false;
        return true;
    }

    /// Fills "path" with corner points from one place to another. Goals inside furniture move to the nearest free floor.
    public bool Find(Vector3 from, Vector3 to, List<Vector3> path)
    {
        path.Clear();
        int start = NearestFree(from), goal = NearestFree(to);
        if (start < 0 || goal < 0) return false;
        Vector3 target = Center(goal);

        float[] cost = new float[blocked.Length];
        int[] previous = new int[blocked.Length];
        bool[] done = new bool[blocked.Length];
        for (int i = 0; i < cost.Length; i++) cost[i] = float.MaxValue;
        List<int> open = new List<int> { start };
        cost[start] = 0f;
        previous[start] = -1;

        while (open.Count > 0)
        {
            int at = 0;
            float bestScore = float.MaxValue;
            for (int i = 0; i < open.Count; i++)
            {
                float score = cost[open[i]] + (Center(open[i]) - target).magnitude;
                if (score >= bestScore) continue;
                bestScore = score;
                at = i;
            }
            int cell = open[at];
            open[at] = open[open.Count - 1];
            open.RemoveAt(open.Count - 1);
            if (done[cell]) continue;
            done[cell] = true;
            if (cell == goal) break;

            int cx = cell % width, cz = cell / width;
            for (int dz = -1; dz <= 1; dz++)
                for (int dx = -1; dx <= 1; dx++)
                {
                    int x = cx + dx, z = cz + dz;
                    if ((dx == 0 && dz == 0) || x < 0 || z < 0 || x >= width || z >= depth) continue;
                    int next = z * width + x;
                    // No squeezing diagonally between two corners.
                    if (blocked[next] || done[next] || blocked[cz * width + x] || blocked[z * width + cx]) continue;
                    float total = cost[cell] + (dx != 0 && dz != 0 ? 1.4142f : 1f) * Cell;
                    if (total >= cost[next]) continue;
                    cost[next] = total;
                    previous[next] = cell;
                    open.Add(next);
                }
        }
        if (!done[goal]) return false;

        List<Vector3> cells = new List<Vector3>();
        for (int i = goal; i >= 0; i = previous[i]) cells.Add(Center(i));
        cells.Reverse();
        // Keep only the corners.
        int anchor = 0;
        for (int i = 2; i < cells.Count; i++)
        {
            if (Clear(cells[anchor], cells[i])) continue;
            anchor = i - 1;
            path.Add(cells[anchor]);
        }
        path.Add(cells[cells.Count - 1]);
        return true;
    }
}
