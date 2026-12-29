using System.Diagnostics;
using System.Reflection;
using System.Text.Json;
using System.Text;
using System.Text.RegularExpressions;
using System.Collections.Concurrent;
using Microsoft.Web.WebView2.WinForms;

namespace PlutanaLauncher;

public sealed class LauncherForm : Form
{
    private static readonly Color Bg = Color.FromArgb(10, 10, 10);
    private static readonly Color Surface = Color.FromArgb(20, 20, 20);
    private static readonly Color Surface2 = Color.FromArgb(30, 30, 30);
    private static readonly Color Line = Color.FromArgb(48, 48, 48);
    private static readonly Color White = Color.White;
    private static readonly Color Muted = Color.FromArgb(155, 155, 155);

    private readonly Panel nav = new() { Dock = DockStyle.Left, Width = 196, BackColor = Color.FromArgb(14, 14, 14) };
    private readonly Panel pageHost = new() { Dock = DockStyle.Fill, BackColor = Bg, Padding = new Padding(30, 24, 30, 24), AutoScroll = true };
    private readonly Label status = new() { AutoSize = true, ForeColor = Muted, Text = "READY" };
    private readonly Button launchButton = new() { Text = "PLAY  >", Width = 190, Height = 46 };
    private readonly TextBox username = new() { Text = "Player", Width = 260 };
    private readonly TextBox skinName = new() { Width = 250 };
    private readonly PictureBox avatar = new() { Width = 92, Height = 92, SizeMode = PictureBoxSizeMode.Zoom, BackColor = Surface2 };
    private readonly ComboBox versionPicker = new() { DropDownStyle = ComboBoxStyle.DropDownList, Width = 360 };
    private readonly Label versionDetails = new() { AutoSize = true, ForeColor = Muted };
    private readonly TrackBar memory = new() { Minimum = 1, Maximum = 32, Value = 4, TickFrequency = 1, Width = 280 };
    private readonly ComboBox performancePreset = new() { DropDownStyle = ComboBoxStyle.DropDownList, Width = 220 };
    private readonly TrackBar renderDistance = new() { Minimum = 2, Maximum = 32, Value = 12, TickFrequency = 2, Width = 280 };
    private readonly Label renderDistanceValue = new() { AutoSize = true, ForeColor = White };
    private readonly TrackBar maxFps = new() { Minimum = 30, Maximum = 260, Value = 120, TickFrequency = 30, Width = 280 };
    private readonly Label maxFpsValue = new() { AutoSize = true, ForeColor = White };
    private readonly ComboBox graphicsMode = new() { DropDownStyle = ComboBoxStyle.DropDownList, Width = 180 };
    private readonly ComboBox particlesMode = new() { DropDownStyle = ComboBoxStyle.DropDownList, Width = 180 };
    private readonly CheckBox smoothLighting = new() { Text = "Smooth lighting", Checked = true, AutoSize = true, ForeColor = White, BackColor = Surface };
    private readonly CheckBox enableVsync = new() { Text = "Vertical sync", Checked = true, AutoSize = true, ForeColor = White, BackColor = Surface };
    private readonly CheckBox startFullscreen = new() { Text = "Start in fullscreen", AutoSize = true, ForeColor = White, BackColor = Surface };
    private readonly Label memoryValue = new() { AutoSize = true, ForeColor = White };
    private readonly TextBox gameDirectory = new() { Width = 360 };
    private readonly TextBox javaPath = new() { Width = 360 };
    private readonly CheckBox portableJava = new() { Text = "Use portable Java 8 when available", Checked = true, AutoSize = true };
    private readonly CheckBox controllerEnabled = new() { Text = "Enable controller input", AutoSize = true, ForeColor = White, BackColor = Surface };
    private readonly ComboBox controllerHotkey = new() { DropDownStyle = ComboBoxStyle.DropDownList, Width = 140 };
    private readonly TrackBar controllerDeadzone = new() { Minimum = 5, Maximum = 45, Value = 18, TickFrequency = 5, Width = 260 };
    private readonly TrackBar controllerLook = new() { Minimum = 2, Maximum = 30, Value = 12, TickFrequency = 2, Width = 260 };
    private readonly TrackBar controllerTrigger = new() { Minimum = 5, Maximum = 90, Value = 35, TickFrequency = 5, Width = 260 };
    private readonly CheckBox invertLookY = new() { Text = "Invert right stick Y", AutoSize = true, ForeColor = White, BackColor = Surface };
    private readonly Label controllerDevice = new() { AutoSize = true, ForeColor = Muted, Text = "Searching for controllers..." };
    private readonly ControllerService controllerService = new();
    private WebView2? controller3DViewer;
    private const string Controller3DUrl = "https://online-controller-tester.vercel.app/";
    private readonly System.Windows.Forms.Timer controllerRefresh = new() { Interval = 1500 };
    private readonly FlowLayoutPanel downloadList = new() { Location = new Point(14, 126), Size = new Size(720, 142), FlowDirection = FlowDirection.TopDown, WrapContents = false, AutoScroll = true, BackColor = Surface };
    private readonly ToolTip downloadHover = new() { AutoPopDelay = 12000, InitialDelay = 350, ReshowDelay = 100, ShowAlways = true };
    private readonly ConcurrentQueue<string> pendingDownloadEvents = new();
    private readonly System.Windows.Forms.Timer downloadUiTimer = new() { Interval = 120 };
    private readonly Dictionary<string, (Panel Row, Panel Fill, Label State, Label Name)> downloadRows = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, (long Done, long Total, string State, DateTime Updated)> downloadProgress = new(StringComparer.OrdinalIgnoreCase);
    private readonly List<string> activeDownloadOrder = new();
    private readonly List<string> completedRowOrder = new();
    private int completedDownloadCount;
    private int failedDownloadCount;
    private readonly Label currentInstallName = MakeLabel("WAITING FOR INSTALLATION", 11, true, White);
    private readonly Label currentInstallState = MakeLabel("IDLE", 8, true, Muted);
    private readonly Label currentInstallDetails = MakeLabel("Installation tasks will appear here.", 8, false, Muted);
    private readonly Panel currentInstallTrack = new() { Location = new Point(18, 53), Size = new Size(684, 12), BackColor = Color.FromArgb(48, 48, 48) };
    private readonly Panel currentInstallFill = new() { Location = Point.Empty, Size = new Size(0, 12), BackColor = Color.FromArgb(255, 205, 55) };
    private readonly Panel currentInstallPanel = new() { Location = new Point(14, 14), Size = new Size(720, 100), BackColor = Surface };
    private readonly RichTextBox log = new() { ReadOnly = true, BackColor = Color.FromArgb(7, 7, 7), ForeColor = Color.FromArgb(220, 220, 220), BorderStyle = BorderStyle.None, Font = new Font("Consolas", 9.5f), Dock = DockStyle.Fill };
    private readonly string settingsPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Plutana", "launcher.json");
    private readonly List<VersionEntry> versions = new();
    private Process? activeProcess;
    private string corePath = "";
    private string currentPage = "Home";
    private string skinLookup = "Player";
    private bool applyingPerformancePreset;

    private sealed class VersionEntry
    {
        public string Name { get; init; } = "";
        public string Directory { get; init; } = "";
        public string Id { get; init; } = "";
        public string Jar { get; init; } = "";
        public string Json { get; init; } = "";
        public override string ToString() => Name;
    }

