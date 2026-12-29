using System.Diagnostics;
using System.Runtime.InteropServices;

namespace PlutanaLauncher;

// Windows-native controller bridge: XInput for live Xbox-compatible input,
// WinMM for legacy joystick enumeration, SendInput for Minecraft keyboard/mouse controls.
internal sealed class ControllerService : IDisposable
{
    private readonly System.Threading.Timer timer;
    private bool enabled, w, a, s, d, jump, sneak, inventory, drop, attack, use;
    private volatile bool calibrating;
    private ushort previousButtons;
    public float LeftCenterX { get; set; }
    public float LeftCenterY { get; set; }
    public float RightCenterX { get; set; }
    public float RightCenterY { get; set; }
    private static readonly string[] XInputDlls = { "xinput1_4.dll", "xinput1_3.dll", "xinput9_1_0.dll" };
    public bool Enabled { get => enabled; set { enabled = value; if (enabled) timer.Change(0, 8); else { timer.Change(Timeout.Infinite, Timeout.Infinite); ReleaseAll(); } } }
    public float Deadzone { get; set; } = .18f;
    public float LookSensitivity { get; set; } = 1.2f;
    public float TriggerThreshold { get; set; } = .35f;
    public bool InvertLookY { get; set; }
    public ControllerService() { timer = new System.Threading.Timer(_ => Poll(), null, Timeout.Infinite, Timeout.Infinite); }
    public void Start() { if (Enabled) timer.Change(0, 8); }
    public static bool RegisterHotkey(IntPtr hwnd, int id, int vk) => RegisterHotKeyNative(hwnd, id, 0, vk);
    public static void UnregisterHotkey(IntPtr hwnd, int id) => UnregisterHotKeyNative(hwnd, id);

    public static List<string> GetConnectedDevices()
    {
        var devices = new List<string>();
        if (TryGetState(out _)) devices.Add("Gamepad (XInput or legacy joystick)");
        try
        {
            uint count = Math.Min(joyGetNumDevs(), 16u);
            for (uint i = 0; i < count; i++)
            {
                var caps = new JoyCaps();
                var state = new JoyInfoEx { Size = (uint)Marshal.SizeOf<JoyInfoEx>(), Flags = 0x000000FF };
                // Capabilities alone do not mean a joystick is connected: require a live state read.
                if (joyGetDevCaps(new UIntPtr(i), ref caps, (uint)Marshal.SizeOf<JoyCaps>()) == 0 &&
                    joyGetPosEx(i, ref state) == 0)
                {
                    var name = caps.ProductName;
                    if (!string.IsNullOrWhiteSpace(name) && !devices.Contains(name)) devices.Add(name);
                }
            }
        }
        catch { }
        return devices;
    }

    private void Poll()
    {
        try
        {
            if (!Enabled || calibrating || !IsMinecraftForeground() || !TryGetState(out var state))
            {
                // Always release injected input when Minecraft loses focus or the device disconnects.
                ReleaseAll();
                return;
            }
            var g = state.Gamepad;
            NormalizeStick(g.LeftThumbX, g.LeftThumbY, Deadzone, LeftCenterX, LeftCenterY, out float lx, out float ly);
            NormalizeStick(g.RightThumbX, g.RightThumbY, Deadzone, RightCenterX, RightCenterY, out float rx, out float ry);
            // NormalizeStick already applies a radial deadzone and rescales the remaining travel.
            // Do not apply the threshold a second time: that makes the effective deadzone much larger.
            ApplyKey(ref a, lx < 0f, 0x41); ApplyKey(ref d, lx > 0f, 0x44);
            ApplyKey(ref w, ly > 0f, 0x57); ApplyKey(ref s, ly < 0f, 0x53);
            ApplyKey(ref jump, (g.Buttons & 0x1000) != 0, 0x20);
            ApplyKey(ref sneak, (g.Buttons & 0x2000) != 0, 0x10);
            ApplyKey(ref inventory, (g.Buttons & 0x4000) != 0, 0x45);
            ApplyKey(ref drop, (g.Buttons & 0x8000) != 0, 0x51);
            ApplyMouse(ref attack, g.RightTrigger / 255f >= TriggerThreshold, 0);
            ApplyMouse(ref use, g.LeftTrigger / 255f >= TriggerThreshold, 1);
            ushort buttons = g.Buttons;
            if ((buttons & 0x0100) != 0 && (previousButtons & 0x0100) == 0) MouseWheel(-120);
            if ((buttons & 0x0200) != 0 && (previousButtons & 0x0200) == 0) MouseWheel(120);
            if ((buttons & 0x0001) != 0 && (previousButtons & 0x0001) == 0) MouseWheel(120);
            if ((buttons & 0x0002) != 0 && (previousButtons & 0x0002) == 0) MouseWheel(-120);
            previousButtons = buttons;
            // rx/ry are already radial-deadzoned and rescaled by NormalizeStick.
            int mx = (int)(rx * LookSensitivity * 7);
            int my = (int)(ry * LookSensitivity * 7 * (InvertLookY ? -1 : 1));
            if (mx != 0 || my != 0) SendMouseMove(mx, my);
        }
        catch { ReleaseAll(); }
    }

