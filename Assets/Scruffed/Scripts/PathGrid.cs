using System;
using System.Collections.Generic;
using UnityEngine;

/// A small walkable grid with A* search, so the owner can find his way around the furniture.
public class PathGrid
{
    const float Cell = 0.15f;
    readonly int width, depth;
    readonly Vector2 origin;
    readonly bool[] blocked, done;
    readonly float[] cost;
    readonly int[] previous;
    // Open cells as a binary heap, cheapest first.
    readonly List<int> heap = new List<int>();
    readonly List<float> scores = new List<float>();

    public PathGrid(Vector2 min, Vector2 max, Func<Vector3, bool> isBlocked)
    {
        origin = min;
        width = Mathf.CeilToInt((max.x - min.x) / Cell);
        depth = Mathf.CeilToInt((max.y - min.y) / Cell);
        blocked = new bool[width * depth];
        for (int i = 0; i < blocked.Length; i++) blocked[i] = isBlocked(Center(i));
        CloseOffPockets();
        done = new bool[blocked.Length];
        cost = new float[blocked.Length];
        previous = new int[blocked.Length];
    }

    /// Gaps behind furniture that nobody can walk to would only confuse the search, so everything outside the largest area is blocked.
    void CloseOffPockets()
    {
        int[] area = new int[blocked.Length];
        int areas = 0, largest = 0, largestSize = 0;
        Stack<int> open = new Stack<int>();
        for (int i = 0; i < blocked.Length; i++)
        {
            if (blocked[i] || area[i] != 0) continue;
            int size = 0;
            area[i] = ++areas;
            open.Push(i);
            while (open.Count > 0)
            {
                int cell = open.Pop(), x = cell % width, z = cell / width;
                size++;
                if (x > 0) Visit(cell - 1, area, areas, open);
                if (x < width - 1) Visit(cell + 1, area, areas, open);
                if (z > 0) Visit(cell - width, area, areas, open);
                if (z < depth - 1) Visit(cell + width, area, areas, open);
            }
            if (size <= largestSize) continue;
            largestSize = size;
            largest = areas;
        }
        for (int i = 0; i < blocked.Length; i++) blocked[i] = area[i] != largest;
    }

    void Visit(int cell, int[] area, int label, Stack<int> open)
    {
        if (blocked[cell] || area[cell] != 0) return;
        area[cell] = label;
        open.Push(cell);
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

    void Push(int cell, float score)
    {
        heap.Add(cell);
        scores.Add(score);
        int i = heap.Count - 1;
        while (i > 0 && scores[(i - 1) / 2] > scores[i])
        {
            Swap(i, (i - 1) / 2);
            i = (i - 1) / 2;
        }
    }

    int Pop()
    {
        int top = heap[0], last = heap.Count - 1;
        Swap(0, last);
        heap.RemoveAt(last);
        scores.RemoveAt(last);
        for (int i = 0; ;)
        {
            int child = i * 2 + 1;
            if (child >= last) return top;
            if (child + 1 < last && scores[child + 1] < scores[child]) child++;
            if (scores[i] <= scores[child]) return top;
            Swap(i, child);
            i = child;
        }
    }

    void Swap(int a, int b)
    {
        int cell = heap[a];
        heap[a] = heap[b];
        heap[b] = cell;
        float score = scores[a];
        scores[a] = scores[b];
        scores[b] = score;
    }

    /// Length of a path in metres, from a starting point.
    public static float Length(Vector3 from, List<Vector3> path)
    {
        float total = 0f;
        foreach (Vector3 p in path)
        {
            total += (p - from).magnitude;
            from = p;
        }
        return total;
    }

    /// Fills "path" with corner points from one place to another. Goals inside furniture move to the nearest free floor.
    public bool Find(Vector3 from, Vector3 to, List<Vector3> path)
    {
        path.Clear();
        int start = NearestFree(from), goal = NearestFree(to);
        if (start < 0 || goal < 0) return false;
        Vector3 target = Center(goal);

        for (int i = 0; i < cost.Length; i++)
        {
            cost[i] = float.MaxValue;
            done[i] = false;
        }
        heap.Clear();
        scores.Clear();
        cost[start] = 0f;
        previous[start] = -1;
        Push(start, 0f);

        while (heap.Count > 0)
        {
            int cell = Pop();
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
                    Push(next, total + (Center(next) - target).magnitude);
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