    public LauncherForm()
    {
        Text = "Plutana Launcher";
        Program.Log("LauncherForm constructor entered.");
        StartPosition = FormStartPosition.CenterScreen;
        MinimumSize = new Size(980, 650);
        Size = new Size(1120, 740);
        BackColor = Bg;
        ForeColor = White;
        Font = new Font("Segoe UI", 9.5f);
        FormBorderStyle = FormBorderStyle.None;
        MaximizeBox = false;
        BuildShell();
        controllerHotkey.Items.AddRange(new object[] { "F6", "F7", "F8", "F9", "F10", "F11", "F12" });
        performancePreset.Items.AddRange(new object[] { "Low-end", "Balanced", "High-end", "Custom" });
        graphicsMode.Items.AddRange(new object[] { "Fast", "Fancy" });
        particlesMode.Items.AddRange(new object[] { "Minimal", "Decreased", "All" });
        LoadSettings();
        WireSettingsEvents();
        if (controllerHotkey.SelectedItem == null) controllerHotkey.SelectedItem = "F8";
        LoadVersions();
        ShowPage("Home");
        Shown += (_, _) => { Program.Log("Launcher window shown."); UpdateAvatar(username.Text); };
        FormClosing += (_, _) => { SaveSettings(); controllerRefresh.Stop(); downloadUiTimer.Stop(); controllerService.Dispose(); };
        controllerRefresh.Tick += (_, _) => RefreshControllerStatus();
        controllerRefresh.Start();
        downloadUiTimer.Tick += (_, _) => DrainDownloadEvents();
        downloadUiTimer.Start();
    }

    private void BuildShell()
    {
        var root = new Panel { Dock = DockStyle.Fill, BackColor = Bg };
        Controls.Add(root);
        var titleBar = new Panel { Dock = DockStyle.Top, Height = 38, BackColor = Color.FromArgb(14, 14, 14) };
        root.Controls.Add(titleBar);
        titleBar.MouseDown += DragWindow;
        var title = new Label { Text = "PLUTANA", AutoSize = true, Font = new Font("Segoe UI", 9, FontStyle.Bold), ForeColor = White, Location = new Point(16, 10) };
        titleBar.Controls.Add(title);
        title.MouseDown += DragWindow;
        status.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        status.Location = new Point(Width - 150, 11);
        titleBar.Controls.Add(status);
        var minimize = new Button { Text = "—", Size = new Size(38, 30), Anchor = AnchorStyles.Top | AnchorStyles.Right, Location = new Point(Width - 90, 4) };
        var close = new Button { Text = "×", Size = new Size(38, 30), Anchor = AnchorStyles.Top | AnchorStyles.Right, Location = new Point(Width - 46, 4) };
        StyleButton(minimize, Surface2, White); StyleButton(close, Surface2, White);
        minimize.Click += (_, _) => WindowState = FormWindowState.Minimized;
        close.Click += (_, _) => Close();
        titleBar.Controls.Add(minimize); titleBar.Controls.Add(close);
        titleBar.Resize += (_, _) => { status.Left = titleBar.Width - 205; minimize.Left = titleBar.Width - 90; close.Left = titleBar.Width - 46; };

        root.Controls.Add(pageHost);
        root.Controls.Add(nav);
        var brand = new Label { Text = "PLUTANA", Font = new Font("Segoe UI", 20, FontStyle.Bold), ForeColor = White, AutoSize = true, Location = new Point(18, 24) };
        nav.Controls.Add(brand);
        AddNav("HOME", "Home", 82);
        AddNav("VERSIONS", "Versions", 130);
        AddNav("PROFILE", "Profile", 178);
        AddNav("SETTINGS", "Settings", 226);
        AddNav("CONTROLLER", "Controller", 274);
        AddNav("CONSOLE", "Console", 322);

        StyleButton(launchButton, White, Color.Black);
        launchButton.Font = new Font("Segoe UI", 10, FontStyle.Bold);
        launchButton.Click += async (_, _) => await LaunchClient();
    }

    private void DragWindow(object? sender, MouseEventArgs e)
    {
        if (e.Button != MouseButtons.Left) return;
        ReleaseCapture();
        SendMessage(Handle, 0xA1, 0x2, 0);
    }

    [System.Runtime.InteropServices.DllImport("user32.dll")] private static extern bool ReleaseCapture();
    [System.Runtime.InteropServices.DllImport("user32.dll")] private static extern nint SendMessage(nint hWnd, int msg, nint wParam, nint lParam);

    private void AddNav(string text, string page, int y)
    {
        var b = new Button { Text = text, Tag = page, Location = new Point(12, y), Size = new Size(168, 38), TextAlign = ContentAlignment.MiddleLeft, FlatStyle = FlatStyle.Flat, BackColor = nav.BackColor, ForeColor = Muted, Font = new Font("Segoe UI", 8.5f, FontStyle.Bold), Cursor = Cursors.Hand, Padding = new Padding(12, 0, 0, 0) };
        b.FlatAppearance.BorderSize = 0;
        b.FlatAppearance.MouseOverBackColor = Surface2;
        b.Click += (_, _) => ShowPage(page);
        nav.Controls.Add(b);
    }

    private void ShowPage(string page)
    {
        currentPage = page;
        pageHost.Controls.Clear();
        if (page == "Home") BuildHome();
        else if (page == "Versions") BuildVersions();
        else if (page == "Profile") BuildProfile();
        else if (page == "Settings") BuildSettings();
        else if (page == "Controller") BuildController();
        else BuildConsole();
        foreach (Control c in nav.Controls)
            if (c is Button b && b.Tag is string tag)
            {
                bool selected = tag == page;
                b.ForeColor = selected ? White : Muted;
                b.BackColor = selected ? Surface2 : nav.BackColor;
                b.FlatAppearance.BorderSize = 0;
            }
    }

    private Label Heading(string text, int y = 0)
    {
        var l = MakeLabel(text, 22, true, White);
        l.Location = new Point(0, y);
        pageHost.Controls.Add(l);
        return l;
    }

    private void BuildHome()
    {
        Heading("PLAY", 0);
        var welcome = MakeLabel("Choose a client version and jump into the game.", 9.5f, false, Muted);
        welcome.Location = new Point(2, 38); pageHost.Controls.Add(welcome);

        var profileCard = Card(0, 82, 780, 140);
        pageHost.Controls.Add(profileCard);
        avatar.Location = new Point(22, 22); profileCard.Controls.Add(avatar);
        var playerLabel = MakeLabel("PLAYER PROFILE", 8, true, Muted); playerLabel.Location = new Point(136, 26); profileCard.Controls.Add(playerLabel);
        var playerName = MakeLabel(username.Text, 17, true, White); playerName.Name = "homePlayerName"; playerName.Location = new Point(136, 52); profileCard.Controls.Add(playerName);
        var edit = MakeButton("EDIT PROFILE", Surface2, White, 130, 34); edit.Location = new Point(136, 92); edit.Click += (_, _) => ShowPage("Profile"); profileCard.Controls.Add(edit);

        var versionCard = Card(0, 246, 780, 172);
        pageHost.Controls.Add(versionCard);
        var versionTitle = MakeLabel("SELECTED VERSION", 8, true, Muted); versionTitle.Location = new Point(22, 20); versionCard.Controls.Add(versionTitle);
        versionPicker.Location = new Point(22, 50); StyleCombo(versionPicker); versionPicker.Width = 380; versionCard.Controls.Add(versionPicker);
        versionDetails.Location = new Point(22, 94); versionCard.Controls.Add(versionDetails);
        var manage = MakeButton("MANAGE VERSIONS", Surface2, White, 155, 38); manage.Location = new Point(430, 48); manage.Click += (_, _) => ShowPage("Versions"); versionCard.Controls.Add(manage);
        launchButton.Location = new Point(22, 124); versionCard.Controls.Add(launchButton);

        var hint = MakeLabel("Versions are loaded from  versions\\<client-folder>\\  (JAR + JSON inside each folder).", 8.5f, false, Muted);
        hint.Location = new Point(2, 444); pageHost.Controls.Add(hint);
        RefreshHomePlayerName();
        UpdateVersionDetails();
    }

