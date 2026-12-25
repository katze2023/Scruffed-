using System.Collections.Generic;
using UnityEngine;

/// The owner. He only gets angry about what he sees or can work out, so a cat that is nowhere near the crime is innocent.
[RequireComponent(typeof(CharacterController))]
public class OwnerBrain : MonoBehaviour
{
    public enum State { Chores, Investigate, Chase, Search, Grab, Stumble, Holding, GettingUp }

    public CatController cat;
    public OwnerRig rig;
    [Tooltip("What he does while minding his own business.")]
    public Chore[] chores;
    [Tooltip("The outside corners of the house, for his mental map of it.")]
    public Vector2 houseMin, houseMax;

    [Header("Senses")]
    public float viewDistance = 8f;
    public float viewAngle = 62f;
    public float eyeHeight = 1.62f;
    [Tooltip("How far a crash carries, measured along the way he would have to walk.")]
    public float hearing = 11f;
    public float hearingAsleep = 4.5f;

    [Header("Speed")]
    public float walkSpeed = 1.15f;
    public float chaseSpeed = 2.3f;
    public float speedPerStar = 0.32f;
    public float grabRange = 0.95f;

    /// 0 to 100. Every 20 is one star.
    public float Heat { get; private set; }
    public int Stars { get { return Heat <= 0f ? 0 : Mathf.Min(5, Mathf.CeilToInt(Heat / 20f)); } }
    public State Mood { get; private set; }
    public bool SeesCat { get; private set; }
    /// Set by the medicine mission: he is after the cat for no apparent reason.
    public bool Hunting { get; private set; }
    /// 0 to 1: how close the cat is to wriggling free.
    public float Wriggle { get; private set; }

    static readonly string[] Heard = { "What was that?", "That sounded expensive.", "Please be the neighbours." };
    static readonly string[] Shrugs = { "Huh. Must have been the wind.", "I swear this shelf was full.", "I need more sleep." };
    static readonly string[] Accuses = { "YOU.", "I SAW that!", "We talked about this!", "Not again!" };
    static readonly string[] Lost = { "Pspsps. I have treats.", "Where did you go?", "I am not angry. I am disappointed. And angry." };
    static readonly string[] Finds = { "There you are.", "Tails do not fit behind curtains.", "I can hear you purring." };
    static readonly string[] Falls = { "My back!", "I am fine. I live here now.", "Who put a floor there?" };
    static readonly string[] Catches = { "Gotcha.", "Who is a good... no. You are not.", "Nice try, furball." };
    static readonly string[] Wakes = { "Whuh?", "What time is it?", "No. No no no." };
    static readonly string[] Gallops = { "It is three in the morning.", "Why is there a horse in my hallway?", "Every. Single. Night." };
    static readonly string[] Flinches = { "Whoa. Easy.", "Okay! Personal space!", "Who taught you that?" };
    static readonly string[] Rises = { "I JUST sat down.", "Every time. Every single time.", "Of course." };

    readonly List<Vector3> path = new List<Vector3>(), probe = new List<Vector3>();
    CharacterController body;
    AudioSource feet;
    AudioClip step;
    PathGrid grid;
    Vector3 goal, lastSeen, standing;
    Quaternion standingTurn;
    Chore chore, ordered;
    State pending;
    float settled;   // 0 on his feet, 1 fully seated or lying down
    float stateTime, waitTime, repath, unseenTime, innocentTime, fallTime, speed, fallSpeed, nextTrip, nextGrab, nextHint, nextMutter;
    float disturbed, noticedUntil, flinchUntil;
    Vector3 noticed;
    int searchesLeft;
    bool arrived, accused;

    void Awake()
    {
        body = GetComponent<CharacterController>();
        feet = GetComponent<AudioSource>();
        step = CatVoice.MakeClip("Step", SoundSynth.Thud());
        standing = transform.position;
        standingTurn = transform.rotation;
    }

    void Start()
    {
        grid = new PathGrid(houseMin, houseMax, IsFurniture);
        Go(State.Chores);
    }

    static bool IsFurniture(Vector3 p)
    {
        foreach (Collider c in Physics.OverlapCapsule(p + Vector3.up * 0.42f, p + Vector3.up * 1.5f, 0.24f))
            if (c.attachedRigidbody == null && !(c is CharacterController)) return true;
        return false;
    }

    /// Asleep people see nothing and hear little.
    public bool Asleep { get { return chore != null && chore.pose == Chore.Pose.Lie && settled > 0.9f && Mood == State.Chores; } }

