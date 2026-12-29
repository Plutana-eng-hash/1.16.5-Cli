using System.Diagnostics;
using System.Runtime.InteropServices;

namespace PlutanaLauncher;

// SDL GameController provides a common semantic layout for XInput, Xbox,
// DualShock 4 and DualSense devices. The bundled, current SDL mapping database
// is loaded before enumeration so raw PlayStation axes never masquerade as mouse axes.
internal sealed class ControllerService : IDisposable
{
    private readonly System.Windows.Forms.Timer timer = new() { Interval = 8 };
    private readonly object gate = new();
    private IntPtr controller;
    private IntPtr joystick;
    private bool usingRawJoystick;
    private int activeIndex = -1;
    private bool enabled = true, w, a, s, d, attack, use;
    private uint previousButtons;
    private readonly Dictionary<string, bool> mappedHeld = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, int> bindings = new(StringComparer.OrdinalIgnoreCase)
    {
        ["Jump"] = 0, ["Sneak"] = 1, ["Inventory"] = 2, ["Drop"] = 3,
        ["Previous hotbar slot"] = 9, ["Next hotbar slot"] = 10,
        ["Sprint"] = 7, ["Swap hands"] = 8, ["Chat"] = 4,
        ["Pause menu"] = 6, ["Previous perspective"] = 15, ["Pick block"] = 16,
        ["Attack (button)"] = -1, ["Use item (button)"] = -1,
        ["Toggle HUD"] = -1, ["Screenshot"] = -1
    };
    private string? captureAction;
    private bool captureArmed;
    public event Action<string, int>? BindingCaptured;
    public string? CaptureAction { get { lock (gate) return captureAction; } }
    public IReadOnlyDictionary<string, int> Bindings { get { lock (gate) return new Dictionary<string, int>(bindings); } }
    private sealed record MappedAction(string Name, string Kind, int Code);
    private static readonly MappedAction[] MappedActions =
    {
        new("Jump", "key", 0x20), new("Sneak", "key", 0x10), new("Inventory", "key", 0x45),
        new("Drop", "key", 0x51), new("Previous hotbar slot", "wheel", -120),
        new("Next hotbar slot", "wheel", 120), new("Sprint", "key", 0x10),
        new("Swap hands", "key", 0x46), new("Chat", "key", 0x54),
        new("Pause menu", "key", 0x1B), new("Previous perspective", "key", 0x74),
        new("Pick block", "mouse", 2), new("Attack (button)", "mouse", 0),
        new("Use item (button)", "mouse", 1), new("Toggle HUD", "key", 0x70),
        new("Screenshot", "key", 0x71)
    };
    private static readonly string[] ButtonNames =
    {
        "A / Cross", "B / Circle", "X / Square", "Y / Triangle", "Back / Create",
        "Guide / PS", "Start / Options", "Left stick click", "Right stick click",
        "Left bumper / L1", "Right bumper / R1", "D-pad Up", "D-pad Right",
        "D-pad Down", "D-pad Left", "Misc button", "Paddle 1", "Paddle 2",
        "Paddle 3", "Paddle 4", "Touchpad / Misc 2"
    };
    private static readonly object SdlGate = new();
    private static bool sdlReady;
    private static bool sdlFailed;
    public static string InitializationStatus { get; private set; } = "SDL controller runtime has not initialized.";

    private const uint SDL_INIT_JOYSTICK = 0x00000200;
    private const uint SDL_INIT_GAMECONTROLLER = 0x00002000;
    private const uint SDL_INIT_EVENTS = 0x00004000;
    private const int AXIS_LEFT_X = 0, AXIS_LEFT_Y = 1, AXIS_RIGHT_X = 2, AXIS_RIGHT_Y = 3, AXIS_LEFT_TRIGGER = 4, AXIS_RIGHT_TRIGGER = 5;
    private const int BUTTON_A = 0, BUTTON_B = 1, BUTTON_X = 2, BUTTON_Y = 3, BUTTON_LEFT_SHOULDER = 9, BUTTON_RIGHT_SHOULDER = 10,
        BUTTON_BACK = 4, BUTTON_START = 6, BUTTON_LEFT_STICK = 7, BUTTON_RIGHT_STICK = 8,
        BUTTON_DPAD_UP = 11, BUTTON_DPAD_RIGHT = 12, BUTTON_DPAD_DOWN = 13, BUTTON_DPAD_LEFT = 14;

