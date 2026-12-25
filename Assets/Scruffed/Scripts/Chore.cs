using UnityEngine;

/// Something the owner does around the house. He walks to this object, turns the way it faces and gets on with it.
public class Chore : MonoBehaviour
{
    public enum Pose { Stand, Crouch, Sit, Lie }

    public Pose pose;
    [Tooltip("What his hands do once he has arrived.")]
    public OwnerRig.Act act;
    [Tooltip("Sitting and lying only: where he ends up, in world space, and which way he faces there.")]
    public Vector3 seat;
    public float seatAngle;
    [Tooltip("Height of the cushion or mattress.")]
    public float seatHeight;
    [Tooltip("What he might say while doing this.")]
    public string[] lines = new string[0];

    public bool Settles { get { return pose == Pose.Sit || pose == Pose.Lie; } }
}