    private static bool IsMinecraftForeground()
    {
        IntPtr hwnd = GetForegroundWindow();
        if (hwnd == IntPtr.Zero) return false;
        GetWindowThreadProcessId(hwnd, out uint pid);
        try
        {
            string name = Process.GetProcessById((int)pid).ProcessName;
            return name.Equals("javaw", StringComparison.OrdinalIgnoreCase) || name.Equals("java", StringComparison.OrdinalIgnoreCase);
        }
        catch { return false; }
    }
    private static float Normalize(short v) => v < 0 ? v / 32768f : v / 32767f;

    private static void NormalizeStick(short rawX, short rawY, float configuredDeadzone, float centerX, float centerY, out float x, out float y)
    {
        float nx = Math.Clamp(Normalize(rawX) - centerX, -1f, 1f);
        float ny = Math.Clamp(Normalize(rawY) - centerY, -1f, 1f);
        float magnitude = MathF.Sqrt(nx * nx + ny * ny);
        float deadzone = Math.Clamp(configuredDeadzone, 0.05f, 0.85f);
        if (magnitude <= deadzone || magnitude <= 0.0001f)
        {
            x = 0; y = 0; return;
        }
        float scaled = Math.Clamp((magnitude - deadzone) / (1.0f - deadzone), 0.0f, 1.0f) / magnitude;
        x = nx * scaled; y = ny * scaled;
    }
    private static void ApplyKey(ref bool old, bool down, ushort vk) { if (old != down) { SendKey(vk, down); old = down; } }
    private static void ApplyMouse(ref bool old, bool down, int button) { if (old != down) { SendMouseButton(button, down); old = down; } }
    private void ReleaseAll()
    {
        ApplyKey(ref w, false, 0x57); ApplyKey(ref a, false, 0x41); ApplyKey(ref s, false, 0x53); ApplyKey(ref d, false, 0x44);
        ApplyKey(ref jump, false, 0x20); ApplyKey(ref sneak, false, 0x10); ApplyKey(ref inventory, false, 0x45); ApplyKey(ref drop, false, 0x51);
        ApplyMouse(ref attack, false, 0); ApplyMouse(ref use, false, 1); previousButtons = 0;
    }
    private static void SendKey(ushort vk, bool down)
    {
        var i = new INPUT { type = 1, U = new InputUnion { ki = new KEYBDINPUT { wVk = vk, dwFlags = down ? 0u : 2u } } };
        SendInput(1, new[] { i }, Marshal.SizeOf<INPUT>());
    }
    private static void SendMouseButton(int button, bool down)
    {
        uint f = button == 0 ? (down ? 0x0002u : 0x0004u) : (down ? 0x0008u : 0x0010u);
        var i = new INPUT { type = 0, U = new InputUnion { mi = new MOUSEINPUT { dwFlags = f } } };
        SendInput(1, new[] { i }, Marshal.SizeOf<INPUT>());
    }
    private static void SendMouseMove(int x, int y)
    {
        var i = new INPUT { type = 0, U = new InputUnion { mi = new MOUSEINPUT { dx = x, dy = y, dwFlags = 0x0001 } } };
        SendInput(1, new[] { i }, Marshal.SizeOf<INPUT>());
    }
    private static void MouseWheel(int amount)
    {
        var i = new INPUT { type = 0, U = new InputUnion { mi = new MOUSEINPUT { mouseData = unchecked((uint)amount), dwFlags = 0x0800 } } };
        SendInput(1, new[] { i }, Marshal.SizeOf<INPUT>());
    }