    public bool Enabled { get => enabled; set { enabled = value; if (!enabled) ReleaseAll(); } }
    public float Deadzone { get; set; } = .18f;
    public float LookSensitivity { get; set; } = 1.2f;
    public float TriggerThreshold { get; set; } = .35f;
    public bool InvertLookY { get; set; }
    public string ActiveDeviceName { get; private set; } = "";
    public bool IsPlayStationDevice => ActiveDeviceName.Contains("DualSense", StringComparison.OrdinalIgnoreCase)
        || ActiveDeviceName.Contains("DualShock", StringComparison.OrdinalIgnoreCase)
        || ActiveDeviceName.Contains("PlayStation", StringComparison.OrdinalIgnoreCase)
        || ActiveDeviceName.Contains("PS4", StringComparison.OrdinalIgnoreCase)
        || ActiveDeviceName.Contains("PS5", StringComparison.OrdinalIgnoreCase);

    public ControllerService()
    {
        EnsureSdl();
        timer.Tick += (_, _) => Poll();
        timer.Start();
    }

    private static bool EnsureSdl()
    {
        lock (SdlGate)
        {
            if (sdlReady) return true;
            if (sdlFailed) return false;
            try
            {
                SDL_SetHint("SDL_JOYSTICK_HIDAPI_PS4", "1");
                SDL_SetHint("SDL_JOYSTICK_HIDAPI_PS5", "1");
                if (SDL_InitSubSystem(SDL_INIT_JOYSTICK | SDL_INIT_GAMECONTROLLER | SDL_INIT_EVENTS) != 0)
                    throw new InvalidOperationException(Marshal.PtrToStringUTF8(SDL_GetError()) ?? "SDL initialization failed.");
                string mappings = Path.Combine(AppContext.BaseDirectory, "gamecontrollerdb.txt");
                if (File.Exists(mappings)) SDL_GameControllerAddMappingsFromFile(mappings);
                SDL_GameControllerEventState(1);
                sdlReady = true;
                InitializationStatus = "Controller input initialized. Waiting for a gamepad.";
                Program.Log("SDL controller runtime initialized from " + AppContext.BaseDirectory);
                return true;
            }
            catch (DllNotFoundException ex) { InitializationStatus = "SDL2 runtime could not load: " + ex.Message; Program.Log(InitializationStatus); sdlFailed = true; return false; }
            catch (EntryPointNotFoundException ex) { InitializationStatus = "SDL2 is missing required export " + ex.Message + ". Check the bundled SDL2.dll version."; Program.Log(InitializationStatus); sdlFailed = true; return false; }
            catch (Exception ex) { InitializationStatus = "Controller initialization failed: " + ex.Message; Program.Log(InitializationStatus); sdlFailed = true; return false; }
        }
    }

    public static List<string> GetConnectedDevices()
    {
        var devices = new List<string>();
        if (!EnsureSdl()) return devices;
        try
        {
            SDL_PumpEvents();
            int count = SDL_NumJoysticks();
            if (count < 0) { InitializationStatus = "SDL could not enumerate controllers: " + (Marshal.PtrToStringUTF8(SDL_GetError()) ?? "unknown SDL error"); return devices; }
            InitializationStatus = count == 0 ? "SDL is running, but Windows reports no gamepads to SDL." : $"SDL detected {count} gamepad device(s).";
            for (int i = 0; i < count; i++)
            {
                IntPtr namePtr = SDL_IsGameController(i) != 0
                    ? SDL_GameControllerNameForIndex(i)
                    : SDL_JoystickNameForIndex(i);
                string name = Marshal.PtrToStringUTF8(namePtr) ?? "";
                if (string.IsNullOrWhiteSpace(name)) name = "Game controller " + (i + 1);
                if (SDL_IsGameController(i) == 0) name += " (generic gamepad)";
                if (!devices.Contains(name, StringComparer.OrdinalIgnoreCase)) devices.Add(name);
            }
        }
        catch (Exception ex) { Program.Log("Controller scan failed: " + ex.Message); }
        return devices;
    }

