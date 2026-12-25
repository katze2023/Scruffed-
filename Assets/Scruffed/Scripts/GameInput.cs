using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

/// Reads keyboard and mouse in one place. This is the only file to touch when rebinding keys.
public static class GameInput
{
#if ENABLE_INPUT_SYSTEM
    static Keyboard Keys { get { return Keyboard.current; } }
    static Mouse Pointer { get { return Mouse.current; } }

    public static Vector2 Move()
    {
        if (Keys == null) return Vector2.zero;
        Vector2 v = Vector2.zero;
        if (Keys.wKey.isPressed || Keys.upArrowKey.isPressed) v.y += 1f;
        if (Keys.sKey.isPressed || Keys.downArrowKey.isPressed) v.y -= 1f;
        if (Keys.dKey.isPressed || Keys.rightArrowKey.isPressed) v.x += 1f;
        if (Keys.aKey.isPressed || Keys.leftArrowKey.isPressed) v.x -= 1f;
        return Vector2.ClampMagnitude(v, 1f);
    }
    public static Vector2 Look() { return Pointer == null ? Vector2.zero : Pointer.delta.ReadValue() * 0.05f; }
    public static bool Run() { return Keys != null && Keys.leftShiftKey.isPressed; }
    public static bool Jump() { return Keys != null && Keys.spaceKey.wasPressedThisFrame; }
    public static bool Meow() { return Keys != null && Keys.qKey.wasPressedThisFrame; }
    public static bool Sneak() { return Keys != null && Keys.cKey.wasPressedThisFrame; }
    public static bool Restart() { return Keys != null && Keys.rKey.wasPressedThisFrame; }
    public static bool Cancel() { return Keys != null && Keys.escapeKey.wasPressedThisFrame; }
    public static bool Swipe() { return Pointer != null && Pointer.leftButton.wasPressedThisFrame; }
#else
    public static Vector2 Move()
    {
        return Vector2.ClampMagnitude(new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical")), 1f);
    }
    public static Vector2 Look() { return new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y")); }
    public static bool Run() { return Input.GetKey(KeyCode.LeftShift); }
    public static bool Jump() { return Input.GetKeyDown(KeyCode.Space); }
    public static bool Meow() { return Input.GetKeyDown(KeyCode.Q); }
    public static bool Sneak() { return Input.GetKeyDown(KeyCode.C); }
    public static bool Restart() { return Input.GetKeyDown(KeyCode.R); }
    public static bool Cancel() { return Input.GetKeyDown(KeyCode.Escape); }
    public static bool Swipe() { return Input.GetMouseButtonDown(0); }
#endif
}