    private void BuildVersions()
    {
        Heading("VERSIONS", 0);
        var desc = MakeLabel("Every folder inside the versions directory is scanned for its matching JAR and JSON.", 9.5f, false, Muted);
        desc.Location = new Point(2, 38); pageHost.Controls.Add(desc);
        var card = Card(0, 82, 780, 330); pageHost.Controls.Add(card);
        var label = MakeLabel("INSTALLED CLIENTS", 8, true, Muted); label.Location = new Point(22, 20); card.Controls.Add(label);
        versionPicker.Location = new Point(22, 54); versionPicker.Width = 500; StyleCombo(versionPicker); card.Controls.Add(versionPicker);
        versionDetails.Location = new Point(22, 102); card.Controls.Add(versionDetails);
        var refresh = MakeButton("REFRESH", Surface2, White, 110, 36); refresh.Location = new Point(22, 154); refresh.Click += (_, _) => LoadVersions(); card.Controls.Add(refresh);
        var open = MakeButton("OPEN VERSIONS FOLDER", Surface2, White, 190, 36); open.Location = new Point(144, 154); open.Click += (_, _) => { var p = Path.Combine(AppContext.BaseDirectory, "versions"); Directory.CreateDirectory(p); Process.Start(new ProcessStartInfo("explorer.exe", p) { UseShellExecute = true }); }; card.Controls.Add(open);
        launchButton.Location = new Point(22, 220); card.Controls.Add(launchButton);
        var structure = MakeLabel("Example: versions\\Plutana-1.16.5\\Plutana-1.16.5.jar + Plutana-1.16.5.json", 8.5f, false, Muted);
        structure.Location = new Point(2, 436); pageHost.Controls.Add(structure);
    }

    private void BuildProfile()
    {
        Heading("PLAYER PROFILE", 0);
        var desc = MakeLabel("Set the offline player name and choose a skin preview.", 9.5f, false, Muted);
        desc.Location = new Point(2, 38); pageHost.Controls.Add(desc);
        var card = Card(0, 82, 780, 380); pageHost.Controls.Add(card);
        avatar.Location = new Point(28, 28); avatar.Size = new Size(116, 116); card.Controls.Add(avatar);
        var nameLabel = MakeLabel("PLAYER NAME", 8, true, Muted); nameLabel.Location = new Point(174, 30); card.Controls.Add(nameLabel);
        username.Location = new Point(174, 56); StyleTextBox(username); username.Width = 300; card.Controls.Add(username);
        var nameHint = MakeLabel("Offline profile name used when starting Minecraft.", 8.5f, false, Muted); nameHint.Location = new Point(174, 90); card.Controls.Add(nameHint);
        var skinLabel = MakeLabel("SKIN LOOKUP", 8, true, Muted); skinLabel.Location = new Point(28, 174); card.Controls.Add(skinLabel);
        skinName.Location = new Point(28, 202); StyleTextBox(skinName); skinName.Width = 300; skinName.Text = skinLookup; card.Controls.Add(skinName);
        var apply = MakeButton("PREVIEW SKIN", White, Color.Black, 140, 36); apply.Location = new Point(342, 200); apply.Click += (_, _) => { skinLookup = skinName.Text.Trim(); UpdateAvatar(skinLookup); }; card.Controls.Add(apply);
        var usePlayer = MakeButton("USE MY NAME", Surface2, White, 130, 36); usePlayer.Location = new Point(492, 200); usePlayer.Click += (_, _) => { skinLookup = username.Text.Trim(); skinName.Text = skinLookup; UpdateAvatar(skinLookup); }; card.Controls.Add(usePlayer);
        var save = MakeButton("SAVE PROFILE", White, Color.Black, 150, 40); save.Location = new Point(28, 274); save.Click += (_, _) => { if (!IsValidPlayerName(username.Text)) { MessageBox.Show(this, "Use a Minecraft-compatible name (3–16 letters, numbers or underscores)."); return; } SaveSettings(); RefreshHomePlayerName(); UpdateAvatar(username.Text); SetStatus("PROFILE SAVED"); }; card.Controls.Add(save);
        var api = MakeLabel("This is currently a skin/avatar preview, not an in-game skin uploader. Java Edition offline profiles cannot publish custom skins to vanilla multiplayer; that requires Microsoft/Minecraft account authentication or a client/server skin implementation. Skin preview uses MCHeads.", 8.2f, false, Muted);
        api.MaximumSize = new Size(710, 0); api.Location = new Point(28, 330); card.Controls.Add(api);
    }

    private void WireSettingsEvents()
    {
        performancePreset.SelectedIndexChanged += (_, _) => ApplyPerformancePreset(performancePreset.SelectedItem?.ToString() ?? "Custom");
        memory.ValueChanged += (_, _) => { memoryValue.Text = memory.Value + " GB"; MarkCustomPreset(); };
        renderDistance.ValueChanged += (_, _) => { renderDistanceValue.Text = renderDistance.Value + " chunks"; MarkCustomPreset(); };
        maxFps.ValueChanged += (_, _) => { maxFpsValue.Text = maxFps.Value + " FPS"; MarkCustomPreset(); };
        graphicsMode.SelectedIndexChanged += (_, _) => MarkCustomPreset();
        particlesMode.SelectedIndexChanged += (_, _) => MarkCustomPreset();
        smoothLighting.CheckedChanged += (_, _) => MarkCustomPreset();
        enableVsync.CheckedChanged += (_, _) => MarkCustomPreset();
        startFullscreen.CheckedChanged += (_, _) => MarkCustomPreset();
    }

    private void BuildSettings()
    {
        Heading("SETTINGS", 0);
        var card = Card(0, 68, 780, 850); pageHost.Controls.Add(card);
        int y = 20;
        AddFieldLabel(card, "PERFORMANCE PRESET", ref y);
        performancePreset.Location = new Point(22, y); StyleCombo(performancePreset); card.Controls.Add(performancePreset); y += 52;
        AddFieldLabel(card, "JAVA MEMORY ALLOCATION", ref y);
        memory.Location = new Point(22, y); memory.BackColor = Surface; card.Controls.Add(memory);
        memoryValue.Location = new Point(320, y + 12); card.Controls.Add(memoryValue); y += 62;
        AddFieldLabel(card, "RENDER DISTANCE", ref y);
        renderDistance.Location = new Point(22, y); renderDistance.BackColor = Surface; card.Controls.Add(renderDistance);
        renderDistanceValue.Location = new Point(320, y + 12); card.Controls.Add(renderDistanceValue); y += 62;
        AddFieldLabel(card, "MAXIMUM FPS", ref y);
        maxFps.Location = new Point(22, y); maxFps.BackColor = Surface; card.Controls.Add(maxFps);
        maxFpsValue.Location = new Point(320, y + 12); card.Controls.Add(maxFpsValue); y += 62;
        AddFieldLabel(card, "GRAPHICS QUALITY", ref y);
        graphicsMode.Location = new Point(22, y); StyleCombo(graphicsMode); card.Controls.Add(graphicsMode);
        AddFieldLabel(card, "PARTICLE QUALITY", ref y);
        particlesMode.Location = new Point(250, y - 22); StyleCombo(particlesMode); card.Controls.Add(particlesMode); y += 48;
        smoothLighting.Location = new Point(22, y); card.Controls.Add(smoothLighting);
        enableVsync.Location = new Point(250, y); card.Controls.Add(enableVsync); y += 36;
        startFullscreen.Location = new Point(22, y); card.Controls.Add(startFullscreen); y += 52;
        AddFieldLabel(card, "GAME DIRECTORY", ref y);
        gameDirectory.Location = new Point(22, y); StyleTextBox(gameDirectory); card.Controls.Add(gameDirectory);
        var browseGame = MakeButton("BROWSE", Surface2, White, 100, 30); browseGame.Location = new Point(398, y - 2); browseGame.Click += (_, _) => BrowseFolder(gameDirectory); card.Controls.Add(browseGame); y += 56;
        AddFieldLabel(card, "JAVA RUNTIME", ref y);
        portableJava.Location = new Point(22, y); portableJava.ForeColor = White; portableJava.BackColor = Surface; card.Controls.Add(portableJava); y += 36;
        javaPath.Location = new Point(22, y); StyleTextBox(javaPath); card.Controls.Add(javaPath);
        var browseJava = MakeButton("JAVA.EXE", Surface2, White, 100, 30); browseJava.Location = new Point(398, y - 2); browseJava.Click += (_, _) => BrowseJava(); card.Controls.Add(browseJava); y += 54;
        var install = MakeButton("INSTALL PORTABLE JAVA 8", Surface2, White, 220, 38); install.Location = new Point(22, y); install.Click += async (_, _) => await RunCore("--install-java"); card.Controls.Add(install);
        var save = MakeButton("SAVE SETTINGS", White, Color.Black, 160, 38); save.Location = new Point(258, y); save.Click += (_, _) => { SaveSettings(); ApplyMinecraftOptions(); SetStatus("SETTINGS SAVED"); }; card.Controls.Add(save);
        memoryValue.Text = memory.Value + " GB"; renderDistanceValue.Text = renderDistance.Value + " chunks"; maxFpsValue.Text = maxFps.Value + " FPS";
        if (performancePreset.SelectedIndex < 0) performancePreset.SelectedItem = "Balanced";
        if (graphicsMode.SelectedIndex < 0) graphicsMode.SelectedItem = "Fancy";
        if (particlesMode.SelectedIndex < 0) particlesMode.SelectedItem = "All";
    }