    private static bool TryGetState(out XINPUT_STATE state)
    {
        for (uint index = 0; index < 4; index++)
        {
            foreach (string dll in XInputDlls)
            {
                try
                {
                    uint result = dll switch { "xinput1_4.dll" => XInput14(index, out state), "xinput1_3.dll" => XInput13(index, out state), _ => XInput91(index, out state) };
                    if (result == 0) return true;
                }
                catch (DllNotFoundException) { } catch (EntryPointNotFoundException) { }
            }
        }
        // WinMM fallback provides real live input for legacy DirectInput-style joysticks.
        uint joystickCount = Math.Min(joyGetNumDevs(), 16u);
        for (uint index = 0; index < joystickCount; index++)
        {
            var caps = new JoyCaps();
            var joy = new JoyInfoEx { Size = (uint)Marshal.SizeOf<JoyInfoEx>(), Flags = 0x000000FF };
            try
            {
                if (joyGetDevCaps(new UIntPtr(index), ref caps, (uint)Marshal.SizeOf<JoyCaps>()) != 0 ||
                    joyGetPosEx(index, ref joy) != 0) continue;
                ushort buttons = MapLegacyButtons(joy.Buttons);
                MapPov(joy.Pov, ref buttons);
                int axes = (int)caps.NumAxes;
                state = new XINPUT_STATE
                {
                    PacketNumber = 0,
                    Gamepad = new XINPUT_GAMEPAD
                    {
                        Buttons = buttons,
                        LeftThumbX = axes >= 1 ? ToAxis(joy.X, caps.XMin, caps.XMax) : (short)0,
                        LeftThumbY = axes >= 2 ? ToAxis(joy.Y, caps.YMin, caps.YMax, true) : (short)0,
                        RightThumbX = axes >= 4 ? ToAxis(joy.R, caps.RMin, caps.RMax) : (short)0,
                        RightThumbY = axes >= 5 ? ToAxis(joy.U, caps.UMin, caps.UMax, true) : (short)0,
                        // Split a centered Z axis into opposing trigger directions using its real device range.
                        LeftTrigger = axes >= 3 ? ToTrigger(joy.Z, caps.ZMin, caps.ZMax, false) : (byte)0,
                        RightTrigger = axes >= 3 ? ToTrigger(joy.Z, caps.ZMin, caps.ZMax, true) : (byte)0
                    }
                };
                return true;
            }
            catch (DllNotFoundException) { break; }
            catch (EntryPointNotFoundException) { break; }
        }
        state = default; return false;
    }

    private static short ToAxis(uint position, uint minimum, uint maximum, bool invert = false)
    {
        // JOYCAPS defines the actual range per axis; assuming 0..65535 shifts
        // controllers whose drivers expose a different range away from center.
        if (maximum <= minimum) return 0;
        double min = minimum, max = maximum;
        double value = Math.Clamp((double)position, min, max);
        double center = min + (max - min) * 0.5;
        double normalized = value >= center
            ? (value - center) / Math.Max(1.0, max - center)
            : (value - center) / Math.Max(1.0, center - min);
        if (invert) normalized = -normalized;
        return (short)Math.Clamp((int)Math.Round(normalized * (normalized < 0 ? 32768.0 : 32767.0)), short.MinValue, short.MaxValue);
    }

    private static byte ToTrigger(uint position, uint minimum, uint maximum, bool negativeDirection)
    {
        if (maximum <= minimum) return 0;
        double min = minimum, max = maximum;
        double value = Math.Clamp((double)position, min, max);
        double center = min + (max - min) * 0.5;
        double amount = negativeDirection
            ? (center - value) / Math.Max(1.0, center - min)
            : (value - center) / Math.Max(1.0, max - center);
        return (byte)Math.Clamp((int)Math.Round(Math.Max(0.0, amount) * 255.0), 0, 255);
    }

    private static ushort MapLegacyButtons(uint source)
    {
        int[] map = { 0x1000, 0x2000, 0x4000, 0x8000, 0x0100, 0x0200, 0x0020, 0x0010, 0x0040, 0x0080, 0x0001, 0x0002 };
        ushort result = 0;
        for (int i = 0; i < map.Length; i++)
            if ((source & (1u << i)) != 0) result |= (ushort)map[i];
        return result;
    }