    private void Poll()
    {
        lock (gate)
        {
            try
            {
                if (!EnsureSdl()) { ReleaseAll(); return; }
                SDL_PumpEvents();
                bool detached = controller != IntPtr.Zero
                    ? SDL_GameControllerGetAttached(controller) == 0
                    : joystick != IntPtr.Zero && SDL_JoystickGetAttached(joystick) == 0;
                if ((controller == IntPtr.Zero && joystick == IntPtr.Zero) || detached)
                {
                    CloseController();
                    OpenFirstController();
                }
                if (controller == IntPtr.Zero && joystick == IntPtr.Zero)
                {
                    ReleaseAll();
                    return;
                }
                // Button capture must work while the launcher is foreground, even before Minecraft starts.
                if (CaptureAction != null)
                {
                    PollCapture();
                    previousButtons = ReadButtonMask();
                    ReleaseAll();
                    return;
                }
                if (!Enabled || !IsMinecraftForeground())
                {
                    ReleaseAll();
                    return;
                }

                float lx = NormalizeStick(ReadAxis(AXIS_LEFT_X));
                float ly = NormalizeStick(ReadAxis(AXIS_LEFT_Y));
                float rx = NormalizeStick(ReadAxis(AXIS_RIGHT_X));
                float ry = NormalizeStick(ReadAxis(AXIS_RIGHT_Y));

                ApplyKey(ref a, lx < -Deadzone, 0x41); ApplyKey(ref d, lx > Deadzone, 0x44);
                ApplyKey(ref w, ly < -Deadzone, 0x57); ApplyKey(ref s, ly > Deadzone, 0x53);
                PollMappedActions();

                // SDL normalizes L2/R2 to 0..32767. They are never read as mouse-look axes.
                float leftTrigger = NormalizeTrigger(ReadAxis(AXIS_LEFT_TRIGGER));
                float rightTrigger = NormalizeTrigger(ReadAxis(AXIS_RIGHT_TRIGGER));
                ApplyMouse(ref use, leftTrigger >= TriggerThreshold, 1);
                ApplyMouse(ref attack, rightTrigger >= TriggerThreshold, 0);

                // Hotbar and utility buttons are handled by the remappable action table.

                int mx = Math.Abs(rx) < Deadzone ? 0 : (int)(rx * LookSensitivity * 7);
                int my = Math.Abs(ry) < Deadzone ? 0 : (int)(ry * LookSensitivity * 7 * (InvertLookY ? -1 : 1));
                if (mx != 0 || my != 0) SendMouseMove(mx, my);
            }
            catch (Exception ex) { Program.Log("Controller poll error: " + ex.Message); ReleaseAll(); CloseController(); }
        }
    }

    private short ReadAxis(int axis) => controller != IntPtr.Zero
        ? SDL_GameControllerGetAxis(controller, axis)
        : joystick != IntPtr.Zero ? SDL_JoystickGetAxis(joystick, axis) : (short)0;

    private bool Button(int index)
    {
        if (index < 0 || index > 20) return false;
        if (controller != IntPtr.Zero) return SDL_GameControllerGetButton(controller, index) != 0;
        // Standard Xbox-style raw joystick order: A, B, X, Y, Back, Guide, Start,
        // stick clicks, then bumpers. Generic devices still get stick movement.
        return joystick != IntPtr.Zero && SDL_JoystickGetButton(joystick, index) != 0;
    }

    public void BeginCapture(string action)
    {
        lock (gate) { captureAction = action; captureArmed = false; }
    }
    public void CancelCapture()
    {
        lock (gate) captureAction = null;
    }
    public void SetBinding(string action, int button)
    {
        if (!bindings.ContainsKey(action) || button < -1 || button > 20) return;
        lock (gate) { bindings[action] = button; mappedHeld[action] = false; }
    }
    public void ResetBindings()
    {
        lock (gate)
        {
            bindings["Jump"] = 0; bindings["Sneak"] = 1; bindings["Inventory"] = 2; bindings["Drop"] = 3;
            bindings["Previous hotbar slot"] = 9; bindings["Next hotbar slot"] = 10;
            bindings["Sprint"] = 7; bindings["Swap hands"] = 8; bindings["Chat"] = 4;
            bindings["Pause menu"] = 6; bindings["Previous perspective"] = 15; bindings["Pick block"] = 16;
            bindings["Attack (button)"] = -1; bindings["Use item (button)"] = -1;
            bindings["Toggle HUD"] = -1; bindings["Screenshot"] = -1;
            mappedHeld.Clear();
        }
    }
    public static string GetButtonName(int button) => button == -1 ? "Not assigned" : button >= 0 && button < ButtonNames.Length ? ButtonNames[button] : "Unknown";

    private uint ReadButtonMask()
    {
        uint mask = 0;
        for (int i = 0; i <= 20; i++) if (Button(i)) mask |= 1u << i;
        return mask;
    }

    private void PollCapture()
    {
        if (captureAction == null) return;
        bool anyDown = false;
        int pressed = -1;
        for (int i = 0; i <= 20; i++)
        {
            if (!Button(i)) continue;
            anyDown = true;
            if ((previousButtons & (1u << i)) == 0) pressed = i;
        }
        if (!anyDown) captureArmed = true;
        else if (captureArmed && pressed >= 0)
        {
            string action = captureAction;
            bindings[action] = pressed;
            mappedHeld[action] = false;
            captureAction = null;
            captureArmed = false;
            BindingCaptured?.Invoke(action, pressed);
        }
    }