    private void MarkCustomPreset()
    {
        if (!applyingPerformancePreset && performancePreset.IsHandleCreated && performancePreset.SelectedItem?.ToString() != "Custom")
            performancePreset.SelectedItem = "Custom";
    }

    private void ApplyPerformancePreset(string preset)
    {
        if (preset == "Custom") return;
        bool low = preset == "Low-end", high = preset == "High-end";
        applyingPerformancePreset = true;
        try
        {
            // Keep the heap conservative: larger allocations do not automatically improve FPS.
            memory.Value = low ? 1 : high ? 4 : 3;
            renderDistance.Value = low ? 6 : high ? 20 : 12;
            maxFps.Value = low ? 60 : high ? 240 : 120;
            graphicsMode.SelectedItem = low ? "Fast" : "Fancy";
            particlesMode.SelectedItem = low ? "Minimal" : high ? "All" : "Decreased";
            smoothLighting.Checked = !low;
            enableVsync.Checked = !high;
            if (preset == "Low-end") startFullscreen.Checked = false;
        }
        finally { applyingPerformancePreset = false; }
    }

    private void ApplyMinecraftOptions()
    {
        try
        {
            var dir = Path.Combine(AppContext.BaseDirectory, ".minecraft");
            Directory.CreateDirectory(dir);
            var path = Path.Combine(dir, "options.txt");
            var values = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            if (File.Exists(path))
                foreach (var line in File.ReadAllLines(path))
                {
                    int split = line.IndexOf(':');
                    if (split > 0) values[line[..split]] = line[(split + 1)..];
                }
            values["renderDistance"] = renderDistance.Value.ToString();
            values["maxFps"] = maxFps.Value.ToString();
            values["graphics"] = graphicsMode.SelectedItem?.ToString() == "Fast" ? "0" : "1";
            values["particles"] = particlesMode.SelectedItem?.ToString() switch { "Minimal" => "2", "Decreased" => "1", _ => "0" };
            values["smoothLighting"] = smoothLighting.Checked ? "true" : "false";
            values["enableVsync"] = enableVsync.Checked ? "true" : "false";
            values["fullscreen"] = startFullscreen.Checked ? "true" : "false";
            File.WriteAllLines(path, values.Select(x => x.Key + ":" + x.Value));
            Program.Log("Applied Minecraft graphics options to " + path);
        }
        catch (Exception ex) { Program.Log("Could not apply Minecraft options: " + ex); }
    }


    private void BuildController()
    {
        Heading("CONTROLLER", 0);
        var desc = MakeLabel("Bedrock-style gamepad controls for Minecraft Java. Keep this launcher open while playing.", 9.5f, false, Muted);
        desc.Location = new Point(2, 38); pageHost.Controls.Add(desc);
        var deviceCard = Card(0, 76, 780, 108); pageHost.Controls.Add(deviceCard);
        var deviceTitle = MakeLabel("CONNECTED CONTROLLER", 8, true, Muted); deviceTitle.Location = new Point(22, 16); deviceCard.Controls.Add(deviceTitle);
        controllerDevice.Location = new Point(22, 43); deviceCard.Controls.Add(controllerDevice);
        var refresh = MakeButton("SCAN AGAIN", Surface2, White, 120, 34); refresh.Location = new Point(630, 36);
        refresh.Click += (_, _) => RefreshControllerStatus(); deviceCard.Controls.Add(refresh);
        var controls = Card(0, 198, 780, 320); pageHost.Controls.Add(controls);
        controllerEnabled.Location = new Point(22, 20);
        controllerEnabled.CheckedChanged += (_, _) => { controllerService.Enabled = controllerEnabled.Checked; SetStatus(controllerEnabled.Checked ? "CONTROLLER ON" : "CONTROLLER OFF"); SaveSettings(); };
        controls.Controls.Add(controllerEnabled);
        var hotkeyLabel = MakeLabel("TOGGLE KEY", 8, true, Muted); hotkeyLabel.Location = new Point(22, 58); controls.Controls.Add(hotkeyLabel);
        controllerHotkey.Location = new Point(22, 82); StyleCombo(controllerHotkey);
        controllerHotkey.SelectedIndexChanged += (_, _) => { RegisterControllerHotkey(); SaveSettings(); }; controls.Controls.Add(controllerHotkey);
        var preset = MakeButton("BEDROCK-STYLE PRESET", White, Color.Black, 190, 34); preset.Location = new Point(190, 80);
        preset.Click += (_, _) => { controllerDeadzone.Value = 18; controllerLook.Value = 12; controllerTrigger.Value = 35; invertLookY.Checked = false; RefreshControllerStatus(); SaveSettings(); }; controls.Controls.Add(preset);
        var dzLabel = MakeLabel("STICK DEADZONE", 8, true, Muted); dzLabel.Location = new Point(22, 132); controls.Controls.Add(dzLabel);
        controllerDeadzone.Location = new Point(22, 152); controllerDeadzone.BackColor = Surface; controls.Controls.Add(controllerDeadzone);
        var lookLabel = MakeLabel("LOOK SENSITIVITY", 8, true, Muted); lookLabel.Location = new Point(350, 132); controls.Controls.Add(lookLabel);
        controllerLook.Location = new Point(350, 152); controllerLook.BackColor = Surface; controls.Controls.Add(controllerLook);
        var triggerLabel = MakeLabel("TRIGGER ACTIVATION", 8, true, Muted); triggerLabel.Location = new Point(22, 218); controls.Controls.Add(triggerLabel);
        controllerTrigger.Location = new Point(22, 238); controllerTrigger.BackColor = Surface; controls.Controls.Add(controllerTrigger);
        invertLookY.Location = new Point(350, 244); controls.Controls.Add(invertLookY);
        var mapping = Card(0, 536, 780, 150); pageHost.Controls.Add(mapping);
        var mapTitle = MakeLabel("DEFAULT JAVA MAPPING", 8, true, Muted); mapTitle.Location = new Point(22, 16); mapping.Controls.Add(mapTitle);
        var mapText = MakeLabel("Left stick: WASD     Right stick: camera\nA: Jump     B: Sneak     X: Inventory     Y: Drop\nLT: Use item     RT: Attack     LB / RB: Previous / next hotbar slot", 9, false, White);
        mapText.Location = new Point(22, 44); mapping.Controls.Add(mapText);
        var note = MakeLabel("XInput drives live controls. Legacy joystick axes now use each device's reported minimum and maximum values.", 8.2f, false, Muted);
        note.Location = new Point(2, 698); pageHost.Controls.Add(note);

        // Embedded interactive 3D controller tester. It selects the matching Xbox
        // or DualSense model and animates sticks, triggers, and buttons from Gamepad API.
        var viewerCard = Card(0, 724, 780, 438); pageHost.Controls.Add(viewerCard);
        var viewerTitle = MakeLabel("LIVE 3D CONTROLLER", 8, true, Muted);
        viewerTitle.Location = new Point(18, 16); viewerCard.Controls.Add(viewerTitle);
        var viewerHint = MakeLabel("Press a controller button once to activate input. Drag to orbit; scroll to zoom.", 8.2f, false, Muted);
        viewerHint.Location = new Point(18, 38); viewerCard.Controls.Add(viewerHint);
        var openViewer = MakeButton("OPEN FULL VIEW", Surface2, White, 142, 30);
        openViewer.Location = new Point(620, 12);
        openViewer.Click += (_, _) => OpenController3DViewer();
        viewerCard.Controls.Add(openViewer);
        var viewerFallback = MakeLabel("Loading the 3D controller viewer…", 9, false, Muted);
        viewerFallback.Location = new Point(22, 210);
        viewerFallback.MaximumSize = new Size(700, 0);
        viewerCard.Controls.Add(viewerFallback);
        controller3DViewer = new WebView2
        {
            Location = new Point(14, 66),
            Size = new Size(752, 354),
            BackColor = Surface,
            Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right
        };
        viewerCard.Controls.Add(controller3DViewer);
        _ = InitializeController3DViewer(controller3DViewer, viewerFallback);

        var calibrationHint = MakeLabel("Leave both sticks untouched, then calibrate to remove resting drift.", 8.2f, false, Muted);
        calibrationHint.Location = new Point(22, 282); controls.Controls.Add(calibrationHint);
        var calibrate = MakeButton("CALIBRATE STICK CENTER", Surface2, White, 220, 32);
        calibrate.Location = new Point(530, 274);
        calibrate.Click += async (_, _) =>
        {
            calibrate.Enabled = false;
            controllerDevice.Text = "Keep both sticks untouched while sampling…";
            bool ok = await controllerService.CalibrateStickCentersAsync();
            if (ok)
            {
                SaveSettings();
                controllerDevice.Text = "Stick centers calibrated and saved.";
                SetStatus("STICKS CALIBRATED");
            }
            else
            {
                controllerDevice.Text = "No controller input found; calibration was not saved.";
                SetStatus("CONTROLLER NOT FOUND");
            }
            calibrate.Enabled = true;
        };
        controls.Controls.Add(calibrate);
        RefreshControllerStatus();
    }

