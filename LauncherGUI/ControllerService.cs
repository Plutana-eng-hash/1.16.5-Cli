using System.Diagnostics;
using System.Runtime.InteropServices;

namespace PlutanaLauncher;

// Windows-native controller input: XInput for Xbox and Raw Input/HID for
// PlayStation and other HID gamepads. No SDL or third-party native runtime.
internal sealed class ControllerService : IDisposable
{
    private readonly System.Windows.Forms.Timer timer = new() { Interval = 8 };
    private readonly object gate = new();
    private readonly RawInputWindow rawWindow;
    private bool enabled = true, w, a, s, d, attack, use;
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
    private sealed record MappedAction(string Name, string Kind, int Code);
    private static readonly MappedAction[] MappedActions =
    {
        new("Jump","key",0x20), new("Sneak","key",0x10), new("Inventory","key",0x45),
        new("Drop","key",0x51), new("Previous hotbar slot","wheel",-120),
        new("Next hotbar slot","wheel",120), new("Sprint","key",0x10),
        new("Swap hands","key",0x46), new("Chat","key",0x54),
        new("Pause menu","key",0x1B), new("Previous perspective","key",0x74),
        new("Pick block","mouse",2), new("Attack (button)","mouse",0),
        new("Use item (button)","mouse",1), new("Toggle HUD","key",0x70),
        new("Screenshot","key",0x71)
    };
    private static readonly string[] ButtonNames =
    {
        "A / Cross","B / Circle","X / Square","Y / Triangle","Back / Create",
        "Guide / PS","Start / Options","Left stick click","Right stick click",
        "Left bumper / L1","Right bumper / R1","D-pad Up","D-pad Right",
        "D-pad Down","D-pad Left","Misc button","Paddle 1","Paddle 2",
        "Paddle 3","Paddle 4","Touchpad"
    };
    private string? captureAction;
    private bool captureArmed;
    private uint previousButtons;
    private static readonly object RawGate = new();
    private static uint rawButtons;
    private static short rawLX, rawLY, rawRX, rawRY;
    private static byte rawLT, rawRT;
    private static string rawDeviceName = "";
    private static string initializationStatus = "Windows controller input is initializing.";
    public static string InitializationStatus => initializationStatus;
    public event Action<string,int>? BindingCaptured;
    public string? CaptureAction { get { lock(gate) return captureAction; } }
    public IReadOnlyDictionary<string,int> Bindings { get { lock(gate) return new Dictionary<string,int>(bindings); } }
    public bool Enabled { get=>enabled; set { enabled=value; if(!enabled) ReleaseAll(); } }
    public float Deadzone { get; set; }=.18f;
    public float LookSensitivity { get; set; }=1.2f;
    public float TriggerThreshold { get; set; }=.35f;
    public bool InvertLookY { get; set; }
    public string ActiveDeviceName { get; private set; }="";
    public bool IsPlayStationDevice => ActiveDeviceName.Contains("DualSense",StringComparison.OrdinalIgnoreCase)
        || ActiveDeviceName.Contains("DualShock",StringComparison.OrdinalIgnoreCase)
        || ActiveDeviceName.Contains("PlayStation",StringComparison.OrdinalIgnoreCase)
        || ActiveDeviceName.Contains("054C",StringComparison.OrdinalIgnoreCase);

    public ControllerService()
    {
        rawWindow = new RawInputWindow();
        timer.Tick += (_,_)=>Poll();
        timer.Start();
    }

    public static List<string> GetConnectedDevices()
    {
        var found = new List<string>();
        if (XInputAvailable())
        {
            for(uint i=0;i<4;i++)
                if(XInputGetState(i,out var state)==0)
                    found.Add("Xbox / XInput controller " + (i+1));
        }
        foreach(var name in RawInputWindow.GetHidGamepadNames())
            if(!found.Contains(name,StringComparer.OrdinalIgnoreCase)) found.Add(name);
        initializationStatus = found.Count==0
            ? "Windows Raw Input and XInput are active, but Windows has not exposed a gamepad."
            : "Windows detected " + string.Join(", ",found) + ".";
        return found;
    }