    private void PollMappedActions()
    {
        foreach (var action in MappedActions)
        {
            if (!bindings.TryGetValue(action.Name, out int button) || button < 0) continue;
            bool down = Button(button);
            mappedHeld.TryGetValue(action.Name, out bool old);
            if (action.Kind == "key" && old != down) SendKey((ushort)action.Code, down);
            else if (action.Kind == "mouse" && old != down) SendMouseButton(action.Code, down);
            else if (action.Kind == "wheel" && down && !old) MouseWheel(action.Code);
            mappedHeld[action.Name] = down;
        }
    }
    private void OpenFirstController()
    {
        int count = SDL_NumJoysticks();
        for (int i = 0; i < count; i++)
        {
            if (SDL_IsGameController(i) != 0)
            {
                IntPtr candidate = SDL_GameControllerOpen(i);
                if (candidate != IntPtr.Zero)
                {
                    controller = candidate;
                    activeIndex = i;
                    usingRawJoystick = false;
                    ActiveDeviceName = Marshal.PtrToStringUTF8(SDL_GameControllerName(controller)) ?? "Game controller";
                }
                else
                {
                    // If SDL recognizes the device but cannot create a mapped controller,
                    // still open it as a raw joystick instead of discarding the Xbox pad.
                    IntPtr raw = SDL_JoystickOpen(i);
                    if (raw == IntPtr.Zero) continue;
                    joystick = raw;
                    activeIndex = i;
                    usingRawJoystick = true;
                    ActiveDeviceName = (Marshal.PtrToStringUTF8(SDL_JoystickName(joystick)) ?? "Generic gamepad") + " (raw input)";
                }
            }
            else
            {
                IntPtr candidate = SDL_JoystickOpen(i);
                if (candidate == IntPtr.Zero) continue;
                joystick = candidate;
                activeIndex = i;
                usingRawJoystick = true;
                ActiveDeviceName = (Marshal.PtrToStringUTF8(SDL_JoystickName(joystick)) ?? "Generic gamepad") + " (raw input)";
            }
            InitializationStatus = "Connected: " + ActiveDeviceName;
            Program.Log("Controller connected: " + ActiveDeviceName);
            return;
        }
    }
    private void CloseController()
    {
        if (controller != IntPtr.Zero) SDL_GameControllerClose(controller);
        if (joystick != IntPtr.Zero) SDL_JoystickClose(joystick);
        controller = IntPtr.Zero; joystick = IntPtr.Zero; usingRawJoystick = false;
        activeIndex = -1; ActiveDeviceName = ""; previousButtons = 0;
        ReleaseAll();
    }
    private static bool IsMinecraftForeground()
    {
        IntPtr hwnd = GetForegroundWindow();
        if (hwnd == IntPtr.Zero) return false;
        GetWindowThreadProcessId(hwnd, out uint pid);
        try
        {
            using Process process = Process.GetProcessById((int)pid);
            string name = process.ProcessName;
            // The standalone launcher starts java.exe (not necessarily javaw.exe).
            // Some distributions wrap the game window, so also accept a clearly
            // identified Minecraft window rather than silently dropping all input.
            if (name.Equals("java", StringComparison.OrdinalIgnoreCase)
                || name.Equals("javaw", StringComparison.OrdinalIgnoreCase)
                || name.Equals("minecraft", StringComparison.OrdinalIgnoreCase)
                || name.Equals("lwjgl", StringComparison.OrdinalIgnoreCase))
                return true;
            var title = new System.Text.StringBuilder(256);
            GetWindowText(hwnd, title, title.Capacity);
            return title.ToString().Contains("Minecraft", StringComparison.OrdinalIgnoreCase);
        }
        catch { return false; }
    }
    private static float NormalizeStick(short value)
    {
        float v = value < 0 ? value / 32768f : value / 32767f;
        return Math.Abs(v) < .035f ? 0 : v;
    }
    private static float NormalizeTrigger(short value) => Math.Clamp(value / 32767f, 0f, 1f);
    private static void ApplyKey(ref bool old, bool down, ushort vk) { if (old != down) { SendKey(vk, down); old = down; } }
    private static void ApplyMouse(ref bool old, bool down, int button) { if (old != down) { SendMouseButton(button, down); old = down; } }
    private void ReleaseAll()
    {
        ApplyKey(ref w, false, 0x57); ApplyKey(ref a, false, 0x41); ApplyKey(ref s, false, 0x53); ApplyKey(ref d, false, 0x44);
        foreach (var action in MappedActions)
        {
            if (!mappedHeld.TryGetValue(action.Name, out bool down) || !down) continue;
            if (action.Kind == "key") SendKey((ushort)action.Code, false);
            else if (action.Kind == "mouse") SendMouseButton(action.Code, false);
            mappedHeld[action.Name] = false;
        }
        ApplyMouse(ref attack, false, 0); ApplyMouse(ref use, false, 1); previousButtons = 0;
    }
    private static void SendKey(ushort vk, bool down)
    {
        var input = new INPUT { type = 1, U = new InputUnion { ki = new KEYBDINPUT { wVk = vk, dwFlags = down ? 0u : 2u } } };
        SendInput(1, new[] { input }, Marshal.SizeOf<INPUT>());
    }
    private static void SendMouseButton(int button, bool down)
    {
        uint flags = button == 0 ? (down ? 0x0002u : 0x0004u) : (down ? 0x0008u : 0x0010u);
        var input = new INPUT { type = 0, U = new InputUnion { mi = new MOUSEINPUT { dwFlags = flags } } };
        SendInput(1, new[] { input }, Marshal.SizeOf<INPUT>());
    }
    private static void SendMouseMove(int x, int y)
    {
        var input = new INPUT { type = 0, U = new InputUnion { mi = new MOUSEINPUT { dx = x, dy = y, dwFlags = 0x0001 | 0x2000 } } };
        SendInput(1, new[] { input }, Marshal.SizeOf<INPUT>());
    }
    private static void MouseWheel(int amount)
    {
        var input = new INPUT { type = 0, U = new InputUnion { mi = new MOUSEINPUT { mouseData = unchecked((uint)amount), dwFlags = 0x0800 } } };
        SendInput(1, new[] { input }, Marshal.SizeOf<INPUT>());
    }