    private async Task InitializeController3DViewer(WebView2 viewer, Label fallback)
    {
        try
        {
            await viewer.EnsureCoreWebView2Async();
            if (viewer.IsDisposed || IsDisposed) return;
            viewer.CoreWebView2.Settings.IsStatusBarEnabled = false;
            viewer.CoreWebView2.Settings.AreDefaultContextMenusEnabled = false;
            viewer.Source = new Uri(Controller3DUrl);
            fallback.Visible = false;
        }
        catch (Exception ex)
        {
            Program.Log("3D controller viewer could not initialize: " + ex);
            if (viewer.IsDisposed || fallback.IsDisposed || IsDisposed) return;
            viewer.Visible = false;
            fallback.Text = "The embedded 3D view needs Microsoft Edge WebView2 Runtime and an internet connection. Use OPEN FULL VIEW to open the Xbox / PlayStation 3D tester in your browser.";
            fallback.Visible = true;
        }
    }

    private static void OpenController3DViewer()
    {
        try { Process.Start(new ProcessStartInfo(Controller3DUrl) { UseShellExecute = true }); }
        catch (Exception ex) { MessageBox.Show("Could not open the 3D controller viewer: " + ex.Message); }
    }
    private void RefreshControllerStatus()
    {
        var devices = ControllerService.GetConnectedDevices();
        controllerDevice.Text = devices.Count == 0 ? "No XInput controller found. Xbox-compatible USB / Bluetooth pads are supported." : string.Join("  |  ", devices);
        controllerService.Deadzone = controllerDeadzone.Value / 100.0f;
        controllerService.LookSensitivity = controllerLook.Value / 10.0f;
        controllerService.TriggerThreshold = controllerTrigger.Value / 100.0f;
        controllerService.InvertLookY = invertLookY.Checked;
    }
    private const int ControllerHotkeyId = 0x504C;
    private void RegisterControllerHotkey()
    {
        if (!IsHandleCreated) return;
        ControllerService.UnregisterHotkey(Handle, ControllerHotkeyId);
        int vk = controllerHotkey.SelectedItem?.ToString() switch
        {
            "F6" => 0x75, "F7" => 0x76, "F9" => 0x78, "F10" => 0x79, "F11" => 0x7A, "F12" => 0x7B, _ => 0x77
        };
        if (!ControllerService.RegisterHotkey(Handle, ControllerHotkeyId, vk))
            AppendLog("Could not register controller hotkey; another application may already use it.");
    }
    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        if (controllerHotkey.Items.Count > 0) RegisterControllerHotkey();
    }
    protected override void OnHandleDestroyed(EventArgs e)
    {
        ControllerService.UnregisterHotkey(Handle, ControllerHotkeyId);
        base.OnHandleDestroyed(e);
    }
    protected override void WndProc(ref Message m)
    {
        if (m.Msg == 0x0312 && m.WParam.ToInt32() == ControllerHotkeyId)
            controllerEnabled.Checked = !controllerEnabled.Checked;
        base.WndProc(ref m);
    }

    private void BuildConsole()
    {
        Heading("INSTALLATION", 0);
        var subtitle = MakeLabel("Live installation progress · active downloads first · completed tasks below", 9, false, Muted);
        subtitle.Location = new Point(2, 36); pageHost.Controls.Add(subtitle);
        var frame = Card(0, 62, 780, 510); frame.Padding = new Padding(14); pageHost.Controls.Add(frame);
        foreach (Control oldRow in downloadList.Controls) oldRow.Dispose();
        downloadList.Controls.Clear(); downloadRows.Clear(); downloadProgress.Clear(); activeDownloadOrder.Clear(); completedRowOrder.Clear();
        completedDownloadCount = 0; failedDownloadCount = 0;
        currentInstallPanel.Controls.Clear();
        currentInstallName.Location = new Point(18, 12); currentInstallState.Location = new Point(570, 14); currentInstallState.Width = 130; currentInstallState.TextAlign = ContentAlignment.TopRight;
        currentInstallDetails.Location = new Point(18, 72);
        currentInstallTrack.Controls.Clear(); currentInstallFill.Size = new Size(0, 12); currentInstallTrack.Controls.Add(currentInstallFill);
        currentInstallPanel.Controls.Add(currentInstallName); currentInstallPanel.Controls.Add(currentInstallState);
        currentInstallPanel.Controls.Add(currentInstallTrack); currentInstallPanel.Controls.Add(currentInstallDetails);
        frame.Controls.Add(log);
        log.Dock = DockStyle.None; log.Location = new Point(14, 282); log.Size = new Size(720, 198); log.Anchor = AnchorStyles.Top | AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right;
        frame.Controls.Add(downloadList);
        frame.Controls.Add(currentInstallPanel);
        var clear = MakeButton("CLEAR LOG", Surface2, White, 110, 32); clear.Location = new Point(0, 582); clear.Click += (_, _) => log.Clear(); pageHost.Controls.Add(clear);
    }

    private void AddFieldLabel(Panel p, string text, ref int y)
    {
        var l = MakeLabel(text, 8, true, Muted); l.Location = new Point(22, y); p.Controls.Add(l); y += 22;
    }

    private Panel Card(int x, int y, int width, int height)
    {
        var p = new Panel { Location = new Point(x, y), Size = new Size(width, height), BackColor = Surface, Padding = new Padding(1) };
        p.Paint += (_, e) => { using var pen = new Pen(Line); e.Graphics.DrawRectangle(pen, 0, 0, p.Width - 1, p.Height - 1); };
        return p;
    }

    private void LoadVersions()
    {
        versions.Clear();
        var root = Path.Combine(AppContext.BaseDirectory, "versions");
        Directory.CreateDirectory(root);
        foreach (var dir in Directory.GetDirectories(root).OrderBy(Path.GetFileName, StringComparer.OrdinalIgnoreCase))
        {
            try
            {
                var jsonFiles = Directory.GetFiles(dir, "*.json");
                foreach (var json in jsonFiles)
                {
                    using var doc = JsonDocument.Parse(File.ReadAllText(json));
                    var id = doc.RootElement.TryGetProperty("id", out var idNode) ? idNode.GetString() : null;
                    if (string.IsNullOrWhiteSpace(id)) continue;
                    var jar = Path.Combine(dir, id + ".jar");
                    if (!File.Exists(jar))
                    {
                        var candidate = Path.Combine(dir, Path.GetFileNameWithoutExtension(json) + ".jar");
                        if (File.Exists(candidate)) jar = candidate;
                        else continue;
                    }
                    versions.Add(new VersionEntry { Name = Path.GetFileName(dir), Directory = dir, Id = id, Jar = jar, Json = json });
                    break;
                }
            }
            catch (Exception ex) { Program.Log("Skipping invalid version folder " + dir + ": " + ex.Message); }
        }
        var previous = (versionPicker.SelectedItem as VersionEntry)?.Directory;
        versionPicker.BeginUpdate();
        versionPicker.Items.Clear();
        foreach (var v in versions) versionPicker.Items.Add(v);
        var index = previous == null ? -1 : versions.FindIndex(v => string.Equals(v.Directory, previous, StringComparison.OrdinalIgnoreCase));
        if (index < 0 && versions.Count > 0) index = 0;
        if (index >= 0) versionPicker.SelectedIndex = index;
        versionPicker.EndUpdate();
        versionPicker.SelectedIndexChanged -= VersionChanged;
        versionPicker.SelectedIndexChanged += VersionChanged;
        UpdateVersionDetails();
        SetStatus(versions.Count == 0 ? "NO VERSIONS" : $"{versions.Count} VERSION(S)");
    }

    private void VersionChanged(object? sender, EventArgs e) => UpdateVersionDetails();

    private VersionEntry? SelectedVersion => versionPicker.SelectedItem as VersionEntry;

    private void UpdateVersionDetails()
    {
        var v = SelectedVersion;
        versionDetails.Text = v == null ? "No valid versions found. Add a client folder under versions." : $"Minecraft {v.Id}    •    {Path.GetFileName(v.Jar)}    •    JAR + JSON detected";
        versionDetails.ForeColor = v == null ? Muted : Color.FromArgb(210, 210, 210);
    }

    private async Task LaunchClient()
    {
        SaveSettings();
        ApplyMinecraftOptions();
        var selected = SelectedVersion;
        if (selected == null)
        {
            MessageBox.Show(this, "No valid client versions were found. Put a folder containing a matching .jar and .json inside the versions folder.", "No versions found", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        if (!IsValidPlayerName(username.Text))
        {
            MessageBox.Show(this, "Use a Minecraft-compatible player name (3–16 letters, numbers or underscores).", "Invalid name", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            ShowPage("Profile");
            return;
        }
        await RunCore("--launch");
    }

    private async Task RunCore(string argument)
    {
        try
        {
            SaveSettings();
            var core = EnsureCore();
            var psi = new ProcessStartInfo(core, argument) { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true };
            psi.Environment["PLUTANA_ROOT_DIR"] = AppContext.BaseDirectory;
            psi.Environment["PLUTANA_VERSION_DIR"] = SelectedVersion?.Directory ?? "";
            psi.Environment["PLUTANA_USERNAME"] = string.IsNullOrWhiteSpace(username.Text) ? "Player" : username.Text.Trim();
            psi.Environment["PLUTANA_MEMORY"] = memory.Value.ToString();
            // Keep game data portable beside the launcher EXE.
            var portableGameDir = Path.Combine(AppContext.BaseDirectory, ".minecraft");
            Directory.CreateDirectory(portableGameDir);
            psi.Environment["PLUTANA_GAME_DIR"] = portableGameDir;
            psi.Environment["PLUTANA_USE_PORTABLE"] = portableJava.Checked ? "1" : "0";
            psi.Environment["TEMP"] = Path.Combine(AppContext.BaseDirectory, ".launcher-temp");
            psi.Environment["TMP"] = Path.Combine(AppContext.BaseDirectory, ".launcher-temp");
            Directory.CreateDirectory(psi.Environment["TEMP"]!);
            if (!string.IsNullOrWhiteSpace(javaPath.Text)) psi.Environment["PLUTANA_JAVA_PATH"] = javaPath.Text.Trim();
            psi.Environment["PLUTANA_GUI_MODE"] = "1";
            var p = new Process { StartInfo = psi, EnableRaisingEvents = true };
            p.OutputDataReceived += (_, e) => { if (e.Data != null) AppendLog(e.Data); };
            p.ErrorDataReceived += (_, e) => { if (e.Data != null) AppendLog(e.Data); };
            p.Exited += (_, _) => BeginInvoke(new Action(() => { launchButton.Enabled = true; SetStatus(p.ExitCode == 0 ? "READY" : "CHECK CONSOLE"); AppendLog("Process finished with exit code " + p.ExitCode); }));
            if (!p.Start()) throw new InvalidOperationException("Could not start launcher engine.");
            Program.Log("Launcher core process started. PID: " + p.Id);
            activeProcess = p;
            launchButton.Enabled = false;
            SetStatus(argument == "--launch" ? "PREPARING GAME" : "INSTALLING JAVA");
            ShowPage("Console");
            // Build the progress UI before accepting the first asynchronous output events.
            p.BeginOutputReadLine(); p.BeginErrorReadLine();
            await Task.CompletedTask;
        }
        catch (Exception ex)
        {
            Program.Log("Launcher core start failed: " + ex);
            launchButton.Enabled = true;
            SetStatus("ERROR");
            MessageBox.Show(this, ex.Message + "\n\nLog: " + Program.LogPath, "Plutana Launcher", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private string EnsureCore()
    {
        if (!string.IsNullOrEmpty(corePath) && File.Exists(corePath)) return corePath;
        var asm = Assembly.GetExecutingAssembly();
        using var stream = asm.GetManifestResourceStream("Plutana.LauncherCore.exe") ?? throw new FileNotFoundException("Launcher engine was not embedded in this build.");
        var dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Plutana", "engine");
        Directory.CreateDirectory(dir);
        corePath = Path.Combine(dir, "Plutana-LauncherCore.exe");
        using var output = File.Create(corePath); stream.CopyTo(output);
        return corePath;
    }

    private void UpdateAvatar(string player)
    {
        var safe = Regex.Replace(player.Trim(), "[^A-Za-z0-9_]", "");
        if (safe.Length == 0) safe = "MHF_Steve";
        try { avatar.LoadAsync("https://mc-heads.net/avatar/" + Uri.EscapeDataString(safe) + "/120"); }
        catch { }
    }

    private void RefreshHomePlayerName()
    {
        foreach (Control c in pageHost.Controls)
            if (c is Panel p)
                foreach (Control child in p.Controls)
                    if (child.Name == "homePlayerName") child.Text = username.Text;
    }

    private static bool IsValidPlayerName(string value) => Regex.IsMatch(value.Trim(), "^[A-Za-z0-9_]{3,16}$");

    private void BrowseFolder(TextBox target)
    {
        using var d = new FolderBrowserDialog(); if (d.ShowDialog(this) == DialogResult.OK) target.Text = d.SelectedPath;
    }

    private void BrowseJava()
    {
        using var d = new OpenFileDialog { Filter = "Java executable|java.exe|All files|*.*" }; if (d.ShowDialog(this) == DialogResult.OK) javaPath.Text = d.FileName;
    }

    private static void StyleTextBox(TextBox t) { t.BackColor = Surface2; t.ForeColor = White; t.BorderStyle = BorderStyle.FixedSingle; }
    private static void StyleCombo(ComboBox c) { c.BackColor = Surface2; c.ForeColor = White; c.FlatStyle = FlatStyle.Flat; }
    private static Label MakeLabel(string text, float size, bool bold, Color color) => new() { Text = text, AutoSize = true, ForeColor = color, Font = new Font("Segoe UI", size, bold ? FontStyle.Bold : FontStyle.Regular) };

    private static Button MakeButton(string text, Color back, Color fore, int width, int height)
    {
        var b = new Button { Text = text, Width = width, Height = height, BackColor = back, ForeColor = fore, FlatStyle = FlatStyle.Flat, Font = new Font("Segoe UI", 8.5f, FontStyle.Bold), Cursor = Cursors.Hand };
        b.FlatAppearance.BorderSize = 0; b.FlatAppearance.MouseOverBackColor = ControlPaint.Light(back, .12f); return b;
    }

    private static void StyleButton(Button b, Color back, Color fore) { b.BackColor = back; b.ForeColor = fore; b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0; b.Cursor = Cursors.Hand; }

    private void SetStatus(string text) { if (InvokeRequired) { BeginInvoke(new Action(() => SetStatus(text))); return; } status.Text = text; }
    private void AppendLog(string line)
    {
        if (IsDisposed) return;
        if (InvokeRequired) { BeginInvoke(new Action(() => AppendLog(line))); return; }
        if (line.StartsWith("PLUTANA_FILE|", StringComparison.Ordinal))
        {
            pendingDownloadEvents.Enqueue(line);
            return;
        }
        Program.Log(line);
        log.AppendText(line + Environment.NewLine); log.SelectionStart = log.TextLength; log.ScrollToCaret();
    }
    private void DrainDownloadEvents()
    {
        var processed = 0;
        while (processed < 48 && pendingDownloadEvents.TryDequeue(out var line))
        {
            UpdateDownloadProgress(line);
            processed++;
        }
    }

    private void UpdateDownloadProgress(string line)
    {
        try
        {
            var parts = line.Split('|');
            if (parts.Length != 5) return;
            var encoded = parts[2].Replace('-', '+').Replace('_', '/');
            encoded += new string('=', (4 - encoded.Length % 4) % 4);
            var key = Encoding.UTF8.GetString(Convert.FromBase64String(encoded));
            var file = Path.GetFileName(key.Replace('/', Path.DirectorySeparatorChar));
            if (string.IsNullOrWhiteSpace(file)) file = key;
            var state = parts[1];
            long.TryParse(parts[3], out var done); long.TryParse(parts[4], out var total);
            if (!downloadRows.TryGetValue(key, out var row))
            {
                var item = new Panel { Width = 690, Height = 44, BackColor = Surface, Cursor = Cursors.Hand };
                var name = MakeLabel(file, 8.5f, true, White); name.Location = new Point(2, 0); name.Width = 535; name.Height = 17;
                var pathLabel = MakeLabel(key, 6.8f, false, Muted); pathLabel.Location = new Point(2, 17); pathLabel.Width = 675; pathLabel.Height = 12; pathLabel.AutoEllipsis = true;
                var stateLabel = MakeLabel("WAITING", 7.5f, true, Muted); stateLabel.Location = new Point(545, 1); stateLabel.Width = 135; stateLabel.TextAlign = ContentAlignment.TopRight;
                var track = new Panel { Location = new Point(2, 32), Size = new Size(678, 7), BackColor = Color.FromArgb(48, 48, 48) };
                var fill = new Panel { Location = Point.Empty, Size = new Size(0, 7), BackColor = Color.FromArgb(255, 205, 55) };
                track.Controls.Add(fill); item.Controls.Add(name); item.Controls.Add(pathLabel); item.Controls.Add(stateLabel); item.Controls.Add(track);
                var initialHoverText = "FILE: " + file + Environment.NewLine + "LOCATION: " + key + Environment.NewLine + "STATUS: queued";
                downloadHover.SetToolTip(item, initialHoverText); downloadHover.SetToolTip(name, initialHoverText); downloadHover.SetToolTip(pathLabel, initialHoverText);
                row = (item, fill, stateLabel, name); downloadRows[key] = row; downloadList.Controls.Add(item);
            }
            if (state is "start" or "progress")
            {
                downloadProgress[key] = (done, total, state, DateTime.UtcNow);
                activeDownloadOrder.Remove(key);
                activeDownloadOrder.Add(key);
                completedRowOrder.Remove(key);
                downloadList.Controls.SetChildIndex(row.Row, 0);
            }
            else
            {
                if (row.State.Text is not ("DONE" or "FAILED"))
                {
                    if (state == "done") completedDownloadCount++;
                    if (state == "failed") failedDownloadCount++;
                }
                downloadProgress.Remove(key);
                activeDownloadOrder.Remove(key);
                completedRowOrder.Remove(key);
                completedRowOrder.Add(key);
                downloadList.Controls.SetChildIndex(row.Row, Math.Max(0, downloadList.Controls.Count - 1));
                // Hundreds of tiny asset files can be installed; retain only the latest completed rows.
                while (completedRowOrder.Count > 12)
                {
                    var oldKey = completedRowOrder[0];
                    completedRowOrder.RemoveAt(0);
                    if (downloadRows.TryGetValue(oldKey, out var oldRow))
                    {
                        downloadList.Controls.Remove(oldRow.Row);
                        oldRow.Row.Dispose();
                        downloadRows.Remove(oldKey);
                    }
                }
            }
            var percent = total > 0 ? (int)Math.Clamp(done * 100L / total, 0, 100) : 0;
            var color = state switch { "done" => Color.FromArgb(55, 190, 95), "failed" => Color.FromArgb(225, 65, 65), _ => Color.FromArgb(255, 205, 55) };
            row.Fill.BackColor = color;
            row.Fill.Width = state == "done" ? 678 : (int)(678 * percent / 100.0);
            row.State.ForeColor = color;
            row.State.Text = state switch { "done" => "DONE", "failed" => "FAILED", _ => total > 0 ? $"DOWNLOADING  {percent}%" : "QUEUED" };
            var hoverText = "FILE: " + file + Environment.NewLine + "LOCATION: " + key + Environment.NewLine + "STATUS: " + row.State.Text + (total > 0 ? Environment.NewLine + FormatBytes(done) + " / " + FormatBytes(total) : "");
            downloadHover.SetToolTip(row.Row, hoverText); downloadHover.SetToolTip(row.Name, hoverText);

            if (activeDownloadOrder.Count > 0)
            {
                var activeKey = activeDownloadOrder[^1];
                var active = downloadProgress[activeKey];
                var activeFile = Path.GetFileName(activeKey.Replace('/', Path.DirectorySeparatorChar));
                currentInstallName.Text = activeFile;
                var activePercent = active.Total > 0 ? (int)Math.Clamp(active.Done * 100L / active.Total, 0, 100) : 0;
                currentInstallFill.Width = active.Total > 0 ? (int)(684 * activePercent / 100.0) : 0;
                currentInstallState.ForeColor = Color.FromArgb(255, 205, 55);
                currentInstallState.Text = active.Total > 0 ? $"INSTALLING  {activePercent}%" : "PREPARING";
                var activeNames = string.Join("  ·  ", activeDownloadOrder.Take(3).Select(k => Path.GetFileName(k.Replace('/', Path.DirectorySeparatorChar))));
                if (activeDownloadOrder.Count > 3) activeNames += $"  +{activeDownloadOrder.Count - 3} more";
                currentInstallDetails.Text = active.Total > 0 ? $"{FormatBytes(active.Done)} / {FormatBytes(active.Total)}    ·    {activeNames}" : activeNames;
            }
            else
            {
                var latest = downloadProgress.OrderByDescending(x => x.Value.Updated).FirstOrDefault();
                if (!string.IsNullOrEmpty(latest.Key))
                {
                    currentInstallName.Text = Path.GetFileName(latest.Key.Replace('/', Path.DirectorySeparatorChar));
                    currentInstallFill.Width = latest.Value.State == "done" ? 684 : 0;
                    currentInstallState.ForeColor = failedDownloadCount > 0 ? Color.FromArgb(225, 65, 65) : Color.FromArgb(55, 190, 95);
                    currentInstallState.Text = failedDownloadCount > 0 ? "ATTENTION" : "COMPLETE";
                    currentInstallDetails.Text = $"{completedDownloadCount} completed · {failedDownloadCount} failed";
                }
            }

            // Active rows are promoted as they update; completed rows are moved to the bottom.
        }
        catch (Exception ex) { Program.Log("Could not update download progress: " + ex.Message); }
    }

    private static string FormatBytes(long bytes)
    {
        if (bytes < 1024 * 1024) return $"{bytes / 1024.0:0} KB";
        return $"{bytes / (1024.0 * 1024.0):0.0} MB";
    }

    private void LoadSettings()
    {
        try
        {
            if (!File.Exists(settingsPath)) { gameDirectory.Text = Path.Combine(AppContext.BaseDirectory, ".minecraft"); skinLookup = username.Text; return; }
            using var doc = JsonDocument.Parse(File.ReadAllText(settingsPath)); var root = doc.RootElement;
            if (root.TryGetProperty("username", out var u)) username.Text = u.GetString() ?? "Player";
            if (root.TryGetProperty("skinLookup", out var s)) skinLookup = s.GetString() ?? username.Text;
            if (root.TryGetProperty("performancePreset", out var pp)) performancePreset.SelectedItem = pp.GetString() ?? "Balanced";
            if (root.TryGetProperty("renderDistance", out var rd)) renderDistance.Value = Math.Clamp(rd.GetInt32(), renderDistance.Minimum, renderDistance.Maximum);
            if (root.TryGetProperty("maxFps", out var mf)) maxFps.Value = Math.Clamp(mf.GetInt32(), maxFps.Minimum, maxFps.Maximum);
            if (root.TryGetProperty("graphicsMode", out var gm)) graphicsMode.SelectedItem = gm.GetString() ?? "Fancy";
            if (root.TryGetProperty("particlesMode", out var pm)) particlesMode.SelectedItem = pm.GetString() ?? "All";
            if (root.TryGetProperty("smoothLighting", out var sl)) smoothLighting.Checked = sl.GetBoolean();
            if (root.TryGetProperty("enableVsync", out var vs)) enableVsync.Checked = vs.GetBoolean();
            if (root.TryGetProperty("startFullscreen", out var fs)) startFullscreen.Checked = fs.GetBoolean();
            if (root.TryGetProperty("memory", out var m)) memory.Value = Math.Clamp(m.GetInt32(), memory.Minimum, memory.Maximum);
            // Ignore old custom paths: portable mode always uses the local .minecraft folder.
            gameDirectory.Text = Path.Combine(AppContext.BaseDirectory, ".minecraft");
            if (root.TryGetProperty("javaPath", out var j)) javaPath.Text = j.GetString() ?? "";
            if (root.TryGetProperty("portableJava", out var p)) portableJava.Checked = p.GetBoolean();
            if (root.TryGetProperty("controllerEnabled", out var ce)) controllerEnabled.Checked = ce.GetBoolean();
            if (root.TryGetProperty("controllerHotkey", out var ch)) controllerHotkey.SelectedItem = ch.GetString() ?? "F8";
            if (root.TryGetProperty("controllerDeadzone", out var cd)) controllerDeadzone.Value = Math.Clamp(cd.GetInt32(), controllerDeadzone.Minimum, controllerDeadzone.Maximum);
            if (root.TryGetProperty("controllerLook", out var cl)) controllerLook.Value = Math.Clamp(cl.GetInt32(), controllerLook.Minimum, controllerLook.Maximum);
            if (root.TryGetProperty("controllerTrigger", out var ct)) controllerTrigger.Value = Math.Clamp(ct.GetInt32(), controllerTrigger.Minimum, controllerTrigger.Maximum);
            if (root.TryGetProperty("invertLookY", out var iy)) invertLookY.Checked = iy.GetBoolean();
            if (root.TryGetProperty("controllerLeftCenterX", out var lcx)) controllerService.LeftCenterX = lcx.GetSingle();
            if (root.TryGetProperty("controllerLeftCenterY", out var lcy)) controllerService.LeftCenterY = lcy.GetSingle();
            if (root.TryGetProperty("controllerRightCenterX", out var rcx)) controllerService.RightCenterX = rcx.GetSingle();
            if (root.TryGetProperty("controllerRightCenterY", out var rcy)) controllerService.RightCenterY = rcy.GetSingle();
            controllerService.Enabled = controllerEnabled.Checked;
        }
        catch { gameDirectory.Text = Path.Combine(AppContext.BaseDirectory, ".minecraft"); }
    }

    private void SaveSettings()
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(settingsPath)!);
            gameDirectory.Text = Path.Combine(AppContext.BaseDirectory, ".minecraft");
            var data = new { username = username.Text.Trim(), skinLookup, memory = memory.Value, performancePreset = performancePreset.SelectedItem?.ToString() ?? "Balanced", renderDistance = renderDistance.Value, maxFps = maxFps.Value, graphicsMode = graphicsMode.SelectedItem?.ToString() ?? "Fancy", particlesMode = particlesMode.SelectedItem?.ToString() ?? "All", smoothLighting = smoothLighting.Checked, enableVsync = enableVsync.Checked, startFullscreen = startFullscreen.Checked, gameDirectory = gameDirectory.Text, javaPath = javaPath.Text, portableJava = portableJava.Checked, controllerEnabled = controllerEnabled.Checked, controllerHotkey = controllerHotkey.SelectedItem?.ToString() ?? "F8", controllerDeadzone = controllerDeadzone.Value, controllerLook = controllerLook.Value, controllerTrigger = controllerTrigger.Value, invertLookY = invertLookY.Checked, controllerLeftCenterX = controllerService.LeftCenterX, controllerLeftCenterY = controllerService.LeftCenterY, controllerRightCenterX = controllerService.RightCenterX, controllerRightCenterY = controllerService.RightCenterY };
            File.WriteAllText(settingsPath, JsonSerializer.Serialize(data, new JsonSerializerOptions { WriteIndented = true }));
        }
        catch (Exception ex) { Program.Log("Settings save failed: " + ex.Message); }
    }
}