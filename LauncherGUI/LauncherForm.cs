using System.Diagnostics;
using System.Reflection;
using System.Text.Json;

namespace PlutanaLauncher;

public sealed class LauncherForm : Form
{
    private static readonly Color Bg = Color.FromArgb(9, 12, 19);
    private static readonly Color Panel = Color.FromArgb(17, 23, 34);
    private static readonly Color Panel2 = Color.FromArgb(22, 30, 43);
    private static readonly Color Purple = Color.FromArgb(177, 119, 255);
    private static readonly Color Muted = Color.FromArgb(143, 155, 176);
    private readonly Panel content = new() { Dock = DockStyle.Fill, BackColor = Bg, Padding = new Padding(28) };
    private readonly Panel nav = new() { Dock = DockStyle.Left, Width = 206, BackColor = Color.FromArgb(12, 16, 25), Padding = new Padding(16) };
    private readonly Label status = new() { AutoSize = true, ForeColor = Muted, Text = "READY" };
    private readonly Label clientInfo = new() { AutoSize = true, ForeColor = Muted };
    private readonly Button launchButton = new() { Text = "LAUNCH CLIENT  →", Width = 230, Height = 48 };
    private readonly TextBox username = new() { Text = "Player", Width = 280 };
    private readonly TrackBar memory = new() { Minimum = 2, Maximum = 12, Value = 4, TickFrequency = 1, Width = 300 };
    private readonly Label memoryValue = new() { AutoSize = true, ForeColor = Color.White };
    private readonly TextBox gameDirectory = new() { Width = 360 };
    private readonly TextBox javaPath = new() { Width = 360 };
    private readonly CheckBox portableJava = new() { Text = "Prefer portable Java 8 beside the launcher", Checked = true, AutoSize = true };
    private readonly RichTextBox log = new() { ReadOnly = true, BackColor = Color.FromArgb(7, 10, 16), ForeColor = Color.FromArgb(203, 213, 226), BorderStyle = BorderStyle.None, Font = new Font("Consolas", 9.5f), Dock = DockStyle.Fill };
    private readonly Dictionary<string, Control> pages = new();
    private Process? activeProcess;
    private string corePath = "";
    private string currentPage = "Home";
    private readonly string settingsPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Plutana", "launcher.json");

    public LauncherForm()
    {
        Text = "Plutana Launcher";
        Program.Log("LauncherForm constructor entered.");
        StartPosition = FormStartPosition.CenterScreen;
        MinimumSize = new Size(1000, 680);
        Size = new Size(1180, 760);
        BackColor = Bg;
        ForeColor = Color.White;
        Font = new Font("Segoe UI", 10f);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        BuildShell();
        LoadSettings();
        ShowPage("Home");
        Shown += (_, _) => { Program.Log("Launcher window shown."); ValidateClient(); };
        FormClosing += (_, _) => SaveSettings();
    }

    private void BuildShell()
    {
        var root = new Panel { Dock = DockStyle.Fill, BackColor = Bg };
        Controls.Add(root);
        root.Controls.Add(content);
        root.Controls.Add(nav);

        var brand = new Label { Text = "PLUTANA", Font = new Font("Segoe UI", 19, FontStyle.Bold), ForeColor = Color.White, AutoSize = true, Location = new Point(14, 22) };
        nav.Controls.Add(brand);
        var sub = new Label { Text = "MINECRAFT 1.16.5", Font = new Font("Segoe UI", 8.5f, FontStyle.Bold), ForeColor = Purple, AutoSize = true, Location = new Point(16, 54) };
        nav.Controls.Add(sub);

        AddNav("HOME", "Home", 112);
        AddNav("SETTINGS", "Settings", 164);
        AddNav("CONSOLE", "Console", 216);

        var bottom = new Label { Text = "STANDALONE CLIENT\nLOCAL JAR + JSON", ForeColor = Muted, Font = new Font("Segoe UI", 8, FontStyle.Bold), AutoSize = true, Location = new Point(16, 570) };
        nav.Controls.Add(bottom);

        var top = new Panel { Dock = DockStyle.Top, Height = 48, BackColor = Bg };
        content.Controls.Add(top);
        var title = new Label { Text = "YOUR GAME, YOUR WAY", AutoSize = true, Font = new Font("Segoe UI", 9, FontStyle.Bold), ForeColor = Muted, Location = new Point(0, 13) };
        top.Controls.Add(title);
        status.Location = new Point(780, 13);
        top.Controls.Add(status);

        var pageHost = new Panel { Name = "pageHost", Dock = DockStyle.Fill, BackColor = Bg };
        content.Controls.Add(pageHost);
        pages["__host"] = pageHost;

        StyleButton(launchButton, Purple, Color.FromArgb(15, 12, 24));
        launchButton.Font = new Font("Segoe UI", 10, FontStyle.Bold);
        launchButton.Click += async (_, _) => await LaunchClient();
    }