    private static bool XInputAvailable()
    {
        foreach(string dll in new[]{"xinput1_4.dll","xinput1_3.dll","xinput9_1_0.dll"})
            if(NativeLibrary.TryLoad(dll,out var h))
            {
                bool ok=NativeLibrary.TryGetExport(h,"XInputGetState",out _);
                NativeLibrary.Free(h);
                if(ok) return true;
            }
        return false;
    }
    private static int XInputGetState(uint index,out XINPUT_STATE state)
    {
        try { return XInputGetState14(index,out state); }
        catch(DllNotFoundException) { try{return XInputGetState13(index,out state);}catch{state=default;return 1167;} }
        catch(EntryPointNotFoundException) { try{return XInputGetState13(index,out state);}catch{state=default;return 1167;} }
    }
    private static uint ReadButtons()
    {
        for(uint i=0;i<4;i++)
            if(XInputGetState(i,out var x)==0)
            {
                uint b=x.Gamepad.wButtons, mask=0;
                if((b&0x1000)!=0)mask|=1u<<0; if((b&0x2000)!=0)mask|=1u<<1;
                if((b&0x4000)!=0)mask|=1u<<2; if((b&0x8000)!=0)mask|=1u<<3;
                if((b&0x0020)!=0)mask|=1u<<4; if((b&0x0400)!=0)mask|=1u<<5;
                if((b&0x0010)!=0)mask|=1u<<6; if((b&0x0040)!=0)mask|=1u<<7;
                if((b&0x0080)!=0)mask|=1u<<8; if((b&0x0100)!=0)mask|=1u<<9;
                if((b&0x0200)!=0)mask|=1u<<10; if((b&0x0001)!=0)mask|=1u<<11;
                if((b&0x0008)!=0)mask|=1u<<12; if((b&0x0002)!=0)mask|=1u<<13;
                if((b&0x0004)!=0)mask|=1u<<14;
                return mask;
            }
        lock(RawGate) return rawButtons;
    }
    private static short ReadAxis(int axis)
    {
        for(uint i=0;i<4;i++)
            if(XInputGetState(i,out var x)==0)
                return axis switch {0=>x.Gamepad.sThumbLX,1=>x.Gamepad.sThumbLY,2=>x.Gamepad.sThumbRX,3=>x.Gamepad.sThumbRY,4=>(short)(x.Gamepad.bLeftTrigger*257),5=>(short)(x.Gamepad.bRightTrigger*257),_=>0};
        lock(RawGate) return axis switch {0=>rawLX,1=>rawLY,2=>rawRX,3=>rawRY,4=>(short)(rawLT*257),5=>(short)(rawRT*257),_=>0};
    }
    private void Poll()
    {
        lock(gate)
        {
            try
            {
                bool xinput=false;
                for(uint i=0;i<4;i++) if(XInputGetState(i,out _)==0){xinput=true;break;}
                lock(RawGate)
                {
                    ActiveDeviceName=xinput?"Xbox / XInput":rawDeviceName;
                }
                if(string.IsNullOrWhiteSpace(ActiveDeviceName))
                {
                    ReleaseAll(); previousButtons=0; return;
                }
                uint buttons=ReadButtons();
                if(captureAction!=null)
                {
                    bool any=buttons!=0;
                    int pressed=-1;
                    for(int i=0;i<=20;i++) if((buttons&(1u<<i))!=0 && (previousButtons&(1u<<i))==0){pressed=i;break;}
                    if(!any)captureArmed=true;
                    else if(captureArmed && pressed>=0)
                    {
                        string action=captureAction; bindings[action]=pressed;
                        mappedHeld[action]=false; captureAction=null; captureArmed=false;
                        BindingCaptured?.Invoke(action,pressed);
                    }
                    previousButtons=buttons; ReleaseAll(); return;
                }
                previousButtons=buttons;
                if(!Enabled||!IsMinecraftForeground()){ReleaseAll();return;}
                float lx=NormalizeStick(ReadAxis(0)),ly=NormalizeStick(ReadAxis(1));
                float rx=NormalizeStick(ReadAxis(2)),ry=NormalizeStick(ReadAxis(3));
                ApplyKey(ref a,lx < -Deadzone,0x41); ApplyKey(ref d,lx > Deadzone,0x44);
                ApplyKey(ref w,ly < -Deadzone,0x57); ApplyKey(ref s,ly > Deadzone,0x53);
                PollMappedActions(buttons);
                ApplyMouse(ref use,NormalizeTrigger(ReadAxis(4))>=TriggerThreshold,1);
                ApplyMouse(ref attack,NormalizeTrigger(ReadAxis(5))>=TriggerThreshold,0);
                int mx=Math.Abs(rx)<Deadzone?0:(int)(rx*LookSensitivity*7);
                int my=Math.Abs(ry)<Deadzone?0:(int)(ry*LookSensitivity*7*(InvertLookY?-1:1));
                if(mx!=0||my!=0)SendMouseMove(mx,my);
            }
            catch(Exception ex){Program.Log("Windows controller poll error: "+ex);ReleaseAll();}
        }
    }
    private static bool Button(uint mask,int i)=>(mask&(1u<<i))!=0;
    private void PollMappedActions(uint buttons)
    {
        foreach(var action in MappedActions)
        {
            if(!bindings.TryGetValue(action.Name,out int button)||button<0)continue;
            bool down=Button(buttons,button); mappedHeld.TryGetValue(action.Name,out bool old);
            if(action.Kind=="key"&&old!=down)SendKey((ushort)action.Code,down);
            else if(action.Kind=="mouse"&&old!=down)SendMouseButton(action.Code,down);
            else if(action.Kind=="wheel"&&down&&!old)MouseWheel(action.Code);
            mappedHeld[action.Name]=down;
        }
    }
    public void BeginCapture(string action){lock(gate){captureAction=action;captureArmed=false;previousButtons=ReadButtons();}}
    public void CancelCapture(){lock(gate)captureAction=null;}
    public void SetBinding(string action,int button){if(!bindings.ContainsKey(action)||button < -1||button>20)return;lock(gate){bindings[action]=button;mappedHeld[action]=false;}}
    public void ResetBindings()
    {
        lock(gate)
        {
            bindings["Jump"]=0;bindings["Sneak"]=1;bindings["Inventory"]=2;bindings["Drop"]=3;
            bindings["Previous hotbar slot"]=9;bindings["Next hotbar slot"]=10;bindings["Sprint"]=7;
            bindings["Swap hands"]=8;bindings["Chat"]=4;bindings["Pause menu"]=6;
            bindings["Previous perspective"]=15;bindings["Pick block"]=16;
            bindings["Attack (button)"]=-1;bindings["Use item (button)"]=-1;
            bindings["Toggle HUD"]=-1;bindings["Screenshot"]=-1;mappedHeld.Clear();
        }
    }
    public static string GetButtonName(int b)=>b==-1?"Not assigned":b>=0&&b<ButtonNames.Length?ButtonNames[b]:"Unknown";
    private static float NormalizeStick(short v){float f=v<0?v/32768f:v/32767f;return Math.Abs(f)<.035f?0:f;}
    private static float NormalizeTrigger(short v)=>Math.Clamp(v/32767f,0f,1f);
    private static void ApplyKey(ref bool old,bool down,ushort vk){if(old!=down){SendKey(vk,down);old=down;}}
    private static void ApplyMouse(ref bool old,bool down,int button){if(old!=down){SendMouseButton(button,down);old=down;}}
    private void ReleaseAll()
    {
        ApplyKey(ref w,false,0x57);ApplyKey(ref a,false,0x41);ApplyKey(ref s,false,0x53);ApplyKey(ref d,false,0x44);
        foreach(var action in MappedActions)if(mappedHeld.TryGetValue(action.Name,out bool down)&&down)
        {if(action.Kind=="key")SendKey((ushort)action.Code,false);else if(action.Kind=="mouse")SendMouseButton(action.Code,false);mappedHeld[action.Name]=false;}
        ApplyMouse(ref attack,false,0);ApplyMouse(ref use,false,1);
    }
    private static bool IsMinecraftForeground()
    {
        IntPtr hwnd=GetForegroundWindow();if(hwnd==IntPtr.Zero)return false;
        GetWindowThreadProcessId(hwnd,out uint pid);
        try{using Process p=Process.GetProcessById((int)pid);string n=p.ProcessName;
            if(n.Equals("java",StringComparison.OrdinalIgnoreCase)||n.Equals("javaw",StringComparison.OrdinalIgnoreCase)||n.Equals("minecraft",StringComparison.OrdinalIgnoreCase)||n.Equals("lwjgl",StringComparison.OrdinalIgnoreCase))return true;
            var title=new System.Text.StringBuilder(256);GetWindowText(hwnd,title,title.Capacity);return title.ToString().Contains("Minecraft",StringComparison.OrdinalIgnoreCase);}
        catch{return false;}
    }
    private static void SendKey(ushort vk,bool down){var i=new INPUT{type=1,U=new InputUnion{ki=new KEYBDINPUT{wVk=vk,dwFlags=down?0u:2u}}};SendInput(1,new[]{i},Marshal.SizeOf<INPUT>());}
    private static void SendMouseButton(int b,bool down){uint f=b==0?(down?2u:4u):(down?8u:16u);var i=new INPUT{type=0,U=new InputUnion{mi=new MOUSEINPUT{dwFlags=f}}};SendInput(1,new[]{i},Marshal.SizeOf<INPUT>());}
    private static void SendMouseMove(int x,int y){var i=new INPUT{type=0,U=new InputUnion{mi=new MOUSEINPUT{dx=x,dy=y,dwFlags=0x0001|0x2000}}};SendInput(1,new[]{i},Marshal.SizeOf<INPUT>());}
    private static void MouseWheel(int v){var i=new INPUT{type=0,U=new InputUnion{mi=new MOUSEINPUT{mouseData=unchecked((uint)v),dwFlags=0x0800}}};SendInput(1,new[]{i},Marshal.SizeOf<INPUT>());}
    public void Dispose(){Enabled=false;timer.Stop();timer.Dispose();rawWindow.Dispose();}

