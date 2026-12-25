using System.Collections.Generic;
using UnityEngine;

/// Free roam until the cat steps into a marker, then one mission at a time.
public class MissionDirector : MonoBehaviour
{
    class Mission
    {
        public string title, objective, passed;
        public string[] targets = new string[0];
        public float timeLimit;      // 0 means no limit
        public bool survive;         // the timer running out is a win
        public bool loseOwner;       // has to shake off the owner afterwards
        public int reward;
        public int chore;            // 1: the owner is at his desk, 2: he is asleep
        public Vector3 marker;
        public bool done;
    }

    public OwnerBrain owner;
    public CatController cat;
    public Transform marker;
    public Chore deskChore, bedChore;

    readonly List<Mission> missions = new List<Mission>
    {
        new Mission { title = "The Vase Job", objective = "Smash Grandma's vase", targets = new[] { "Grandma's vase" }, loseOwner = true, reward = 200,
            passed = "It was ugly anyway.", marker = new Vector3(-0.6f, 0f, 1.5f) },
        new Mission { title = "Rude Awakening", objective = "Get the owner out of bed", targets = new[] { "Alarm clock", "Bedside lamp", "Glass of water" }, chore = 2,
            timeLimit = 90f, reward = 300, passed = "It is five in the morning. Breakfast time.", marker = new Vector3(-3.3f, 0f, -4.3f) },
        new Mission { title = "Breakfast Heist", objective = "Knock over the cereal, the mug and the cookie jar", targets = new[] { "Cereal box", "Coffee mug", "Cookie jar" },
            timeLimit = 75f, reward = 250, passed = "Nobody eats until the cat eats.", marker = new Vector3(2.0f, 0f, 1.2f) },
        new Mission { title = "Conference Call", objective = "Clear the desk while he is on a call", targets = new[] { "Monitor", "Keyboard", "Work mug", "Desk lamp" }, chore = 1,
            timeLimit = 100f, loseOwner = true, reward = 350, passed = "You are on mute. He is not.", marker = new Vector3(3.65f, 0f, -4.3f) },
        // The cat is not told what this one is about.
        new Mission { title = "Something Is Up", objective = "The owner is acting strange. Stay out of reach", timeLimit = 60f, survive = true, reward = 400,
            passed = "It was medicine. It is always medicine.", marker = new Vector3(0f, 0f, -4.3f) },
        new Mission { title = "Scorched Earth", objective = "Leave nothing standing", targets = new[] { "*" }, reward = 1000,
            passed = "There is nothing left to break.", marker = new Vector3(0.2f, 0f, -0.4f) },
    };

    Mission offered, active;
    bool targetsDone;
    float clock;

    public string Title { get { return active != null ? active.title : null; } }
    public bool HasMarker { get { return offered != null; } }
    /// Seconds left, or a negative number without a time limit.
    public float TimeLeft { get { return active != null && active.timeLimit > 0f ? Mathf.Max(0f, active.timeLimit - clock) : -1f; } }

    public string Objective
    {
        get
        {
            if (active == null) return offered != null ? "Find the glowing marker" : "Free roam";
            if (targetsDone && active.loseOwner) return "Lose the owner";
            int left = Remaining(active);
            return active.targets.Length > 1 || (left > 1) ? active.objective + " (" + left + " left)" : active.objective;
        }
    }

    void Start() { Offer(); }

    int Remaining(Mission m)
    {
        GameManager game = GameManager.Instance;
        if (m.targets.Length == 1 && m.targets[0] == "*") return game.Total - game.Toppled;
        int left = 0;
        foreach (string t in m.targets)
            if (!game.IsToppled(t)) left++;
        return left;
    }

    /// Shows the marker of the next mission that is still possible.
    void Offer()
    {
        offered = null;
        foreach (Mission m in missions)
        {
            if (m.done || (m.targets.Length > 0 && Remaining(m) < m.targets.Length)) continue;
            offered = m;
            break;
        }
        if (marker == null) return;
        marker.gameObject.SetActive(offered != null);
        if (offered != null) marker.position = offered.marker;
    }

    void Update()
    {
        if (cat == null || GameManager.Instance == null) return;
        if (active == null)
        {
            if (offered == null) return;
            if (marker != null)
            {
                float pulse = 1f + Mathf.Sin(Time.time * 3f) * 0.06f;
                marker.localScale = new Vector3(pulse, 1f, pulse);
            }
            // Something may have been knocked over in the meantime.
            if (offered.targets.Length > 0 && Remaining(offered) < offered.targets.Length) Offer();
            else if ((cat.transform.position - offered.marker).magnitude < 0.55f && !cat.Held) Begin();
            return;
        }

        clock += Time.deltaTime;
        bool timeUp = active.timeLimit > 0f && clock >= active.timeLimit;
        if (active.survive)
        {
            if (timeUp) Finish(true, active.passed);
            return;
        }
        targetsDone = targetsDone || Remaining(active) <= 0;
        if (targetsDone && (!active.loseOwner || owner == null || owner.Stars == 0)) Finish(true, active.passed);
        else if (timeUp && !targetsDone) Finish(false, "Too slow. You stopped to lick something.");
    }

    void Begin()
    {
        active = offered;
        offered = null;
        clock = 0f;
        targetsDone = false;
        if (marker != null) marker.gameObject.SetActive(false);
        GameManager.Instance.Banner(active.title, active.objective, false, 3f);
        if (active.survive && owner != null) owner.SetHunting(true);
        Chore chore = active.chore == 1 ? deskChore : active.chore == 2 ? bedChore : null;
        if (chore != null && owner != null) owner.SendTo(chore);
    }

    void Finish(bool passed, string line)
    {
        Mission m = active;
        active = null;
        if (m.survive && owner != null) owner.SetHunting(false);
        if (passed)
        {
            m.done = true;
            GameManager.Instance.AddTreats(m.reward);
            GameManager.Instance.Banner("MISSION PASSED", line + "   +" + m.reward + " treats", false, 4.5f);
        }
        else GameManager.Instance.Banner("MISSION FAILED", line, true, 4f);
        Offer();
    }

    /// Returns true if a mission was running and is now lost.
    public bool OnScruffed()
    {
        if (active == null) return false;
        bool medicine = active.survive;
        Finish(false, medicine ? "It was medicine. It tasted like betrayal." : "Carried away in the middle of the job.");
        return true;
    }
}