    private void AddNav(string text, string page, int y)
    {
        var b = new Button { Text = "   " + text, Tag = page, Location = new Point(8, y), Size = new Size(168, 42), TextAlign = ContentAlignment.MiddleLeft, FlatStyle = FlatStyle.Flat, BackColor = nav.BackColor, ForeColor = Muted, Font = new Font("Segoe UI", 9, FontStyle.Bold), Cursor = Cursors.Hand };
        b.FlatAppearance.BorderSize = 0;
        b.FlatAppearance.MouseOverBackColor = Panel2;
        b.Click += (_, _) => ShowPage(page);
        nav.Controls.Add(b);
    }

    private void ShowPage(string page)
    {
        currentPage = page;
        var host = (Panel)pages["__host"];
        host.Controls.Clear();
        if (page == "Home") BuildHome(host);
        else if (page == "Settings") BuildSettings(host);
        else BuildConsole(host);
        foreach (Control c in nav.Controls)
            if (c is Button b) { bool selected = Equals(b.Tag, page); b.ForeColor = selected ? Color.White : Muted; b.BackColor = selected ? Panel2 : nav.BackColor; b.FlatAppearance.BorderColor = selected ? Purple : nav.BackColor; }
    }

    private void BuildHome(Panel host)
    {
        var heading = MakeLabel("WELCOME BACK", 22, true, Color.White);
        heading.Location = new Point(0, 8); host.Controls.Add(heading);
        var desc = MakeLabel("Your Plutana client is ready when you are.", 10, false, Muted);
        desc.Location = new Point(2, 45); host.Controls.Add(desc);

        var hero = new Panel { Location = new Point(0, 92), Size = new Size(890, 270), BackColor = Panel };
        hero.Paint += (_, e) => { using var p = new Pen(Color.FromArgb(50, Purple), 1); e.Graphics.DrawRectangle(p, 0, 0, hero.Width - 1, hero.Height - 1); using var brush = new SolidBrush(Color.FromArgb(26, Purple)); e.Graphics.FillRectangle(brush, 0, 0, hero.Width, 3); };
        host.Controls.Add(hero);
        var version = MakeLabel("PLUTANA CLIENT", 23, true, Color.White); version.Location = new Point(28, 28); hero.Controls.Add(version);
        var ver = MakeLabel("MINECRAFT JAVA 1.16.5  •  STANDALONE", 9, true, Purple); ver.Location = new Point(30, 66); hero.Controls.Add(ver);
        clientInfo.Location = new Point(30, 105); hero.Controls.Add(clientInfo);
        launchButton.Location = new Point(30, 174); hero.Controls.Add(launchButton);
        var quick = MakeLabel("LOCAL PROFILE     •     NO EXTRA MOD LOADER REQUIRED", 8, true, Muted); quick.Location = new Point(30, 238); hero.Controls.Add(quick);

        var runtime = new Panel { Location = new Point(0, 386), Size = new Size(430, 132), BackColor = Panel };
        host.Controls.Add(runtime);
        var rt = MakeLabel("RUNTIME", 9, true, Purple); rt.Location = new Point(20, 18); runtime.Controls.Add(rt);
        var rtd = MakeLabel("Portable Java 8 or a Java executable on your PC.", 9, false, Muted); rtd.Location = new Point(20, 48); runtime.Controls.Add(rtd);
        var manage = MakeButton("MANAGE SETTINGS", Panel2, Color.White, 160, 36); manage.Location = new Point(20, 82); manage.Click += (_, _) => ShowPage("Settings"); runtime.Controls.Add(manage);

        var files = new Panel { Location = new Point(452, 386), Size = new Size(438, 132), BackColor = Panel };
        host.Controls.Add(files);
        var ft = MakeLabel("CLIENT FILES", 9, true, Purple); ft.Location = new Point(20, 18); files.Controls.Add(ft);
        var fd = MakeLabel("The matching .jar and .json stay beside this launcher EXE.", 9, false, Muted); fd.Location = new Point(20, 48); files.Controls.Add(fd);
        var refresh = MakeButton("CHECK FILES", Panel2, Color.White, 130, 36); refresh.Location = new Point(20, 82); refresh.Click += (_, _) => ValidateClient(); files.Controls.Add(refresh);
    }

