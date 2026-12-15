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
        Log("========== PLUTANA LAUNCHER STARTING ==========");
        Log("Executable folder: " + AppContext.BaseDirectory);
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