    // ---------- What he knows ----------

    bool CanSee(Vector3 target)
    {
        if (Asleep) return false;
        Vector3 eye = transform.position + Vector3.up * Mathf.Lerp(eyeHeight, 1.2f, settled);
        Vector3 to = target - eye;
        if (to.magnitude > viewDistance) return false;
        Vector3 flat = new Vector3(to.x, 0f, to.z);
        // He notices anything right next to him, whichever way he faces.
        if (flat.magnitude > 1.1f && Vector3.Angle(transform.forward, flat) > viewAngle) return false;
        foreach (RaycastHit hit in Physics.RaycastAll(eye, to.normalized, to.magnitude - 0.1f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
            if (hit.rigidbody == null && hit.collider.transform != transform) return false;
        return true;
    }

    /// Called whenever something falls over.
    public void HearCrash(Vector3 where, int points)
    {
        if (grid == null || cat == null) return;
        bool caught = SeesCat && (cat.transform.position - where).magnitude < 2.6f;
        if (caught)
        {
            Accuse(points * 0.9f + 14f);
            return;
        }
        if (Mood == State.Chores || Mood == State.Investigate)
        {
            // Big crashes carry further. Walls and closed eyes help the cat.
            grid.Find(transform.position, where, probe);
            if (PathGrid.Length(transform.position, probe) > (Asleep ? hearingAsleep : hearing) + points * 0.06f) return;
            if (Mood == State.Chores) Say(Asleep ? Wakes : settled > 0.5f ? Rises : Heard);
            goal = where;
            Go(State.Investigate);
        }
    }

    /// Called for every footstep that is not a silent one. "radius" is how far it carries.
    public void HearCat(Vector3 where, float radius)
    {
        if (cat == null || cat.Held || SeesCat) return;
        float away = (where - transform.position).magnitude;
        if (away > radius * (Asleep ? 0.8f : 1f)) return;
        if (Asleep)
        {
            // Nobody sleeps through the midnight gallop for long.
            disturbed += 0.16f * (1f - away / radius);
            if (disturbed < 1f) return;
            disturbed = 0f;
            Say(Gallops);
            goal = where;
            Go(State.Investigate);
        }
        else if (Mood == State.Chores || Mood == State.Investigate)
        {
            noticed = where;
            noticedUntil = Time.time + 1.8f;
        }
        else if (Mood == State.Search || (Mood == State.Chase && unseenTime > 0.6f))
        {
            lastSeen = where;
            if (Mood == State.Search && (goal - where).magnitude > 1f) SetGoal(where);
        }
    }

    /// The cat hissed at him. It is four kilos, and it works every time.
    public void Flinch()
    {
        flinchUntil = Time.time + 0.7f;
        nextGrab = Time.time + 1.1f;
        if (Mood == State.Grab) Go(State.Chase);
        Say(Flinches);
    }

    void Accuse(float heat)
    {
        bool wasCalm = Stars < 2;
        Heat = Mathf.Min(100f, Mathf.Max(Heat, 21f) + heat);
        unseenTime = 0f;
        lastSeen = cat.transform.position;
        if (wasCalm) Say(Accuses);
        if (Mood == State.Chores || Mood == State.Investigate || Mood == State.Search) Go(State.Chase);
    }

    public void SetHunting(bool on)
    {
        Hunting = on;
        if (rig != null && rig.carried != null) rig.carried.SetActive(on);
        if (on)
        {
            Heat = Mathf.Max(Heat, 45f);
            lastSeen = cat.transform.position;
            Say(new[] { "Heeey, sweetie. Come here a second." });
            Go(State.Chase);
        }
        else Forgive();
    }

    public void Forgive()
    {
        Heat = 0f;
        SeesCat = false;
        if (Mood != State.Stumble) Go(State.Chores);
    }

    /// Missions can ask him to be somewhere.
    public void SendTo(Chore next)
    {
        ordered = next;
        if (Mood == State.Chores && chore != next) Go(State.Chores);
    }

    // ---------- Main loop ----------

    void Update()
    {
        float dt = Mathf.Min(Time.deltaTime, 0.05f);
        if (dt <= 0f || cat == null) return;
        stateTime += dt;

        SeesCat = !cat.Held && !cat.Hidden && CanSee(cat.transform.position + Vector3.up * 0.2f);
        if (SeesCat) lastSeen = cat.transform.position;
        UpdateHeat(dt);

        float wanted = 0f;
        float reach = 0f, fall = -1f;
        bool working = false;
        switch (Mood)
        {
            case State.Chores:
                if (chore == null) break;
                if (!arrived) wanted = Walk(walkSpeed * (ordered != null ? 1.7f : 1f));
                else if (chore.Settles) Settle(dt);
                else Face(transform.position + chore.transform.rotation * Vector3.forward, dt, 5f);
                working = arrived && (chore.pose == Chore.Pose.Stand || (chore.pose == Chore.Pose.Sit && chore.seatHeight > 0.48f));
                if (arrived && Time.time > nextMutter && chore.lines.Length > 0)
                {
                    nextMutter = Time.time + Random.Range(14f, 24f);
                    Say(chore.lines);
                }
                if (arrived && (waitTime -= dt) <= 0f) Go(State.Chores);
                if (SeesCat && Stars >= 2) Go(State.Chase);
                break;

            case State.GettingUp:
                settled = Mathf.MoveTowards(settled, 0f, dt / (chore.pose == Chore.Pose.Lie ? 1.9f : 0.8f));
                PlaceOnSeat();
                if (settled > 0f) break;
                body.enabled = true;
                Go(pending);
                break;

            case State.Investigate:
                wanted = Walk(walkSpeed * 1.5f);
                if (SeesCat && (cat.transform.position - goal).magnitude < 2.2f && (transform.position - goal).magnitude < 4f && !accused)
                {
                    accused = true;
                    Accuse(16f);   // found next to the mess
                }
                else if (arrived && (waitTime -= dt) <= 0f)
                {
                    Say(Shrugs);
                    Go(State.Chores);
                }
                break;

            case State.Chase:
                Follow(cat.Hidden ? lastSeen : (unseenTime < 1.2f ? cat.transform.position : lastSeen), dt);
                wanted = Walk(chaseSpeed + Stars * speedPerStar);
                Vector3 gap = cat.transform.position - transform.position;
                float height = gap.y;
                gap.y = 0f;
                if (SeesCat && gap.magnitude < grabRange && height < 1.75f && Time.time > nextGrab) Go(State.Grab);
                else if (unseenTime > 2.5f && (arrived || unseenTime > 6f))
                {
                    Say(Lost);
                    searchesLeft = 3;
                    Go(State.Search);
                }
                break;

            case State.Search:
                wanted = Walk(walkSpeed * 1.6f);
                if (SeesCat && Stars >= 1) Go(State.Chase);
                else if (arrived && (waitTime -= dt) <= 0f) CheckHidingSpot();
                if (Heat <= 0f) Go(State.Chores);
                break;

            case State.Grab:
                reach = Mathf.Clamp01(stateTime / 0.3f);
                Face(cat.transform.position, dt, 9f);
                if (stateTime > 0.36f && stateTime - dt <= 0.36f) TryCatch();
                if (Mood == State.Grab && stateTime > 0.95f)
                {
                    nextGrab = Time.time + 0.7f;
                    Go(State.Chase);
                }
                break;

            case State.Stumble:
                fall = stateTime / fallTime;
                wanted = fall < 0.18f ? speed : 0f;
                if (fall >= 1f) Go(Stars > 0 ? State.Chase : State.Chores);
                break;

            case State.Holding:
                Hold(dt);
                break;
        }

        disturbed = Mathf.MoveTowards(disturbed, 0f, dt * 0.03f);
        if (Time.time < flinchUntil) wanted = 0f;
        if (body.enabled) Move(wanted, dt);
        if (rig == null) return;
        bool lying = chore != null && chore.pose == Chore.Pose.Lie;
        rig.Sit = lying ? 0f : settled;
        rig.Lie = lying ? settled : 0f;
        rig.SeatHeight = chore != null ? chore.seatHeight : 0f;
        rig.Crouching = Mood == State.Chores && arrived && chore != null && chore.pose == Chore.Pose.Crouch;
        float yaw = 0f, pitch = 6f;
        if (SeesCat || Mood == State.Holding)
        {
            Vector3 to = Quaternion.Inverse(transform.rotation) * (cat.transform.position - transform.position);
            yaw = Mathf.Clamp(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, -70f, 70f);
            pitch = Mathf.Clamp(Mathf.Atan2(eyeHeight - to.y, new Vector2(to.x, to.z).magnitude) * Mathf.Rad2Deg * 0.7f, -10f, 42f);
        }
        else if (Time.time < noticedUntil)   // what was that?
        {
            Vector3 to = Quaternion.Inverse(transform.rotation) * (noticed - transform.position);
            yaw = Mathf.Clamp(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, -75f, 75f);
        }
        else if (Mood == State.Search || Mood == State.Investigate) yaw = Mathf.Sin(Time.time * 1.8f) * 48f;
        rig.Animate(dt, speed, reach, fall, Mood == State.Holding, working, yaw, pitch);
        if (rig.Stepped && feet != null) feet.PlayOneShot(step, 0.1f + speed * 0.06f);
    }

    void UpdateHeat(float dt)
    {
        unseenTime = SeesCat ? 0f : unseenTime + dt;
        if (Hunting)
        {
            Heat = Mathf.Max(Heat, 45f);
            // He always has a rough idea of where the cat went.
            if (Time.time > nextHint)
            {
                nextHint = Time.time + 7f;
                if (!SeesCat && !cat.Hidden) lastSeen = cat.transform.position;
                if (Mood == State.Chores || (Mood == State.Search && !cat.Hidden)) Go(State.Chase);
            }
            return;
        }
        if (Heat <= 0f || Mood == State.Holding) return;

        // Sitting perfectly still and looking innocent works, but only for small crimes.
        innocentTime = SeesCat && cat.Speed < 0.1f && Stars <= 1 ? innocentTime + dt : 0f;
        if (unseenTime > 3f) Heat -= (cat.Hidden ? 9f : 4.5f) * dt;
        else if (innocentTime > 1.5f) Heat -= 7f * dt;
        if (Heat > 0f) return;
        Heat = 0f;
        if (GameManager.Instance != null) GameManager.Instance.OnGotAway();
        if (Mood == State.Chase || Mood == State.Search) Go(State.Chores);
    }

    void Go(State next)
    {
        if (settled > 0f)
        {
            // Nobody chases a cat sitting down.
            pending = next;
            Mood = State.GettingUp;
            stateTime = 0f;
            return;
        }
        Mood = next;
        stateTime = 0f;
        arrived = false;
        repath = 0f;
        accused = false;
        waitTime = Random.Range(1.4f, 2.4f);
        if (next == State.Chores) NextChore();
        else if (next == State.Investigate) SetGoal(goal);
        else if (next == State.Search) SetGoal(lastSeen);
    }

    void NextChore()
    {
        if (chores == null || chores.Length == 0) return;
        Chore last = chore;
        chore = ordered;
        ordered = null;
        while (chore == null || (chore == last && chores.Length > 1)) chore = chores[Random.Range(0, chores.Length)];
        waitTime = chore.Settles ? Random.Range(16f, 28f) : Random.Range(6f, 11f);
        nextMutter = Time.time + Random.Range(3f, 7f);
        SetGoal(chore.transform.position);
    }

    // ---------- Chairs and beds ----------

    void Settle(float dt)
    {
        if (settled <= 0f)
        {
            standing = transform.position;
            standingTurn = transform.rotation;
            body.enabled = false;
        }
        settled = Mathf.MoveTowards(settled, 1f, dt / (chore.pose == Chore.Pose.Lie ? 2.2f : 1.1f));
        PlaceOnSeat();
    }

    /// Slides him between where he stood and the seat.
    void PlaceOnSeat()
    {
        float t = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(settled * 1.6f));
        Vector3 p = Vector3.Lerp(standing, chore.seat, t);
        transform.position = new Vector3(p.x, standing.y, p.z);
        transform.rotation = Quaternion.Slerp(standingTurn, Quaternion.Euler(0f, chore.seatAngle, 0f), t);
        speed = 0f;
    }

    /// Looks into nearby hiding spots. He is thorough, but not perfect.
    void CheckHidingSpot()
    {
        HidingSpot inside = HidingSpot.At(cat.transform.position);
        if (inside != null && (inside.transform.position - transform.position).magnitude < 1.3f && Random.value < 0.6f)
        {
            Say(Finds);
            cat.Reveal();
            unseenTime = 0f;
            lastSeen = cat.transform.position;
            Heat = Mathf.Max(Heat, 30f);
            Go(State.Chase);
            return;
        }
        if (searchesLeft-- <= 0 || HidingSpot.All.Count == 0)
        {
            if (Stars <= 2 && !Hunting) Go(State.Chores);
            else searchesLeft = 2;
            return;
        }
        waitTime = Random.Range(1f, 1.8f);
        // The spots closest to where the cat was last seen come first.
        HidingSpot best = null;
        float bestScore = float.MaxValue;
        foreach (HidingSpot s in HidingSpot.All)
        {
            float score = (s.transform.position - lastSeen).magnitude + Random.Range(0f, 3.5f) + ((s.transform.position - transform.position).magnitude < 1.3f ? 9f : 0f);
            if (score >= bestScore) continue;
            bestScore = score;
            best = s;
        }
        SetGoal(best.transform.position);
    }

    // ---------- Catching ----------

    void TryCatch()
    {
        Vector3 to = cat.transform.position - transform.position;
        float height = to.y;
        to.y = 0f;
        if (to.magnitude > grabRange * 0.92f || height > 1.9f || Vector3.Angle(transform.forward, to) > 55f) return;
        Wriggle = 0f;
        cat.PickUp();
        Go(State.Holding);
        CatCamera.Shake(0.35f);
        Say(Catches);
        if (GameManager.Instance != null) GameManager.Instance.OnPickedUp();
    }

    void Hold(float dt)
    {
        Transform hand = rig != null ? rig.Find("Index2R") : null;
        Vector3 grip = hand != null ? hand.position : transform.position + transform.forward * 0.5f + Vector3.up * 1.35f;
        Wriggle = Mathf.Max(0f, Wriggle - dt * 0.28f);
        if (GameInput.Jump()) Wriggle += 0.13f;
        cat.Dangle(grip, transform.rotation, Mathf.Clamp01(Wriggle), dt);

        if (Wriggle >= 1f)
        {
            cat.Drop(transform.forward * -1.5f + transform.right * 2.6f + Vector3.up * 3.2f);
            Heat = Mathf.Min(100f, Heat + 12f);
            Trip(1.3f, null);
            if (GameManager.Instance != null) GameManager.Instance.OnWriggledFree();
        }
        else if (stateTime > 3.4f)
        {
            cat.Drop(Vector3.zero);
            Heat = 0f;
            Go(State.Chores);
            if (GameManager.Instance != null) GameManager.Instance.OnScruffed();
        }
    }

    void Trip(float seconds, string[] lines)
    {
        nextTrip = Time.time + 7f;
        fallTime = seconds;
        Go(State.Stumble);
        if (lines != null) Say(lines);
    }

    // Running into things on the floor sends them flying, and sometimes him too.
    void OnControllerColliderHit(ControllerColliderHit hit)
    {
        Rigidbody rb = hit.collider.attachedRigidbody;
        if (rb == null || rb.isKinematic) return;
        Vector3 away = new Vector3(hit.moveDirection.x, 0.15f, hit.moveDirection.z);
        rb.AddForceAtPosition(away * 26f * Time.deltaTime, hit.point, ForceMode.Impulse);
        if (speed < 2.4f || Mood == State.Stumble || Time.time < nextTrip) return;
        nextTrip = Time.time + 1f;
        if (Random.value > 0.45f) return;
        Trip(2.4f, Falls);
        CatCamera.Shake(0.5f);
        if (GameManager.Instance != null) GameManager.Instance.OnOwnerFell(transform.position);
    }

    // ---------- Walking ----------

    void SetGoal(Vector3 p)
    {
        goal = p;
        arrived = false;
        if (grid != null) grid.Find(transform.position, p, path);
    }

    void Follow(Vector3 p, float dt)
    {
        repath -= dt;
        if (repath > 0f) return;
        repath = 0.25f;
        SetGoal(p);
    }

    /// Steers along the path and returns the speed he wants to go.
    float Walk(float pace)
    {
        while (path.Count > 0)
        {
            Vector3 to = path[0] - transform.position;
            to.y = 0f;
            if (to.magnitude > 0.16f)
            {
                Face(path[0], Time.deltaTime, 7f);
                // Slow down for sharp turns.
                return pace * Mathf.Lerp(0.25f, 1f, Mathf.InverseLerp(110f, 25f, Vector3.Angle(transform.forward, to)));
            }
            path.RemoveAt(0);
        }
        arrived = true;
        return 0f;
    }

    void Face(Vector3 p, float dt, float rate)
    {
        Vector3 to = p - transform.position;
        to.y = 0f;
        if (to.sqrMagnitude > 0.0004f)
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(to), 1f - Mathf.Exp(-rate * dt));
    }

    void Move(float wanted, float dt)
    {
        speed = Mathf.MoveTowards(speed, wanted, (wanted > speed ? 5f : 9f) * dt);
        fallSpeed = body.isGrounded ? -1f : fallSpeed - 12f * dt;
        body.Move((transform.forward * speed + Vector3.up * fallSpeed) * dt);
    }

    static void Say(string[] lines)
    {
        if (GameManager.Instance != null) GameManager.Instance.Say(lines[Random.Range(0, lines.Length)]);
    }
}