    private void BuildSettings(Panel host)
    {
        var title = MakeLabel("LAUNCHER SETTINGS", 22, true, Color.White); title.Location = new Point(0, 8); host.Controls.Add(title);
        var card = new Panel { Location = new Point(0, 68), Size = new Size(890, 470), BackColor = Panel, Padding = new Padding(24) }; host.Controls.Add(card);
        int y = 22;
        AddFieldLabel(card, "OFFLINE PROFILE NAME", ref y);
        username.Location = new Point(24, y); username.BackColor = Panel2; username.ForeColor = Color.White; username.BorderStyle = BorderStyle.FixedSingle; card.Controls.Add(username); y += 55;
        AddFieldLabel(card, "MEMORY ALLOCATION", ref y);
        memory.Location = new Point(18, y); memory.BackColor = Panel; memory.ValueChanged += (_, _) => memoryValue.Text = memory.Value + " GB"; card.Controls.Add(memory);
        memoryValue.Location = new Point(340, y + 12); card.Controls.Add(memoryValue); y += 62;
        AddFieldLabel(card, "GAME DIRECTORY", ref y);
        gameDirectory.Location = new Point(24, y); StyleTextBox(gameDirectory); card.Controls.Add(gameDirectory);
        var browseGame = MakeButton("BROWSE", Panel2, Color.White, 100, 29); browseGame.Location = new Point(400, y - 2); browseGame.Click += (_, _) => BrowseFolder(gameDirectory); card.Controls.Add(browseGame); y += 52;
        AddFieldLabel(card, "JAVA RUNTIME", ref y);
        portableJava.Location = new Point(24, y); portableJava.ForeColor = Color.White; portableJava.BackColor = Panel; card.Controls.Add(portableJava); y += 35;
        javaPath.Location = new Point(24, y); StyleTextBox(javaPath); card.Controls.Add(javaPath);
        var browseJava = MakeButton("JAVA.EXE", Panel2, Color.White, 100, 29); browseJava.Location = new Point(400, y - 2); browseJava.Click += (_, _) => BrowseJava(); card.Controls.Add(browseJava); y += 48;
        var install = MakeButton("INSTALL PORTABLE JAVA 8", Panel2, Color.White, 220, 38); install.Location = new Point(24, y); install.Click += async (_, _) => await RunCore("--install-java"); card.Controls.Add(install);
        var save = MakeButton("SAVE SETTINGS", Purple, Color.White, 160, 38); save.Location = new Point(260, y); save.Click += (_, _) => { SaveSettings(); SetStatus("SETTINGS SAVED"); }; card.Controls.Add(save);
        memoryValue.Text = memory.Value + " GB";
    }

