using System.Runtime.CompilerServices;

namespace PlutanaLauncher;

internal static class Program
{
    internal static readonly string LogPath = Path.Combine(AppContext.BaseDirectory, "Plutana-Launcher.log");

    [ModuleInitializer]
    internal static void InitializeModule()
    {
        Log("========== PLUTANA LAUNCHER MODULE LOADED ==========");
        Log("Executable: " + Environment.ProcessPath);
        Log("Base directory: " + AppContext.BaseDirectory);
    }

    [STAThread]
    private static void Main()
    {
        ConfigurePortableFolders();
        Log("========== PLUTANA LAUNCHER STARTING ==========");
        Log("Executable folder: " + AppContext.BaseDirectory);
        Log("Portable TEMP: " + Environment.GetEnvironmentVariable("TEMP"));
        Log("Game data: " + Path.Combine(AppContext.BaseDirectory, ".minecraft"));
        Log("Portable Java folder: " + Path.Combine(AppContext.BaseDirectory, "portable-java"));
        Log("OS: " + Environment.OSVersion + " | 64-bit: " + Environment.Is64BitOperatingSystem);
        Log(".NET: " + Environment.Version);

        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
        Application.ThreadException += (_, e) => ShowFatalError(e.Exception);
        AppDomain.CurrentDomain.UnhandledException += (_, e) =>
            ShowFatalError(e.ExceptionObject as Exception ?? new Exception("Unknown startup error."));
        TaskScheduler.UnobservedTaskException += (_, e) =>
        {
            Log("UNOBSERVED TASK EXCEPTION: " + e.Exception);
            e.SetObserved();
        };

        try
        {
            Log("Initializing Windows Forms...");
            ApplicationConfiguration.Initialize();
            Log("Creating launcher window...");
            Application.Run(new LauncherForm());
            Log("Launcher window closed normally.");
        }
        catch (Exception ex)
        {
            ShowFatalError(ex);
        }
    }

    private static void ConfigurePortableFolders()
    {
        // WinForms creates activation-context files in TEMP during startup.
        // Replace stale machine TEMP/TMP paths before ApplicationConfiguration.Initialize().
        var root = AppContext.BaseDirectory;
        var temp = Path.Combine(root, ".launcher-temp");
        try
        {
            Directory.CreateDirectory(temp);
            Environment.SetEnvironmentVariable("TEMP", temp, EnvironmentVariableTarget.Process);
            Environment.SetEnvironmentVariable("TMP", temp, EnvironmentVariableTarget.Process);
            Environment.SetEnvironmentVariable("DOTNET_BUNDLE_EXTRACT_BASE_DIR", temp, EnvironmentVariableTarget.Process);
            Directory.CreateDirectory(Path.Combine(root, ".minecraft"));
            Directory.CreateDirectory(Path.Combine(root, "portable-java"));
            Directory.CreateDirectory(Path.Combine(root, "versions"));
        }
        catch (Exception ex)
        {
            Log("Portable folder setup warning: " + ex);
            var fallback = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Plutana", "temp");
            Directory.CreateDirectory(fallback);
            Environment.SetEnvironmentVariable("TEMP", fallback, EnvironmentVariableTarget.Process);
            Environment.SetEnvironmentVariable("TMP", fallback, EnvironmentVariableTarget.Process);
        }
    }

    internal static void Log(string message)
    {
        var line = $"[{DateTime.Now:yyyy-MM-dd HH:mm:ss.fff}] {message}{Environment.NewLine}";
        try { File.AppendAllText(LogPath, line); }
        catch
        {
            try
            {
                var fallback = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Plutana");
                Directory.CreateDirectory(fallback);
                File.AppendAllText(Path.Combine(fallback, "Plutana-Launcher.log"), line);
            }
            catch { }
        }
    }

    private static void ShowFatalError(Exception exception)
    {
        Log("FATAL ERROR: " + exception);
        try
        {
            MessageBox.Show(
                "Plutana Launcher encountered an error.\n\n" + exception.Message +
                "\n\nLog file: " + LogPath,
                "Plutana Launcher - Error",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error);
        }
        catch { }
    }
}
