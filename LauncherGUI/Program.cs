namespace PlutanaLauncher;

internal static class Program
{
    [STAThread]
    private static void Main()
    {
        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
        Application.ThreadException += (_, e) => ShowFatalError(e.Exception);
        AppDomain.CurrentDomain.UnhandledException += (_, e) =>
            ShowFatalError(e.ExceptionObject as Exception ?? new Exception("Unknown startup error."));
        TaskScheduler.UnobservedTaskException += (_, e) =>
        {
            WriteCrashLog(e.Exception);
            e.SetObserved();
        };

        try
        {
            ApplicationConfiguration.Initialize();
            Application.Run(new LauncherForm());
        }
        catch (Exception ex)
        {
            ShowFatalError(ex);
        }
    }

    private static void ShowFatalError(Exception exception)
    {
        var path = WriteCrashLog(exception);
        try
        {
            MessageBox.Show(
                "Plutana Launcher could not start correctly.\n\n" + exception.Message +
                "\n\nA diagnostic log was saved here:\n" + path,
                "Plutana Launcher - Startup Error",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error);
        }
        catch { }
    }

    private static string WriteCrashLog(Exception exception)
    {
        try
        {
            var folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Plutana");
            Directory.CreateDirectory(folder);
            var path = Path.Combine(folder, "launcher-startup.log");
            File.AppendAllText(path, $"[{DateTime.Now:O}] {exception}\r\n\r\n");
            return path;
        }
        catch { return "Unable to write the startup log."; }
    }
}
