using System.Drawing;
using System.Text.RegularExpressions;

namespace PlutanaLauncher;

internal static class SkinLibrary
{
    private static readonly string Root = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
        "Plutana", "skins");

    public static IReadOnlyList<string> List()
    {
        Directory.CreateDirectory(Root);
        return Directory.GetFiles(Root, "*.png")
            .OrderBy(Path.GetFileName, StringComparer.OrdinalIgnoreCase)
            .ToArray();
    }

    public static string Import(string source)
    {
        var info = new FileInfo(source);
        if (!info.Exists) throw new FileNotFoundException("The selected skin file was not found.");
        if (info.Length > 2 * 1024 * 1024) throw new InvalidDataException("Skin PNG files must be 2 MB or smaller.");

        byte[] signature = new byte[8];
        using (var input = File.OpenRead(source))
        {
            if (input.Read(signature, 0, signature.Length) != signature.Length ||
                !signature.SequenceEqual(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 }))
                throw new InvalidDataException("Choose a valid PNG skin file.");
        }

        using (var image = Image.FromFile(source))
        {
            if (!((image.Width == 64 && image.Height == 64) ||
                  (image.Width == 64 && image.Height == 32)))
                throw new InvalidDataException("Minecraft 1.16 skins must be 64×64 or 64×32 pixels.");
        }

        Directory.CreateDirectory(Root);
        var name = Regex.Replace(Path.GetFileNameWithoutExtension(source), "[^A-Za-z0-9 _-]", "").Trim();
        if (string.IsNullOrWhiteSpace(name)) name = "Custom Skin";
        var destination = Path.Combine(Root, name + ".png");
        int suffix = 2;
        while (File.Exists(destination))
            destination = Path.Combine(Root, name + " (" + suffix++ + ").png");
        File.Copy(source, destination);
        return destination;
    }

    public static void Delete(string path)
    {
        var full = Path.GetFullPath(path);
        var root = Path.GetFullPath(Root) + Path.DirectorySeparatorChar;
        if (!full.StartsWith(root, StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Only skins inside the Plutana skin library can be removed.");
        if (File.Exists(full)) File.Delete(full);
    }

    public static string DisplayName(string path) => Path.GetFileNameWithoutExtension(path);
}