    private void BuildConsole(Panel host)
    {
        var title = MakeLabel("LAUNCH CONSOLE", 22, true, Color.White); title.Location = new Point(0, 8); host.Controls.Add(title);
        var frame = new Panel { Location = new Point(0, 68), Size = new Size(890, 500), BackColor = Panel, Padding = new Padding(14) }; host.Controls.Add(frame);
        frame.Controls.Add(log);
        var clear = MakeButton("CLEAR", Panel2, Color.White, 90, 32); clear.Location = new Point(0, 578); clear.Click += (_, _) => log.Clear(); host.Controls.Add(clear);
    }

    private void AddFieldLabel(Panel p, string text, ref int y)
    {
        var l = MakeLabel(text, 8, true, Muted); l.Location = new Point(24, y); p.Controls.Add(l); y += 22;
    }

    private async Task LaunchClient()
    {
        SaveSettings();
        ValidateClient();
        if (!File.Exists(Path.Combine(AppContext.BaseDirectory, "Plutana-1.16.5.jar")) || !File.Exists(Path.Combine(AppContext.BaseDirectory, "Plutana-1.16.5.json")))
        {
            MessageBox.Show(this, "Put Plutana-1.16.5.jar and Plutana-1.16.5.json in the same folder as Plutana-Launcher.exe.", "Client files missing", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        await RunCore("--launch");
    }

    private async Task RunCore(string argument)
    {
        try
        {
            SaveSettings();
            var core = EnsureCore();\n            Program.Log("Launcher core path: " + core);
            var psi = new ProcessStartInfo(core, argument) { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true };
            psi.Environment["PLUTANA_ROOT_DIR"] = AppContext.BaseDirectory;
            psi.Environment["PLUTANA_USERNAME"] = string.IsNullOrWhiteSpace(username.Text) ? "Player" : username.Text.Trim();
            psi.Environment["PLUTANA_MEMORY"] = memory.Value.ToString();
            psi.Environment["PLUTANA_GAME_DIR"] = string.IsNullOrWhiteSpace(gameDirectory.Text) ? Path.Combine(AppContext.BaseDirectory, ".minecraft") : gameDirectory.Text.Trim();
            psi.Environment["PLUTANA_USE_PORTABLE"] = portableJava.Checked ? "1" : "0";
            if (!string.IsNullOrWhiteSpace(javaPath.Text)) psi.Environment["PLUTANA_JAVA_PATH"] = javaPath.Text.Trim();
            psi.Environment["PLUTANA_GUI_MODE"] = "1";
            var p = new Process { StartInfo = psi, EnableRaisingEvents = true };
            p.OutputDataReceived += (_, e) => { if (e.Data != null) AppendLog(e.Data); };
            p.ErrorDataReceived += (_, e) => { if (e.Data != null) AppendLog(e.Data); };
            p.Exited += (_, _) => BeginInvoke(new Action(() => { launchButton.Enabled = true; SetStatus(p.ExitCode == 0 ? "READY" : "CHECK CONSOLE"); AppendLog("Process finished with exit code " + p.ExitCode); }));
            if (!p.Start()) throw new InvalidOperationException("Could not start launcher engine.");\n            Program.Log("Launcher core process started. PID: " + p.Id);
            activeProcess = p;
            p.BeginOutputReadLine(); p.BeginErrorReadLine();
            launchButton.Enabled = false;
            SetStatus(argument == "--launch" ? "PREPARING GAME" : "INSTALLING JAVA");
            ShowPage("Console");
            await Task.CompletedTask;
        }
        catch (Exception ex) { Program.Log("Launcher core start failed: " + ex); launchButton.Enabled = true; SetStatus("ERROR"); MessageBox.Show(this, ex.Message + "\\n\\nLog: " + Program.LogPath, "Plutana Launcher", MessageBoxButtons.OK, MessageBoxIcon.Error); }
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

    private void ValidateClient()
    {
        var jar = Path.Combine(AppContext.BaseDirectory, "Plutana-1.16.5.jar");
        var json = Path.Combine(AppContext.BaseDirectory, "Plutana-1.16.5.json");
        bool ok = File.Exists(jar) && File.Exists(json);
        clientInfo.Text = ok ? "✓  JAR and JSON detected in launcher folder" : "!  Place the matching JAR and JSON beside this EXE";
        clientInfo.ForeColor = ok ? Color.FromArgb(139, 220, 174) : Color.FromArgb(255, 190, 105);
        SetStatus(ok ? "CLIENT DETECTED" : "FILES MISSING");
    }

    private void BrowseFolder(TextBox target)
    {
        using var d = new FolderBrowserDialog(); if (d.ShowDialog(this) == DialogResult.OK) target.Text = d.SelectedPath;
    }
    private void BrowseJava()
    {
        using var d = new OpenFileDialog { Filter = "Java executable|java.exe|All files|*.*" }; if (d.ShowDialog(this) == DialogResult.OK) javaPath.Text = d.FileName;
    }
    private static void StyleTextBox(TextBox t) { t.BackColor = Panel2; t.ForeColor = Color.White; t.BorderStyle = BorderStyle.FixedSingle; }
    private static Label MakeLabel(string text, float size, bool bold, Color color) => new() { Text = text, AutoSize = true, ForeColor = color, Font = new Font("Segoe UI", size, bold ? FontStyle.Bold : FontStyle.Regular) };
    private static Button MakeButton(string text, Color back, Color fore, int width, int height)
    {
        var b = new Button { Text = text, Width = width, Height = height, BackColor = back, ForeColor = fore, FlatStyle = FlatStyle.Flat, Font = new Font("Segoe UI", 8.5f, FontStyle.Bold), Cursor = Cursors.Hand };
        b.FlatAppearance.BorderSize = 0; b.FlatAppearance.MouseOverBackColor = ControlPaint.Light(back, .12f); return b;
    }
    private static void StyleButton(Button b, Color back, Color fore) { b.BackColor = back; b.ForeColor = fore; b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0; b.Cursor = Cursors.Hand; }
    private void SetStatus(string text) { if (InvokeRequired) { BeginInvoke(new Action(() => SetStatus(text))); return; } status.Text = text; }
    private void AppendLog(string line) { Program.Log(line); if (IsDisposed) return; if (InvokeRequired) { BeginInvoke(new Action(() => AppendLog(line))); return; } log.AppendText(line + Environment.NewLine); log.SelectionStart = log.TextLength; log.ScrollToCaret(); }
    private void LoadSettings()
    {
        try
        {
            if (!File.Exists(settingsPath)) { gameDirectory.Text = Path.Combine(AppContext.BaseDirectory, ".minecraft"); return; }
            using var doc = JsonDocument.Parse(File.ReadAllText(settingsPath)); var root = doc.RootElement;
            if (root.TryGetProperty("username", out var u)) username.Text = u.GetString() ?? "Player";
            if (root.TryGetProperty("memory", out var m)) memory.Value = Math.Clamp(m.GetInt32(), memory.Minimum, memory.Maximum);
            if (root.TryGetProperty("gameDirectory", out var g)) gameDirectory.Text = g.GetString() ?? "";
            if (root.TryGetProperty("javaPath", out var j)) javaPath.Text = j.GetString() ?? "";
            if (root.TryGetProperty("portableJava", out var p)) portableJava.Checked = p.GetBoolean();
        }
        catch { gameDirectory.Text = Path.Combine(AppContext.BaseDirectory, ".minecraft"); }
    }
    private void SaveSettings()
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(settingsPath)!);
            var data = new { username = username.Text.Trim(), memory = memory.Value, gameDirectory = gameDirectory.Text, javaPath = javaPath.Text, portableJava = portableJava.Checked };
            File.WriteAllText(settingsPath, JsonSerializer.Serialize(data, new JsonSerializerOptions { WriteIndented = true }));
        }
        catch (Exception ex) { AppendLog("Settings save failed: " + ex.Message); }
    }
}
