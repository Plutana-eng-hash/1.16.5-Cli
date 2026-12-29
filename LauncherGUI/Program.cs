using System.Runtime.CompilerServices;
using System.Text;

namespace PlutanaLauncher;

internal static class Program
{
    private static readonly object LogSync = new();
    private static readonly string LogDirectory = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "Plutana", "Logs");
    internal static readonly string LogPath = Path.Combine(LogDirectory, "Plutana-Launcher.log");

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
        var line = $"[{DateTime.Now:yyyy-MM-dd HH:mm:ss.fff}] [PID {Environment.ProcessId}] {message}{Environment.NewLine}";
        try
        {
            lock (LogSync)
            {
                Directory.CreateDirectory(LogDirectory);
                using var mutex = new Mutex(false, @"Local\PlutanaLauncherLog-" +
                    Environment.UserName.GetHashCode(StringComparison.Ordinal).ToString("X8"));
                var hasMutex = false;
                try
                {
                    hasMutex = mutex.WaitOne(TimeSpan.FromMilliseconds(350));
                    if (!hasMutex)
                    {
                        WriteFallbackLog(line);
                        return;
                    }

                    using var stream = new FileStream(LogPath, FileMode.Append, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete);
                    using var writer = new StreamWriter(stream, new UTF8Encoding(false));
                    writer.Write(line);
                    writer.Flush();
                }
                finally
                {
                    if (hasMutex) mutex.ReleaseMutex();
                }
            }
        }
        catch
        {
            WriteFallbackLog(line);
        }
    }

    private static void WriteFallbackLog(string line)
    {
        try
        {
            var fallback = Path.Combine(LogDirectory, $"Plutana-Launcher-{Environment.ProcessId}.log");
            Directory.CreateDirectory(LogDirectory);
            using var stream = new FileStream(fallback, FileMode.Append, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete);
            using var writer = new StreamWriter(stream, new UTF8Encoding(false));
            writer.Write(line);
            writer.Flush();
        }
        catch { }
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