    public void Dispose()
    {
        Enabled = false;
        timer.Stop();
        timer.Dispose();
        lock (gate) CloseController();
        if (sdlReady) SDL_QuitSubSystem(SDL_INIT_JOYSTICK | SDL_INIT_GAMECONTROLLER | SDL_INIT_EVENTS);
    }

    [StructLayout(LayoutKind.Explicit)] private struct INPUT { [FieldOffset(0)] public uint type; [FieldOffset(8)] public InputUnion U; }
    [StructLayout(LayoutKind.Explicit)] private struct InputUnion { [FieldOffset(0)] public MOUSEINPUT mi; [FieldOffset(0)] public KEYBDINPUT ki; }
    [StructLayout(LayoutKind.Sequential)] private struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)] private struct KEYBDINPUT { public ushort wVk, wScan; public uint dwFlags, time; public IntPtr dwExtraInfo; }

    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern int SDL_SetHint([MarshalAs(UnmanagedType.LPUTF8Str)] string name, [MarshalAs(UnmanagedType.LPUTF8Str)] string value);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern int SDL_InitSubSystem(uint flags);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern void SDL_QuitSubSystem(uint flags);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern int SDL_GameControllerEventState(int state);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern void SDL_PumpEvents();
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern int SDL_NumJoysticks();
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern IntPtr SDL_JoystickOpen(int joystickIndex);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern void SDL_JoystickClose(IntPtr joystick);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern int SDL_JoystickGetAttached(IntPtr joystick);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern IntPtr SDL_JoystickName(IntPtr joystick);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern IntPtr SDL_JoystickNameForIndex(int joystickIndex);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern short SDL_JoystickGetAxis(IntPtr joystick, int axis);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern byte SDL_JoystickGetButton(IntPtr joystick, int button);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern int SDL_IsGameController(int joystickIndex);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern IntPtr SDL_GameControllerOpen(int joystickIndex);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern void SDL_GameControllerClose(IntPtr gameController);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern int SDL_GameControllerGetAttached(IntPtr gameController);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern IntPtr SDL_GameControllerName(IntPtr gameController);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern IntPtr SDL_GameControllerNameForIndex(int joystickIndex);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern short SDL_GameControllerGetAxis(IntPtr gameController, int axis);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern byte SDL_GameControllerGetButton(IntPtr gameController, int button);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern int SDL_GameControllerAddMappingsFromFile([MarshalAs(UnmanagedType.LPUTF8Str)] string file);
    [DllImport("SDL2.dll", CallingConvention=CallingConvention.Cdecl, ExactSpelling = true)] private static extern IntPtr SDL_GetError();
    [DllImport("user32.dll")] private static extern uint SendInput(uint n, INPUT[] inputs, int size);
    [DllImport("user32.dll")] private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] private static extern int GetWindowText(IntPtr hwnd, System.Text.StringBuilder text, int maxCount);
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
}
