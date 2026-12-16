using System.Diagnostics;
using System.Runtime.InteropServices;

namespace PlutanaLauncher;

// Windows-native controller bridge: XInput for live Xbox-compatible input,
// WinMM for legacy joystick enumeration, SendInput for Minecraft keyboard/mouse controls.
internal sealed class ControllerService : IDisposable
{
    private readonly System.Threading.Timer timer;
    private bool enabled, w, a, s, d, jump, sneak, inventory, drop, attack, use;
    private ushort previousButtons;
    private static readonly string[] XInputDlls = { "xinput1_4.dll", "xinput1_3.dll", "xinput9_1_0.dll" };
    public bool Enabled { get => enabled; set { enabled = value; if (!enabled) ReleaseAll(); } }
    public float Deadzone { get; set; } = .18f;
    public float LookSensitivity { get; set; } = 1.2f;
    public float TriggerThreshold { get; set; } = .35f;
    public bool InvertLookY { get; set; }
    public ControllerService() { timer = new System.Threading.Timer(_ => Poll(), null, 0, 8); }
    public void Start() { }
    public static bool RegisterHotkey(IntPtr hwnd, int id, int vk) => RegisterHotKeyNative(hwnd, id, 0, vk);
    public static void UnregisterHotkey(IntPtr hwnd, int id) => UnregisterHotKeyNative(hwnd, id);

    public static List<string> GetConnectedDevices()
    {
        var devices = new List<string>();
        if (TryGetState(out _)) devices.Add("XInput gamepad (Xbox-compatible)");
        try
        {
            uint count = joyGetNumDevs();
            for (uint i = 0; i < count; i++)
            {
                var caps = new JoyCaps();
                if (joyGetDevCaps(new UIntPtr(i), ref caps, (uint)Marshal.SizeOf<JoyCaps>()) == 0)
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
            if (!Enabled || !IsMinecraftForeground() || !TryGetState(out var state))
            {
                if (!Enabled || !TryGetState(out _)) ReleaseAll();
                return;
            }
            var g = state.Gamepad;
            float lx = Normalize(g.LeftThumbX), ly = Normalize(g.LeftThumbY);
            float rx = Normalize(g.RightThumbX), ry = Normalize(g.RightThumbY);
            ApplyKey(ref a, lx < -Deadzone, 0x41); ApplyKey(ref d, lx > Deadzone, 0x44);
            ApplyKey(ref w, ly > Deadzone, 0x57); ApplyKey(ref s, ly < -Deadzone, 0x53);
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
            int mx = Math.Abs(rx) < Deadzone ? 0 : (int)(rx * LookSensitivity * 7);
            int my = Math.Abs(ry) < Deadzone ? 0 : (int)(ry * LookSensitivity * 7 * (InvertLookY ? -1 : 1));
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
        state = default; return false;
    }
    public void Dispose() { Enabled = false; timer.Dispose(); }

    [StructLayout(LayoutKind.Sequential)] private struct XINPUT_STATE { public uint PacketNumber; public XINPUT_GAMEPAD Gamepad; }
    [StructLayout(LayoutKind.Sequential)] private struct XINPUT_GAMEPAD { public ushort Buttons; public byte LeftTrigger, RightTrigger; public short LeftThumbX, LeftThumbY, RightThumbX, RightThumbY; }
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] private struct JoyCaps { public ushort ManufacturerId, ProductId; [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string ProductName; public uint XMin, XMax, YMin, YMax, ZMin, ZMax, NumButtons, PeriodMin, PeriodMax, RMin, RMax, UMin, UMax, VMin, VMax, Capabilities, MaxAxes, NumAxes, MaxButtons; [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string RegKey; [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string OEMVxD; }
    [StructLayout(LayoutKind.Sequential)] private struct INPUT { public uint type; public InputUnion U; }
    [StructLayout(LayoutKind.Explicit)] private struct InputUnion { [FieldOffset(0)] public MOUSEINPUT mi; [FieldOffset(0)] public KEYBDINPUT ki; }
    [StructLayout(LayoutKind.Sequential)] private struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)] private struct KEYBDINPUT { public ushort wVk, wScan; public uint dwFlags, time; public IntPtr dwExtraInfo; }
    [DllImport("xinput1_4.dll", EntryPoint="XInputGetState")] private static extern uint XInput14(uint i, out XINPUT_STATE s);
    [DllImport("xinput1_3.dll", EntryPoint="XInputGetState")] private static extern uint XInput13(uint i, out XINPUT_STATE s);
    [DllImport("xinput9_1_0.dll", EntryPoint="XInputGetState")] private static extern uint XInput91(uint i, out XINPUT_STATE s);
    [DllImport("winmm.dll")] private static extern uint joyGetNumDevs();
    [DllImport("winmm.dll", CharSet=CharSet.Unicode)] private static extern uint joyGetDevCaps(UIntPtr id, ref JoyCaps caps, uint size);
    [DllImport("user32.dll")] private static extern uint SendInput(uint n, INPUT[] inputs, int size);
    [DllImport("user32.dll")] private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("user32.dll", EntryPoint="RegisterHotKey")] private static extern bool RegisterHotKeyNative(IntPtr hwnd, int id, uint modifiers, int vk);
    [DllImport("user32.dll", EntryPoint="UnregisterHotKey")] private static extern bool UnregisterHotKeyNative(IntPtr hwnd, int id);
}
