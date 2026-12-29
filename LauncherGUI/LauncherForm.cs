using System.Diagnostics;
using System.Reflection;
using System.Text.Json;
using System.Text;
using System.Text.RegularExpressions;
using System.Drawing.Drawing2D;

namespace PlutanaLauncher;

public sealed class LauncherForm : Form
{
    private static readonly Color Bg = Color.FromArgb(10, 10, 10);
    private static readonly Color Surface = Color.FromArgb(14, 12, 19);
    private static readonly Color Surface2 = Color.FromArgb(27, 21, 37);
    private static readonly Color Line = Color.FromArgb(76, 51, 103);
    private static readonly Color White = Color.White;
    private static readonly Color Muted = Color.FromArgb(166, 155, 184);

    private readonly Panel nav = new() { Width = 184, BackColor = Color.FromArgb(9, 8, 13) };
    private readonly Panel pageHost = new() { BackColor = Color.Transparent, Padding = new Padding(24, 18, 24, 18), AutoScroll = true };
    private readonly Label status = new() { AutoSize = true, ForeColor = Muted, Text = "READY" };
    private readonly Button launchButton = new() { Text = "PLAY  >", Width = 190, Height = 46 };
    private readonly TextBox username = new() { Text = "Player", Width = 260 };
    private readonly TextBox skinName = new() { Width = 250 };
    private string activeSkinPath = "";
    private readonly PictureBox avatar = new() { Width = 92, Height = 92, SizeMode = PictureBoxSizeMode.Zoom, BackColor = Surface2 };
    private readonly ComboBox versionPicker = new() { DropDownStyle = ComboBoxStyle.DropDownList, Width = 360 };
    private readonly Label versionDetails = new() { AutoSize = true, ForeColor = Muted };
    private readonly TrackBar memory = new() { Minimum = 2, Maximum = 12, Value = 4, TickFrequency = 1, Width = 280 };
    private readonly Label memoryValue = new() { AutoSize = true, ForeColor = White };
    private readonly TextBox gameDirectory = new() { Width = 360 };
    private readonly TextBox javaPath = new() { Width = 360 };
    private readonly CheckBox portableJava = new() { Text = "Use portable Java 8 when available", Checked = true, AutoSize = true };
    private readonly CheckBox controllerEnabled = new() { Text = "Enable controller input", Checked = true, AutoSize = true, ForeColor = White, BackColor = Surface };
    private readonly TrackBar controllerDeadzone = new() { Minimum = 5, Maximum = 45, Value = 18, TickFrequency = 5, Width = 260 };
    private readonly TrackBar controllerLook = new() { Minimum = 2, Maximum = 30, Value = 12, TickFrequency = 2, Width = 260 };
    private readonly TrackBar controllerTrigger = new() { Minimum = 5, Maximum = 90, Value = 35, TickFrequency = 5, Width = 260 };
    private readonly CheckBox invertLookY = new() { Text = "Invert right stick Y", AutoSize = true, ForeColor = White, BackColor = Surface };
    private readonly Label controllerDevice = new() { AutoSize = true, ForeColor = Muted, Text = "Scanning connected devices..." };
    private readonly Panel controllerBindingsPanel = new() { AutoScroll = true, BackColor = Surface, Width = 730, Height = 570, Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right };
    private readonly Label controllerCaptureStatus = new() { AutoSize = true, ForeColor = Color.FromArgb(190, 150, 255), Text = "Select CHANGE, then press a controller button." };
    private readonly Dictionary<string, Button> controllerBindingButtons = new(StringComparer.OrdinalIgnoreCase);
    private readonly ControllerService controllerService = new();
    private readonly System.Windows.Forms.Timer controllerRefresh = new() { Interval = 1500 };
    private readonly FlowLayoutPanel downloadList = new() { Dock = DockStyle.Top, Height = 174, FlowDirection = FlowDirection.TopDown, WrapContents = false, AutoScroll = true, BackColor = Surface };
    private readonly Dictionary<string, (Panel Row, Panel Fill, Label State)> downloadRows = new(StringComparer.OrdinalIgnoreCase);
    private readonly RichTextBox log = new() { ReadOnly = true, BackColor = Color.FromArgb(7, 7, 7), ForeColor = Color.FromArgb(220, 220, 220), BorderStyle = BorderStyle.None, Font = new Font("Consolas", 9.5f), Dock = DockStyle.Fill };
    private Image? launcherBackground;
    private EventHandler? launcherAnimationHandler;
    private readonly string settingsPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Plutana", "launcher.json");
    private readonly List<VersionEntry> versions = new();
    private Process? activeProcess;
    private string corePath = "";
    private string currentPage = "Home";
    private string skinLookup = "Player";
    private Button? updateButton;
    private Label? updateStatus;
    private string latestReleasePage = "https://github.com/Plutana-eng-hash/1.16.5-Cli/releases/tag/plutana-client-installer-windows";
    private bool launcherUpdateAvailable;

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
        MinimumSize = new Size(1180, 680);
        Size = new Size(1380, 780);
        BackColor = Bg;
        ForeColor = White;
        Font = new Font("Segoe UI", 9.5f);
        FormBorderStyle = FormBorderStyle.None;
        MaximizeBox = false;
        controllerService.BindingCaptured += (action, button) =>
        {
            if (controllerBindingButtons.TryGetValue(action, out var change)) change.Text = "CHANGE";
            controllerCaptureStatus.Text = action + " assigned to " + ControllerService.GetButtonName(button) + ".";
            RefreshBindingRows();
            SaveSettings();
        };
        BuildShell();
        LoadSettings();
        LoadVersions();
        ShowPage("Home");
        Shown += (_, _) => { Program.Log("Launcher window shown."); UpdateAvatar(username.Text); _ = CheckForLauncherUpdatesAsync(); };
        FormClosing += (_, _) => { SaveSettings(); controllerRefresh.Stop(); controllerService.Dispose(); if (launcherBackground != null) { if (launcherAnimationHandler != null) ImageAnimator.StopAnimate(launcherBackground, launcherAnimationHandler); launcherBackground.Dispose(); } };
        controllerRefresh.Tick += (_, _) => RefreshControllerStatus();
        controllerRefresh.Start();
    }

    private void BuildShell()
    {
        var root = new Panel { Dock = DockStyle.Fill, BackColor = Bg };
        // Use a real animated PictureBox layer instead of painting behind a transparent
        // root panel; WinForms PictureBox handles GIF frame advancement and resize.
        var backgroundView = new PictureBox
        {
            Dock = DockStyle.Fill,
            BackColor = Bg,
            SizeMode = PictureBoxSizeMode.StretchImage,
            TabStop = false
        };
        var backgroundPath = Path.Combine(AppContext.BaseDirectory, "assets", "launcher_background.gif");
        try
        {
            if (File.Exists(backgroundPath))
            {
                launcherBackground = Image.FromFile(backgroundPath);
                backgroundView.Image = launcherBackground;
                launcherAnimationHandler = (_, _) =>
                {
                    if (backgroundView.IsDisposed || backgroundView.Disposing) return;
                    ImageAnimator.UpdateFrames(launcherBackground);
                    backgroundView.Invalidate();
                };
                if (ImageAnimator.CanAnimate(launcherBackground))
                    ImageAnimator.Animate(launcherBackground, launcherAnimationHandler);
                Program.Log("Launcher animated background loaded: " + backgroundPath);
            }
            else
            {
                Program.Log("Launcher animated background missing: " + backgroundPath);
            }
        }
        catch (Exception ex) { Program.Log("Launcher background animation unavailable: " + ex.Message); }
        root.Controls.Add(backgroundView);
        Controls.Add(root);
        var titleBar = new Panel { Dock = DockStyle.Top, Height = 38, BackColor = Color.FromArgb(14, 14, 14) };
        backgroundView.Controls.Add(titleBar);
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

        // Use explicit, non-overlapping bounds for the sidebar and page area.
        // Dock=Fill combined with BringToFront caused pageHost to occupy the
        // sidebar's space, so page controls were rendered underneath navigation.
        backgroundView.Controls.Add(pageHost);
        backgroundView.Controls.Add(nav);
        void LayoutShell()
        {
            int top = titleBar.Bottom;
            int sidebarWidth = Math.Min(nav.Width, Math.Max(0, backgroundView.ClientSize.Width / 3));
            nav.SetBounds(0, top, sidebarWidth, Math.Max(0, backgroundView.ClientSize.Height - top));
            pageHost.SetBounds(sidebarWidth, top,
                Math.Max(0, backgroundView.ClientSize.Width - sidebarWidth),
                Math.Max(0, backgroundView.ClientSize.Height - top));
        }
        backgroundView.Resize += (_, _) => LayoutShell();
        LayoutShell();
        pageHost.BringToFront();
        nav.BringToFront();
        titleBar.BringToFront();
        var brand = new Label { Text = "PLUTANA", Font = new Font("Segoe UI", 17, FontStyle.Bold), ForeColor = White, AutoSize = true, Location = new Point(16, 24) };
        nav.Controls.Add(brand);
        AddNav("HOME", "Home", 82);
        AddNav("VERSIONS", "Versions", 126);
        AddNav("PROFILE", "Profile", 170);
        AddNav("SKINS", "Skins", 214);
        AddNav("SETTINGS", "Settings", 258);
        AddNav("CONTROLLER", "Controller", 302);
        AddNav("CONSOLE", "Console", 346);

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
        var b = new Button { Text = text, Tag = page, Location = new Point(10, y), Size = new Size(156, 36), TextAlign = ContentAlignment.MiddleLeft, FlatStyle = FlatStyle.Flat, BackColor = nav.BackColor, ForeColor = Muted, Font = new Font("Segoe UI", 8.5f, FontStyle.Bold), Cursor = Cursors.Hand, Padding = new Padding(10, 0, 0, 0) };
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
        else if (page == "Skins") BuildSkins();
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
        updateStatus = MakeLabel("CHECKING FOR UPDATES...", 8, true, Muted);
        updateStatus.Location = new Point(430, 98); versionCard.Controls.Add(updateStatus);
        updateButton = MakeButton("CHECK FOR UPDATES", Surface2, White, 190, 38);
        updateButton.Location = new Point(430, 124);
        updateButton.Click += async (_, _) =>
        {
            if (launcherUpdateAvailable) Process.Start(new ProcessStartInfo(latestReleasePage) { UseShellExecute = true });
            else await CheckForLauncherUpdatesAsync();
        };
        versionCard.Controls.Add(updateButton);

        var hint = MakeLabel("Versions are loaded from  versions\\<client-folder>\\  (JAR + JSON inside each folder).", 8.5f, false, Muted);
        hint.Location = new Point(2, 444); pageHost.Controls.Add(hint);
        RefreshHomePlayerName();
        UpdateVersionDetails();
    }


    private async Task CheckForLauncherUpdatesAsync()
    {
        if (updateButton == null || updateStatus == null || IsDisposed) return;
        updateButton.Enabled = false;
        updateButton.Text = "CHECKING...";
        updateStatus.Text = "CHECKING FOR UPDATES...";
        updateStatus.ForeColor = Muted;
        launcherUpdateAvailable = false;
        try
        {
            using var client = new HttpClient();
            client.Timeout = TimeSpan.FromSeconds(12);
            client.DefaultRequestHeaders.UserAgent.ParseAdd("Plutana-Launcher-UpdateCheck/1.0");
            client.DefaultRequestHeaders.Accept.ParseAdd("application/vnd.github+json");
            using var response = await client.GetAsync("https://api.github.com/repos/Plutana-eng-hash/1.16.5-Cli/releases/tags/plutana-client-installer-windows");
            response.EnsureSuccessStatusCode();
            using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
            var root = document.RootElement;
            var releaseName = root.TryGetProperty("name", out var nameNode) ? nameNode.GetString() ?? "" : "";
            var match = Regex.Match(releaseName, @"v(\d+\.\d+\.\d+)", RegexOptions.IgnoreCase);
            if (!match.Success) throw new InvalidDataException("The published release does not contain a valid launcher version.");
            var remoteText = match.Groups[1].Value;
            var localText = Assembly.GetExecutingAssembly().GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion
                ?? Assembly.GetExecutingAssembly().GetName().Version?.ToString(3) ?? "0.0.0";
            localText = localText.Split('+')[0];
            if (!Version.TryParse(remoteText, out var remoteVersion) || !Version.TryParse(localText, out var localVersion))
                throw new InvalidDataException("Could not compare launcher version numbers.");
            var installerAsset = root.TryGetProperty("assets", out var assetsNode) && assetsNode.ValueKind == JsonValueKind.Array
                ? assetsNode.EnumerateArray().FirstOrDefault(asset =>
                    asset.TryGetProperty("name", out var assetName) &&
                    string.Equals(assetName.GetString(), "Plutana-Client-Setup.exe", StringComparison.OrdinalIgnoreCase))
                : default;
            if (installerAsset.ValueKind != JsonValueKind.Object ||
                !installerAsset.TryGetProperty("browser_download_url", out var downloadNode) ||
                string.IsNullOrWhiteSpace(downloadNode.GetString()))
                throw new InvalidDataException("The latest release does not contain the Windows setup executable.");
            latestReleasePage = downloadNode.GetString()!;
            launcherUpdateAvailable = remoteVersion > localVersion;
            updateStatus.Text = launcherUpdateAvailable ? "UPDATE AVAILABLE  •  v" + remoteText : "UP TO DATE  •  v" + localText;
            updateStatus.ForeColor = launcherUpdateAvailable ? Color.FromArgb(190, 150, 255) : Color.FromArgb(115, 205, 145);
            updateButton.Text = launcherUpdateAvailable ? "GET LATEST INSTALLER" : "CHECK AGAIN";
            Program.Log("Launcher update check: local=" + localText + ", latest=" + remoteText + ", available=" + launcherUpdateAvailable);
        }
        catch (Exception ex)
        {
            updateStatus.Text = "UPDATE CHECK UNAVAILABLE";
            updateStatus.ForeColor = Color.FromArgb(225, 165, 95);
            updateButton.Text = "RETRY UPDATE CHECK";
            Program.Log("Launcher update check failed: " + ex.Message);
        }
        finally
        {
            if (!IsDisposed && updateButton != null) updateButton.Enabled = true;
        }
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
        var api = MakeLabel("Avatar and skin previews provided free by MCHeads. Offline name changes work locally; applying a custom in-game skin requires skin support in the client or an authenticated skin service.", 8.2f, false, Muted);
        api.MaximumSize = new Size(710, 0); api.Location = new Point(28, 330); card.Controls.Add(api);
    }

    private void BuildSkins()
    {
        Heading("SKIN LIBRARY", 0);
        var desc = MakeLabel("Import and manage local Minecraft skin PNGs for your offline launcher profile.", 9.5f, false, Muted);
        desc.Location = new Point(2, 38);
        pageHost.Controls.Add(desc);

        var card = Card(0, 82, 780, 430);
        pageHost.Controls.Add(card);

        var previewTitle = MakeLabel("TEXTURE PREVIEW", 8, true, Muted);
        previewTitle.Location = new Point(24, 22);
        card.Controls.Add(previewTitle);

        var preview = new PictureBox
        {
            Location = new Point(24, 52),
            Size = new Size(220, 220),
            BackColor = Surface2,
            BorderStyle = BorderStyle.FixedSingle,
            SizeMode = PictureBoxSizeMode.Zoom
        };
        card.Controls.Add(preview);

        var selectedLabel = MakeLabel("SAVED SKINS", 8, true, Muted);
        selectedLabel.Location = new Point(282, 22);
        card.Controls.Add(selectedLabel);

        var picker = new ComboBox
        {
            Location = new Point(282, 52),
            Size = new Size(440, 34),
            DropDownStyle = ComboBoxStyle.DropDownList
        };
        StyleCombo(picker);
        card.Controls.Add(picker);

        var hint = MakeLabel("PNG only • 64×64 modern or 64×32 legacy • 2 MB maximum", 8.2f, false, Muted);
        hint.Location = new Point(282, 94);
        card.Controls.Add(hint);

        var import = MakeButton("IMPORT PNG", White, Color.Black, 140, 38);
        import.Location = new Point(282, 138);
        import.Click += (_, _) =>
        {
            using var dialog = new OpenFileDialog { Filter = "Minecraft skin PNG|*.png", Title = "Import Minecraft skin" };
            if (dialog.ShowDialog(this) != DialogResult.OK) return;
            try
            {
                activeSkinPath = SkinLibrary.Import(dialog.FileName);
                SaveSettings();
                RefreshSkinPicker(picker, preview);
                SetStatus("SKIN IMPORTED");
            }
            catch (Exception ex)
            {
                MessageBox.Show(this, ex.Message, "Skin import failed", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        };
        card.Controls.Add(import);

        var set = MakeButton("SET PROFILE PREVIEW", Surface2, White, 190, 38);
        set.Location = new Point(434, 138);
        set.Click += (_, _) =>
        {
            if (picker.SelectedItem is not string path || !File.Exists(path)) return;
            activeSkinPath = path;
            SaveSettings();
            UpdateAvatar(username.Text);
            SetStatus("PROFILE SKIN SAVED");
        };
        card.Controls.Add(set);

        var remove = MakeButton("REMOVE", Surface2, White, 110, 38);
        remove.Location = new Point(634, 138);
        remove.Click += (_, _) =>
        {
            if (picker.SelectedItem is not string path) return;
            try
            {
                SkinLibrary.Delete(path);
                if (string.Equals(activeSkinPath, path, StringComparison.OrdinalIgnoreCase))
                    activeSkinPath = "";
                SaveSettings();
                RefreshSkinPicker(picker, preview);
                UpdateAvatar(username.Text);
                SetStatus("SKIN REMOVED");
            }
            catch (Exception ex)
            {
                MessageBox.Show(this, ex.Message, "Could not remove skin", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        };
        card.Controls.Add(remove);

        var note = MakeLabel("Important: this is a local skin library and launcher preview. Offline accounts do not own an authenticated Minecraft skin profile, so selecting a PNG here does not upload it to Mojang or make it visible to other players. That requires an authenticated skin service or client-side skin support.", 8.2f, false, Muted);
        note.MaximumSize = new Size(710, 0);
        note.Location = new Point(282, 210);
        card.Controls.Add(note);

        picker.SelectedIndexChanged += (_, _) =>
        {
            if (picker.SelectedItem is string path) ShowSkinTexture(path, preview);
        };
        RefreshSkinPicker(picker, preview);
    }

    private void RefreshSkinPicker(ComboBox picker, PictureBox preview)
    {
        var skins = SkinLibrary.List();
        picker.BeginUpdate();
        picker.Items.Clear();
        foreach (var path in skins) picker.Items.Add(path);
        var selected = Array.FindIndex(skins.ToArray(), path =>
            string.Equals(path, activeSkinPath, StringComparison.OrdinalIgnoreCase));
        if (selected < 0 && skins.Count > 0) selected = 0;
        if (selected >= 0) picker.SelectedIndex = selected;
        picker.EndUpdate();
        if (selected < 0)
        {
            preview.Image?.Dispose();
            preview.Image = null;
        }
    }

    private static void ShowSkinTexture(string path, PictureBox preview)
    {
        if (!File.Exists(path)) return;
        try
        {
            using var source = Image.FromFile(path);
            var copy = new Bitmap(source);
            var old = preview.Image;
            preview.Image = copy;
            old?.Dispose();
        }
        catch (Exception ex) { Program.Log("Skin texture preview failed: " + ex.Message); }
    }

    private void BuildSettings()
    {
        Heading("SETTINGS", 0);
        var card = Card(0, 68, 780, 490); pageHost.Controls.Add(card);
        int y = 24;
        AddFieldLabel(card, "MEMORY ALLOCATION", ref y);
        memory.Location = new Point(22, y); memory.BackColor = Surface; memory.ValueChanged += (_, _) => memoryValue.Text = memory.Value + " GB"; card.Controls.Add(memory);
        memoryValue.Location = new Point(320, y + 12); card.Controls.Add(memoryValue); y += 64;
        AddFieldLabel(card, "GAME DIRECTORY", ref y);
        gameDirectory.Location = new Point(22, y); StyleTextBox(gameDirectory); card.Controls.Add(gameDirectory);
        var browseGame = MakeButton("BROWSE", Surface2, White, 100, 30); browseGame.Location = new Point(398, y - 2); browseGame.Click += (_, _) => BrowseFolder(gameDirectory); card.Controls.Add(browseGame); y += 56;
        AddFieldLabel(card, "JAVA RUNTIME", ref y);
        portableJava.Location = new Point(22, y); portableJava.ForeColor = White; portableJava.BackColor = Surface; card.Controls.Add(portableJava); y += 36;
        javaPath.Location = new Point(22, y); StyleTextBox(javaPath); card.Controls.Add(javaPath);
        var browseJava = MakeButton("JAVA.EXE", Surface2, White, 100, 30); browseJava.Location = new Point(398, y - 2); browseJava.Click += (_, _) => BrowseJava(); card.Controls.Add(browseJava); y += 54;
        var install = MakeButton("INSTALL PORTABLE JAVA 8", Surface2, White, 220, 38); install.Location = new Point(22, y); install.Click += async (_, _) => await RunCore("--install-java"); card.Controls.Add(install);
        var save = MakeButton("SAVE SETTINGS", White, Color.Black, 160, 38); save.Location = new Point(258, y); save.Click += (_, _) => { SaveSettings(); SetStatus("SETTINGS SAVED"); }; card.Controls.Add(save);
        memoryValue.Text = memory.Value + " GB";
    }


    private void BuildController()
    {
        Heading("CONTROLLER", 0);
        var desc = MakeLabel("Configure gamepad movement, camera response and every Minecraft button binding.", 9.5f, false, Muted);
        desc.Location = new Point(2, 38); pageHost.Controls.Add(desc);

        var deviceCard = Card(0, 76, 780, 104); pageHost.Controls.Add(deviceCard);
        var deviceTitle = MakeLabel("CONTROLLER STATUS", 8, true, Muted); deviceTitle.Location = new Point(20, 15); deviceCard.Controls.Add(deviceTitle);
        controllerDevice.Location = new Point(20, 43); controllerDevice.MaximumSize = new Size(650, 0); deviceCard.Controls.Add(controllerDevice);
        var refresh = MakeButton("RESCAN", Surface2, White, 104, 34); refresh.Location = new Point(deviceCard.Width - 126, 34); refresh.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        refresh.Click += (_, _) => RefreshControllerStatus(); deviceCard.Controls.Add(refresh);

        var controls = Card(0, 194, 780, 218); pageHost.Controls.Add(controls);
        controllerEnabled.Location = new Point(20, 16);
        controllerEnabled.CheckedChanged += (_, _) => { controllerService.Enabled = controllerEnabled.Checked; SetStatus(controllerEnabled.Checked ? "CONTROLLER ON" : "CONTROLLER OFF"); SaveSettings(); };
        controls.Controls.Add(controllerEnabled);

        var dzLabel = MakeLabel("STICK DEADZONE", 8, true, Muted); dzLabel.Location = new Point(20, 62); controls.Controls.Add(dzLabel);
        controllerDeadzone.Location = new Point(18, 82); controllerDeadzone.Width = 270; controllerDeadzone.BackColor = Surface; controls.Controls.Add(controllerDeadzone);
        var dzValue = MakeLabel(controllerDeadzone.Value + "%", 8, true, White); dzValue.Location = new Point(218, 64); controls.Controls.Add(dzValue);
        var lookLabel = MakeLabel("LOOK SENSITIVITY", 8, true, Muted); lookLabel.Location = new Point(330, 62); controls.Controls.Add(lookLabel);
        controllerLook.Location = new Point(328, 82); controllerLook.Width = 270; controllerLook.BackColor = Surface; controls.Controls.Add(controllerLook);
        var lookValue = MakeLabel(controllerLook.Value + "%", 8, true, White); lookValue.Location = new Point(528, 64); controls.Controls.Add(lookValue);
        var triggerLabel = MakeLabel("TRIGGER ACTIVATION", 8, true, Muted); triggerLabel.Location = new Point(20, 150); controls.Controls.Add(triggerLabel);
        controllerTrigger.Location = new Point(18, 170); controllerTrigger.Width = 270; controllerTrigger.BackColor = Surface; controls.Controls.Add(controllerTrigger);
        var triggerValue = MakeLabel(controllerTrigger.Value + "%", 8, true, White); triggerValue.Location = new Point(218, 152); controls.Controls.Add(triggerValue);
        invertLookY.Location = new Point(330, 178); controls.Controls.Add(invertLookY);
        void ApplyControllerOptions()
        {
            controllerService.Deadzone = controllerDeadzone.Value / 100f;
            controllerService.LookSensitivity = controllerLook.Value / 10f;
            controllerService.TriggerThreshold = controllerTrigger.Value / 100f;
            controllerService.InvertLookY = invertLookY.Checked;
            dzValue.Text = controllerDeadzone.Value + "%";
            lookValue.Text = controllerLook.Value + "%";
            triggerValue.Text = controllerTrigger.Value + "%";
            SaveSettings();
        }
        controllerDeadzone.Scroll += (_, _) => ApplyControllerOptions();
        controllerLook.Scroll += (_, _) => ApplyControllerOptions();
        controllerTrigger.Scroll += (_, _) => ApplyControllerOptions();
        invertLookY.CheckedChanged += (_, _) => ApplyControllerOptions();
        ApplyControllerOptions();

        var mapping = Card(0, 432, 780, 690); pageHost.Controls.Add(mapping);
        var mapTitle = MakeLabel("BUTTON MAPPINGS", 9, true, White); mapTitle.Location = new Point(20, 15); mapping.Controls.Add(mapTitle);
        var mapSubtitle = MakeLabel("Each row shows the action, its assigned pad button and the CHANGE capture control.", 8, false, Muted); mapSubtitle.Location = new Point(20, 39); mapping.Controls.Add(mapSubtitle);
        var reset = MakeButton("RESET DEFAULTS", Surface2, White, 142, 32);
        reset.Location = new Point(mapping.Width - 164, 12); reset.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        reset.Click += (_, _) =>
        {
            controllerService.CancelCapture();
            controllerService.ResetBindings();
            controllerCaptureStatus.Text = "Default Minecraft bindings restored.";
            RefreshBindingRows();
            SaveSettings();
        };
        mapping.Controls.Add(reset);
        controllerCaptureStatus.Location = new Point(20, 66); controllerCaptureStatus.ForeColor = Color.FromArgb(205, 175, 255); mapping.Controls.Add(controllerCaptureStatus);
        controllerBindingsPanel.Location = new Point(18, 94);
        controllerBindingsPanel.Height = 570;
        controllerBindingsPanel.Width = Math.Max(300, mapping.ClientSize.Width - 36);
        controllerBindingsPanel.Padding = new Padding(2);
        controllerBindingsPanel.Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right;
        mapping.Resize += (_, _) => { controllerBindingsPanel.Width = Math.Max(300, mapping.ClientSize.Width - 36); RefreshBindingRows(); };
        mapping.Controls.Add(controllerBindingsPanel);
        var note = MakeLabel("Tip: press CHANGE, release any held button, then press the new button. Optional Attack / Use bindings can stay unassigned when using the triggers.", 8.2f, false, Muted);
        note.MaximumSize = new Size(760, 0); note.Location = new Point(2, 1134); pageHost.Controls.Add(note);
        RefreshBindingRows();
        RefreshControllerStatus();
    }

    private void RefreshBindingRows()
    {
        if (controllerBindingsPanel.IsDisposed) return;
        controllerBindingsPanel.SuspendLayout();
        controllerBindingsPanel.Controls.Clear();
        controllerBindingButtons.Clear();
        var ordered = controllerService.Bindings.OrderBy(x => Array.IndexOf(ControllerActionOrder, x.Key)).ToArray();
        int rowY = 4;
        int rowWidth = Math.Max(300, controllerBindingsPanel.ClientSize.Width - SystemInformation.VerticalScrollBarWidth - 12);
        foreach (var binding in ordered)
        {
            var row = new Panel { Location = new Point(2, rowY), Size = new Size(rowWidth, 44), BackColor = Surface2, Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right };
            var label = MakeLabel(binding.Key.ToUpperInvariant(), 8.2f, true, White);
            label.Location = new Point(12, 14); label.Width = Math.Max(100, row.Width - 360); label.Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right; row.Controls.Add(label);
            var current = MakeLabel(ControllerService.GetButtonName(binding.Value), 8, true, binding.Value < 0 ? Muted : Color.FromArgb(195, 165, 255));
            current.Location = new Point(Math.Max(125, row.Width - 270), 14); current.Width = 150; current.TextAlign = ContentAlignment.MiddleLeft; current.Anchor = AnchorStyles.Top | AnchorStyles.Right; row.Controls.Add(current);
            var change = MakeButton("CHANGE", Surface, Color.FromArgb(215, 195, 255), 88, 30);
            change.Location = new Point(row.Width - 102, 7); change.Anchor = AnchorStyles.Top | AnchorStyles.Right;
            change.Click += (_, _) =>
            {
                controllerService.BeginCapture(binding.Key);
                controllerCaptureStatus.Text = "LISTENING FOR: " + binding.Key.ToUpperInvariant() + " — release a held button, then press the new one.";
                foreach (var button in controllerBindingButtons.Values) { button.Text = "CHANGE"; button.BackColor = Surface; }
                change.Text = "PRESS...";
                change.BackColor = Color.FromArgb(65, 42, 88);
            };
            row.Controls.Add(change);
            controllerBindingButtons[binding.Key] = change;
            controllerBindingsPanel.Controls.Add(row);
            rowY += 50;
        }
        controllerBindingsPanel.AutoScrollMinSize = new Size(0, rowY + 4);
        controllerBindingsPanel.ResumeLayout(true);
        controllerBindingsPanel.PerformLayout();
    }

    private void RefreshControllerStatus()
    {
        if (IsDisposed) return;
        var devices = ControllerService.GetConnectedDevices();
        controllerDevice.Text = devices.Count == 0
            ? ControllerService.InitializationStatus + " If using Bluetooth, remove and pair the controller again; then RESCAN."
            : "CONNECTED  •  " + string.Join("  •  ", devices);
        controllerDevice.ForeColor = devices.Count == 0 ? Color.FromArgb(220, 175, 115) : Color.FromArgb(120, 215, 155);
    }

    private static readonly string[] ControllerActionOrder =
    {
        "Jump", "Sneak", "Inventory", "Drop", "Previous hotbar slot", "Next hotbar slot",
        "Sprint", "Swap hands", "Chat", "Pause menu", "Previous perspective", "Pick block",
        "Attack (button)", "Use item (button)", "Toggle HUD", "Screenshot"
    };

    private void BuildConsole()
    {
        Heading("CONSOLE", 0);
        var frame = Card(0, 58, 780, 500); frame.Padding = new Padding(14); pageHost.Controls.Add(frame);
        downloadList.Controls.Clear(); downloadRows.Clear();
        frame.Controls.Add(log);
        frame.Controls.Add(downloadList);
        var clear = MakeButton("CLEAR", Surface2, White, 90, 32); clear.Location = new Point(0, 572); clear.Click += (_, _) => log.Clear(); pageHost.Controls.Add(clear);
    }

    private void AddFieldLabel(Panel p, string text, ref int y)
    {
        var l = MakeLabel(text, 8, true, Muted); l.Location = new Point(22, y); p.Controls.Add(l); y += 22;
    }

    private static GraphicsPath RoundedRectangle(Rectangle bounds, int radius)
    {
        int d = radius * 2;
        var path = new GraphicsPath();
        path.AddArc(bounds.X, bounds.Y, d, d, 180, 90);
        path.AddArc(bounds.Right - d, bounds.Y, d, d, 270, 90);
        path.AddArc(bounds.Right - d, bounds.Bottom - d, d, d, 0, 90);
        path.AddArc(bounds.X, bounds.Bottom - d, d, d, 90, 90);
        path.CloseFigure();
        return path;
    }

    private Panel Card(int x, int y, int width, int height)
    {
        var responsiveWidth = Math.Max(width, pageHost.ClientSize.Width - pageHost.Padding.Horizontal - 8);
        var p = new Panel { Location = new Point(x, y), Size = new Size(responsiveWidth, height), BackColor = Surface, Padding = new Padding(1), Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right };
        void Shape()
        {
            p.Region?.Dispose();
            using var regionPath = RoundedRectangle(new Rectangle(0, 0, p.Width, p.Height), 13);
            p.Region = new Region(regionPath);
            p.Invalidate();
        }
        p.Paint += (_, e) =>
        {
            e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
            using var path = RoundedRectangle(new Rectangle(1, 1, p.Width - 3, p.Height - 3), 13);
            using var pen = new Pen(Line);
            e.Graphics.DrawPath(pen, path);
        };
        p.Resize += (_, _) => Shape();
        Shape();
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
            p.BeginOutputReadLine(); p.BeginErrorReadLine();
            launchButton.Enabled = false;
            SetStatus(argument == "--launch" ? "PREPARING GAME" : "INSTALLING JAVA");
            ShowPage("Console");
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
        if (!string.IsNullOrWhiteSpace(activeSkinPath) && File.Exists(activeSkinPath))
        {
            try
            {
                using var source = Image.FromFile(activeSkinPath);
                var face = new Bitmap(8, 8);
                using (var graphics = Graphics.FromImage(face))
                    graphics.DrawImage(source, new Rectangle(0, 0, 8, 8), new Rectangle(8, 8, 8, 8), GraphicsUnit.Pixel);
                var enlarged = new Bitmap(face, new Size(120, 120));
                face.Dispose();
                var old = avatar.Image;
                avatar.Image = enlarged;
                old?.Dispose();
                return;
            }
            catch (Exception ex) { Program.Log("Custom skin avatar preview failed: " + ex.Message); }
        }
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
        b.FlatAppearance.BorderSize = 0;
        b.FlatAppearance.MouseOverBackColor = ControlPaint.Light(back, .12f);
        void ShapeButton()
        {
            b.Region?.Dispose();
            using var path = RoundedRectangle(new Rectangle(0, 0, b.Width, b.Height), 8);
            b.Region = new Region(path);
        }
        b.Resize += (_, _) => ShapeButton();
        ShapeButton();
        return b;
    }

    private static void StyleButton(Button b, Color back, Color fore) { b.BackColor = back; b.ForeColor = fore; b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0; b.Cursor = Cursors.Hand; }

    private void SetStatus(string text) { if (InvokeRequired) { BeginInvoke(new Action(() => SetStatus(text))); return; } status.Text = text; }
    private void AppendLog(string line)
    {
        if (IsDisposed) return;
        if (InvokeRequired) { BeginInvoke(new Action(() => AppendLog(line))); return; }
        if (line.StartsWith("PLUTANA_FILE|", StringComparison.Ordinal))
        {
            UpdateDownloadProgress(line);
            return;
        }
        Program.Log(line);
        log.AppendText(line + Environment.NewLine); log.SelectionStart = log.TextLength; log.ScrollToCaret();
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
                var item = new Panel { Width = 690, Height = 48, BackColor = Surface };
                var name = MakeLabel(file, 8.5f, true, White); name.Location = new Point(2, 0); name.Width = 535; name.Height = 19;
                var stateLabel = MakeLabel("WAITING", 7.5f, true, Color.FromArgb(255, 205, 55)); stateLabel.Location = new Point(545, 1); stateLabel.Width = 135; stateLabel.TextAlign = ContentAlignment.TopRight;
                var track = new Panel { Location = new Point(2, 25), Size = new Size(678, 9), BackColor = Color.FromArgb(48, 48, 48) };
                var fill = new Panel { Location = Point.Empty, Size = new Size(0, 9), BackColor = Color.FromArgb(255, 205, 55) };
                track.Controls.Add(fill); item.Controls.Add(name); item.Controls.Add(stateLabel); item.Controls.Add(track);
                downloadList.Controls.Add(item);
                row = (item, fill, stateLabel); downloadRows[key] = row;
            }
            var percent = total > 0 ? (int)Math.Clamp(done * 100L / total, 0, 100) : 0;
            var color = state switch { "done" => Color.FromArgb(55, 190, 95), "failed" => Color.FromArgb(225, 65, 65), _ => Color.FromArgb(255, 205, 55) };
            row.Fill.BackColor = color;
            row.Fill.Width = state == "done" ? 678 : (int)(678 * percent / 100.0);
            row.State.ForeColor = color;
            row.State.Text = state switch { "done" => "DONE", "failed" => "FAILED", _ => total > 0 ? $"DOWNLOADING  {percent}%" : "DOWNLOADING" };
        }
        catch (Exception ex) { Program.Log("Could not update download progress: " + ex.Message); }
    }

    private void LoadSettings()
    {
        try
        {
            if (!File.Exists(settingsPath)) { gameDirectory.Text = Path.Combine(AppContext.BaseDirectory, ".minecraft"); skinLookup = username.Text; return; }
            using var doc = JsonDocument.Parse(File.ReadAllText(settingsPath)); var root = doc.RootElement;
            if (root.TryGetProperty("username", out var u)) username.Text = u.GetString() ?? "Player";
            if (root.TryGetProperty("skinLookup", out var s)) skinLookup = s.GetString() ?? username.Text;
            if (root.TryGetProperty("activeSkinPath", out var asp)) activeSkinPath = asp.GetString() ?? "";
            if (root.TryGetProperty("memory", out var m)) memory.Value = Math.Clamp(m.GetInt32(), memory.Minimum, memory.Maximum);
            // Ignore old custom paths: portable mode always uses the local .minecraft folder.
            gameDirectory.Text = Path.Combine(AppContext.BaseDirectory, ".minecraft");
            if (root.TryGetProperty("javaPath", out var j)) javaPath.Text = j.GetString() ?? "";
            if (root.TryGetProperty("portableJava", out var p)) portableJava.Checked = p.GetBoolean();
            if (root.TryGetProperty("controllerEnabled", out var ce)) controllerEnabled.Checked = ce.GetBoolean();
            if (root.TryGetProperty("controllerDeadzone", out var cd)) controllerDeadzone.Value = Math.Clamp(cd.GetInt32(), controllerDeadzone.Minimum, controllerDeadzone.Maximum);
            if (root.TryGetProperty("controllerLook", out var cl)) controllerLook.Value = Math.Clamp(cl.GetInt32(), controllerLook.Minimum, controllerLook.Maximum);
            if (root.TryGetProperty("controllerTrigger", out var ct)) controllerTrigger.Value = Math.Clamp(ct.GetInt32(), controllerTrigger.Minimum, controllerTrigger.Maximum);
            if (root.TryGetProperty("invertLookY", out var iy)) invertLookY.Checked = iy.GetBoolean();
            controllerService.Deadzone = controllerDeadzone.Value / 100f;
            controllerService.LookSensitivity = controllerLook.Value / 10f;
            controllerService.TriggerThreshold = controllerTrigger.Value / 100f;
            controllerService.InvertLookY = invertLookY.Checked;
            if (root.TryGetProperty("controllerBindings", out var cb) && cb.ValueKind == JsonValueKind.Object)
            {
                foreach (var item in cb.EnumerateObject())
                    if (item.Value.TryGetInt32(out int button)) controllerService.SetBinding(item.Name, button);
            }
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
            var data = new { username = username.Text.Trim(), skinLookup, activeSkinPath, memory = memory.Value, gameDirectory = gameDirectory.Text, javaPath = javaPath.Text, portableJava = portableJava.Checked, controllerEnabled = controllerEnabled.Checked, controllerDeadzone = controllerDeadzone.Value, controllerLook = controllerLook.Value, controllerTrigger = controllerTrigger.Value, invertLookY = invertLookY.Checked, controllerBindings = controllerService.Bindings };
            File.WriteAllText(settingsPath, JsonSerializer.Serialize(data, new JsonSerializerOptions { WriteIndented = true }));
        }
        catch (Exception ex) { Program.Log("Settings save failed: " + ex.Message); }
    }
}