    private static void MapPov(uint pov, ref ushort buttons)
    {
        if (pov == uint.MaxValue || pov == 0xFFFFFFFF) return;
        int angle = (int)(pov % 36000u);
        if (angle < 4500 || angle >= 31500) buttons |= 0x0001;
        if (angle >= 4500 && angle < 13500) buttons |= 0x0008;
        if (angle >= 13500 && angle < 22500) buttons |= 0x0002;
        if (angle >= 22500 && angle < 31500) buttons |= 0x0004;
    }

    public async Task<bool> CalibrateStickCentersAsync()
    {
        // Sample the resting position instead of assuming a worn stick returns to exactly zero.
        // The controller is held neutral during sampling, and injected game input is released.
        calibrating = true;
        try
        {
            const int sampleCount = 40;
            double lx = 0, ly = 0, rx = 0, ry = 0;
            for (int i = 0; i < sampleCount; i++)
            {
                if (!TryGetState(out var state)) return false;
                var g = state.Gamepad;
                lx += Normalize(g.LeftThumbX); ly += Normalize(g.LeftThumbY);
                rx += Normalize(g.RightThumbX); ry += Normalize(g.RightThumbY);
                await Task.Delay(12).ConfigureAwait(false);
            }
            LeftCenterX = (float)(lx / sampleCount);
            LeftCenterY = (float)(ly / sampleCount);
            RightCenterX = (float)(rx / sampleCount);
            RightCenterY = (float)(ry / sampleCount);
            return true;
        }
        finally { calibrating = false; }
    }

    public void Dispose() { Enabled = false; timer.Dispose(); }

    [StructLayout(LayoutKind.Sequential)] private struct XINPUT_STATE { public uint PacketNumber; public XINPUT_GAMEPAD Gamepad; }
    [StructLayout(LayoutKind.Sequential)] private struct XINPUT_GAMEPAD { public ushort Buttons; public byte LeftTrigger, RightTrigger; public short LeftThumbX, LeftThumbY, RightThumbX, RightThumbY; }
    [StructLayout(LayoutKind.Sequential)] private struct JoyInfoEx
    {
        public uint Size, Flags, X, Y, Z, R, U, V, Buttons, ButtonNumber, Pov, Reserved1, Reserved2;
    }
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] private struct JoyCaps { public ushort ManufacturerId, ProductId; [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string ProductName; public uint XMin, XMax, YMin, YMax, ZMin, ZMax, NumButtons, PeriodMin, PeriodMax, RMin, RMax, UMin, UMax, VMin, VMax, Capabilities, MaxAxes, NumAxes, MaxButtons; [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string RegKey; [MarshalAs(UnmanagedType.ByValTStr, SizeConst=260)] public string OEMVxD; }
    [StructLayout(LayoutKind.Sequential)] private struct INPUT { public uint type; public InputUnion U; }
    [StructLayout(LayoutKind.Explicit)] private struct InputUnion { [FieldOffset(0)] public MOUSEINPUT mi; [FieldOffset(0)] public KEYBDINPUT ki; }
    [StructLayout(LayoutKind.Sequential)] private struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)] private struct KEYBDINPUT { public ushort wVk, wScan; public uint dwFlags, time; public IntPtr dwExtraInfo; }
    [DllImport("xinput1_4.dll", EntryPoint="XInputGetState")] private static extern uint XInput14(uint i, out XINPUT_STATE s);
    [DllImport("xinput1_3.dll", EntryPoint="XInputGetState")] private static extern uint XInput13(uint i, out XINPUT_STATE s);
    [DllImport("xinput9_1_0.dll", EntryPoint="XInputGetState")] private static extern uint XInput91(uint i, out XINPUT_STATE s);
    [DllImport("winmm.dll")] private static extern uint joyGetNumDevs();
    [DllImport("winmm.dll")] private static extern uint joyGetPosEx(uint id, ref JoyInfoEx info);
    [DllImport("winmm.dll", CharSet=CharSet.Unicode)] private static extern uint joyGetDevCaps(UIntPtr id, ref JoyCaps caps, uint size);
    [DllImport("user32.dll")] private static extern uint SendInput(uint n, INPUT[] inputs, int size);
    [DllImport("user32.dll")] private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("user32.dll", EntryPoint="RegisterHotKey")] private static extern bool RegisterHotKeyNative(IntPtr hwnd, int id, uint modifiers, int vk);
    [DllImport("user32.dll", EntryPoint="UnregisterHotKey")] private static extern bool UnregisterHotKeyNative(IntPtr hwnd, int id);
}