    private sealed class RawInputWindow:NativeWindow,IDisposable
    {
        private const int WM_INPUT=0x00FF,WM_INPUT_DEVICE_CHANGE=0x00FE;
        private const uint RID_INPUT=0x10000003,RIDI_DEVICENAME=0x20000007,RIDI_DEVICEINFO=0x2000000b,RIDEV_INPUTSINK=0x00000100,RIDEV_DEVNOTIFY=0x00002000;
        private const uint RIM_TYPEHID=2;
        public RawInputWindow()
        {
            var cp=new CreateParams{Caption="Plutana Windows Gamepad Input"};CreateHandle(cp);
            var devices=new[]{new RAWINPUTDEVICE{usUsagePage=1,usUsage=5,dwFlags=RIDEV_INPUTSINK|RIDEV_DEVNOTIFY,hwndTarget=Handle},
                              new RAWINPUTDEVICE{usUsagePage=1,usUsage=4,dwFlags=RIDEV_INPUTSINK|RIDEV_DEVNOTIFY,hwndTarget=Handle}};
            if(!RegisterRawInputDevices(devices,(uint)devices.Length,(uint)Marshal.SizeOf<RAWINPUTDEVICE>()))
                initializationStatus="Windows could not register Raw Input (error "+Marshal.GetLastWin32Error()+").";
            else initializationStatus="Windows XInput and HID Raw Input initialized.";
        }
        public static List<string> GetHidGamepadNames()
        {
            var names=new List<string>();
            // Read Windows' own Plug-and-Play friendly names (including Bluetooth names
            // such as "Wireless Controller" and "Xbox Wireless Controller").
            try
            {
                Type? locatorType=Type.GetTypeFromProgID("WbemScripting.SWbemLocator");
                if(locatorType!=null)
                {
                    dynamic locator=Activator.CreateInstance(locatorType)!;
                    dynamic service=locator.ConnectServer(".", @"root\\cimv2");
                    dynamic devices=service.ExecQuery("SELECT Name, PNPDeviceID FROM Win32_PnPEntity");
                    foreach(dynamic device in devices)
                    {
                        string name=Convert.ToString(device.Name)??"";
                        string id=Convert.ToString(device.PNPDeviceID)??"";
                        bool sony=id.Contains("VID_054C",StringComparison.OrdinalIgnoreCase);
                        bool xbox=id.Contains("VID_045E",StringComparison.OrdinalIgnoreCase);
                        if((sony||xbox)&&!string.IsNullOrWhiteSpace(name)&&!names.Contains(name,StringComparer.OrdinalIgnoreCase))
                            names.Add(name);
                    }
                    if(Marshal.IsComObject(devices))Marshal.FinalReleaseComObject(devices);
                    if(Marshal.IsComObject(service))Marshal.FinalReleaseComObject(service);
                    if(Marshal.IsComObject(locator))Marshal.FinalReleaseComObject(locator);
                }
            }
            catch(Exception ex){Program.Log("Windows Bluetooth/PnP name lookup unavailable: "+ex.Message);}
            uint count=0;GetRawInputDeviceList(IntPtr.Zero,ref count,(uint)Marshal.SizeOf<RAWINPUTDEVICELIST>());
            if(count==0)return names;IntPtr mem=Marshal.AllocHGlobal((int)(count*(uint)Marshal.SizeOf<RAWINPUTDEVICELIST>()));
            try{uint got=count;if(GetRawInputDeviceList(mem,ref got,(uint)Marshal.SizeOf<RAWINPUTDEVICELIST>())==uint.MaxValue)return names;
                int size=Marshal.SizeOf<RAWINPUTDEVICELIST>();
                for(int i=0;i<got;i++){var d=Marshal.PtrToStructure<RAWINPUTDEVICELIST>(IntPtr.Add(mem,i*size));if(d.dwType!=RIM_TYPEHID)continue;
                    string path=GetDeviceName(d.hDevice);if(string.IsNullOrWhiteSpace(path))continue;
                    if(path.Contains("IG_",StringComparison.OrdinalIgnoreCase)||path.Contains("VID_045E",StringComparison.OrdinalIgnoreCase)||path.Contains("VID_054C",StringComparison.OrdinalIgnoreCase)||path.Contains("VID_057E",StringComparison.OrdinalIgnoreCase)||path.Contains("VID_28DE",StringComparison.OrdinalIgnoreCase))
                    {
                        bool sony=path.Contains("VID_054C",StringComparison.OrdinalIgnoreCase);
                        bool xbox=path.Contains("VID_045E",StringComparison.OrdinalIgnoreCase);
                        bool alreadyNamed=names.Any(n=>sony?(n.Contains("Wireless Controller",StringComparison.OrdinalIgnoreCase)||n.Contains("DualSense",StringComparison.OrdinalIgnoreCase)||n.Contains("DualShock",StringComparison.OrdinalIgnoreCase)):xbox?n.Contains("Xbox",StringComparison.OrdinalIgnoreCase):false);
                        string label=sony?"Sony PlayStation controller (HID)":xbox?"Xbox HID controller (Microsoft)":"HID game controller";
                        if(!alreadyNamed&&!names.Contains(label))names.Add(label);
                    }
                }}finally{Marshal.FreeHGlobal(mem);}return names;
        }
        private static string GetDeviceName(IntPtr h)
        {uint n=0;GetRawInputDeviceInfo(h,RIDI_DEVICENAME,IntPtr.Zero,ref n);if(n==0)return "";IntPtr p=Marshal.AllocHGlobal((int)n*2);try{if(GetRawInputDeviceInfo(h,RIDI_DEVICENAME,p,ref n)==uint.MaxValue)return "";return Marshal.PtrToStringUni(p)??"";}finally{Marshal.FreeHGlobal(p);}}
        protected override void WndProc(ref Message m)
        {
            if(m.Msg==WM_INPUT)ProcessInput(m.LParam);
            else if(m.Msg==WM_INPUT_DEVICE_CHANGE)initializationStatus="Windows controller device list changed.";
            base.WndProc(ref m);
        }
        private static void ProcessInput(IntPtr handle)
        {
            uint size=0;GetRawInputData(handle,RID_INPUT,IntPtr.Zero,ref size,(uint)Marshal.SizeOf<RAWINPUTHEADER>());
            if(size<32||size>65536)return;IntPtr p=Marshal.AllocHGlobal((int)size);
            try{if(GetRawInputData(handle,RID_INPUT,p,ref size,(uint)Marshal.SizeOf<RAWINPUTHEADER>())==uint.MaxValue)return;
                var h=Marshal.PtrToStructure<RAWINPUTHEADER>(p);if(h.dwType!=RIM_TYPEHID)return;
                int reportSize=Marshal.ReadInt32(p,24),reportCount=Marshal.ReadInt32(p,28),offset=32;
                if(reportSize<8||reportCount<1||reportSize*reportCount>size-32)return;
                string path=GetDeviceName(h.hDevice);
                for(int r=0;r<reportCount;r++)
                {
                    byte[] data=new byte[reportSize];Marshal.Copy(IntPtr.Add(p,offset+r*reportSize),data,0,reportSize);
                    ParseHidReport(data);
                }
                lock(RawGate)rawDeviceName=path.Contains("VID_054C",StringComparison.OrdinalIgnoreCase)?"Sony PlayStation controller (HID)":path.Contains("VID_045E",StringComparison.OrdinalIgnoreCase)?"Microsoft Xbox controller (HID)":"HID game controller";
            }finally{Marshal.FreeHGlobal(p);}
        }
        private static void ParseHidReport(byte[] d)
        {
            int o=d[0]==0x31?3:d[0]==0x01?1:0;if(d.Length<o+9)return;
            byte hat=(byte)(d[o+4]&0x0f),face=d[o+4],b2=d[o+5],b3=d[o+6];
            uint mask=0;
            if((face&0x10)!=0)mask|=1u<<0;if((face&0x20)!=0)mask|=1u<<1;if((face&0x40)!=0)mask|=1u<<2;if((face&0x80)!=0)mask|=1u<<3;
            if((b2&0x10)!=0)mask|=1u<<4;if((b3&0x01)!=0)mask|=1u<<5;if((b2&0x20)!=0)mask|=1u<<6;
            if((b2&0x40)!=0)mask|=1u<<7;if((b2&0x80)!=0)mask|=1u<<8;
            if((b2&0x01)!=0)mask|=1u<<9;if((b2&0x02)!=0)mask|=1u<<10;
            if(hat==0||hat==1||hat==7)mask|=1u<<11;if(hat==1||hat==2||hat==3)mask|=1u<<12;
            if(hat==3||hat==4||hat==5)mask|=1u<<13;if(hat==5||hat==6||hat==7)mask|=1u<<14;
            lock(RawGate){rawButtons=mask;rawLX=(short)((d[o]-128)*256);rawLY=(short)((d[o+1]-128)*256);rawRX=(short)((d[o+2]-128)*256);rawRY=(short)((d[o+3]-128)*256);rawLT=d[o+7];rawRT=d[o+8];}
        }
        public void Dispose(){DestroyHandle();}
        [StructLayout(LayoutKind.Sequential)]private struct RAWINPUTDEVICE{public ushort usUsagePage,usUsage;public uint dwFlags;public IntPtr hwndTarget;}
        [StructLayout(LayoutKind.Sequential)]private struct RAWINPUTDEVICELIST{public IntPtr hDevice;public uint dwType;}
        [StructLayout(LayoutKind.Sequential)]private struct RAWINPUTHEADER{public uint dwType,dwSize;public IntPtr hDevice;public UIntPtr wParam;}
        [DllImport("user32.dll",SetLastError=true)]private static extern bool RegisterRawInputDevices(RAWINPUTDEVICE[] p,uint n,uint size);
        [DllImport("user32.dll",SetLastError=true)]private static extern uint GetRawInputDeviceList(IntPtr p,ref uint n,uint size);
        [DllImport("user32.dll",CharSet=CharSet.Unicode)]private static extern uint GetRawInputDeviceInfo(IntPtr h,uint cmd,IntPtr data,ref uint size);
        [DllImport("user32.dll",SetLastError=true)]private static extern uint GetRawInputData(IntPtr h,uint cmd,IntPtr data,ref uint size,uint headerSize);
    }
    [StructLayout(LayoutKind.Sequential)]private struct XINPUT_GAMEPAD{public ushort wButtons;public byte bLeftTrigger,bRightTrigger;public short sThumbLX,sThumbLY,sThumbRX,sThumbRY;}
    [StructLayout(LayoutKind.Sequential)]private struct XINPUT_STATE{public uint dwPacketNumber;public XINPUT_GAMEPAD Gamepad;}
    [StructLayout(LayoutKind.Explicit)]private struct INPUT{[FieldOffset(0)]public uint type;[FieldOffset(8)]public InputUnion U;}
    [StructLayout(LayoutKind.Explicit)]private struct InputUnion{[FieldOffset(0)]public MOUSEINPUT mi;[FieldOffset(0)]public KEYBDINPUT ki;}
    [StructLayout(LayoutKind.Sequential)]private struct MOUSEINPUT{public int dx,dy;public uint mouseData,dwFlags,time;public IntPtr dwExtraInfo;}
    [StructLayout(LayoutKind.Sequential)]private struct KEYBDINPUT{public ushort wVk,wScan;public uint dwFlags,time;public IntPtr dwExtraInfo;}
    [DllImport("xinput1_4.dll",EntryPoint="XInputGetState",ExactSpelling=true)]private static extern int XInputGetState14(uint i,out XINPUT_STATE s);
    [DllImport("xinput1_3.dll",EntryPoint="XInputGetState",ExactSpelling=true)]private static extern int XInputGetState13(uint i,out XINPUT_STATE s);
    [DllImport("user32.dll")]private static extern uint SendInput(uint n,INPUT[] inputs,int size);
    [DllImport("user32.dll")]private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll",CharSet=CharSet.Unicode)]private static extern int GetWindowText(IntPtr h,System.Text.StringBuilder s,int n);
    [DllImport("user32.dll")]private static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
}
