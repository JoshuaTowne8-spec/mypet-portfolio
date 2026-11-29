using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

public static class VectorizeIcons
{
    private static byte EdgeAlpha(byte r, byte g, byte b)
    {
        // The generated paper is nearly neutral (R-G ~= 5, G-B ~= 7),
        // whereas every orange/peach icon mark has distinctly higher chroma.
        int signal = Math.Max((int)r - g - 5, (int)g - b - 7);
        if (signal <= 3) return 0;
        if (signal >= 12) return 255;
        return (byte)Math.Round((signal - 3) * 255.0 / 9.0);
    }

    private static string Hex(byte r, byte g, byte b)
    {
        return "#" + r.ToString("X2") + g.ToString("X2") + b.ToString("X2");
    }

    public static void Process(string sourceDirectory, string outputDirectory)
    {
        string pngDirectory = Path.Combine(outputDirectory, "transparent-png");
        string svgDirectory = Path.Combine(outputDirectory, "pixel-faithful-svg");
        Directory.CreateDirectory(pngDirectory);
        Directory.CreateDirectory(svgDirectory);

        foreach (string path in Directory.GetFiles(sourceDirectory, "*.png"))
        {
            string name = Path.GetFileNameWithoutExtension(path);
            if (name.Length < 2 || !char.IsDigit(name[0]) || !char.IsDigit(name[1]) || name == "00-preview") continue;

            using (Bitmap source = new Bitmap(path))
            using (Bitmap transparent = new Bitmap(source.Width, source.Height, PixelFormat.Format32bppArgb))
            {
                Rectangle bounds = new Rectangle(0, 0, source.Width, source.Height);
                using (Bitmap readable = source.Clone(bounds, PixelFormat.Format32bppArgb))
                {
                    BitmapData input = readable.LockBits(bounds, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
                    BitmapData output = transparent.LockBits(bounds, ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb);
                    int bytes = Math.Abs(input.Stride) * source.Height;
                    byte[] inPixels = new byte[bytes];
                    byte[] outPixels = new byte[bytes];
                    Marshal.Copy(input.Scan0, inPixels, 0, bytes);
                    int foregroundPixels = 0;
                    int partialPixels = 0;

                    for (int y = 0; y < source.Height; y++)
                    {
                        for (int x = 0; x < source.Width; x++)
                        {
                            int i = y * input.Stride + x * 4;
                            byte b = inPixels[i], g = inPixels[i + 1], r = inPixels[i + 2];
                            byte a = EdgeAlpha(r, g, b);
                            if (a > 0) foregroundPixels++;
                            if (a > 0 && a < 255) partialPixels++;
                            outPixels[i] = b;
                            outPixels[i + 1] = g;
                            outPixels[i + 2] = r;
                            outPixels[i + 3] = a;
                        }
                    }

                    Marshal.Copy(outPixels, 0, output.Scan0, bytes);
                    readable.UnlockBits(input);
                    transparent.UnlockBits(output);

                    string pngPath = Path.Combine(pngDirectory, name + ".png");
                    transparent.Save(pngPath, ImageFormat.Png);

                    // Each horizontal run becomes a genuine SVG path. There is no
                    // smoothing, palette reduction, path simplification, or scaling.
                    // Consequently this SVG is pixel-faithful at its native size,
                    // but it deliberately retains the source image's pixel grid.
                    string svgPath = Path.Combine(svgDirectory, name + ".svg");
                    using (StreamWriter svg = new StreamWriter(svgPath, false, new UTF8Encoding(false), 1024 * 1024))
                    {
                        svg.Write("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"");
                        svg.Write(source.Width);
                        svg.Write("\" height=\"");
                        svg.Write(source.Height);
                        svg.Write("\" viewBox=\"0 0 ");
                        svg.Write(source.Width);
                        svg.Write(" ");
                        svg.Write(source.Height);
                        svg.Write("\" shape-rendering=\"crispEdges\">\n");

                        for (int y = 0; y < source.Height; y++)
                        {
                            int x = 0;
                            while (x < source.Width)
                            {
                                int i = y * input.Stride + x * 4;
                                byte a = outPixels[i + 3];
                                if (a == 0) { x++; continue; }
                                byte b = outPixels[i], g = outPixels[i + 1], r = outPixels[i + 2];
                                int start = x++;
                                while (x < source.Width)
                                {
                                    int j = y * input.Stride + x * 4;
                                    if (outPixels[j] != b || outPixels[j + 1] != g || outPixels[j + 2] != r || outPixels[j + 3] != a) break;
                                    x++;
                                }
                                svg.Write("<path fill=\"");
                                svg.Write(Hex(r, g, b));
                                if (a != 255)
                                {
                                    svg.Write("\" fill-opacity=\"");
                                    svg.Write((a / 255.0).ToString("0.00000000", CultureInfo.InvariantCulture));
                                }
                                svg.Write("\" d=\"M");
                                svg.Write(start);
                                svg.Write(" ");
                                svg.Write(y);
                                svg.Write("h");
                                svg.Write(x - start);
                                svg.Write("v1H");
                                svg.Write(start);
                                svg.Write("z\"/>\n");
                            }
                        }
                        svg.Write("</svg>\n");
                    }
                    Console.WriteLine(name + ": " + source.Width + "x" + source.Height + ", foreground=" + foregroundPixels + ", edge=" + partialPixels + ", SVG=" + new FileInfo(svgPath).Length + " bytes");
                }
            }
        }
    }
}
