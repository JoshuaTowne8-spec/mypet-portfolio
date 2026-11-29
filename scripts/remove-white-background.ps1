param(
    [Parameter(Mandatory = $true)][string]$InputPath,
    [Parameter(Mandatory = $true)][string]$OutputPath,
    [int]$MaxWidth = 2000,
    [int]$WhiteThreshold = 80
)

Add-Type -AssemblyName System.Drawing

$sourceCode = @'
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;

public static class WhiteBackgroundRemover
{
    public static void Process(string inputPath, string outputPath, int maxWidth, int threshold)
    {
        using (var source = new Bitmap(inputPath))
        {
            int width = Math.Min(maxWidth, source.Width);
            int height = (int)Math.Round(source.Height * (width / (double)source.Width));
            using (var image = new Bitmap(width, height, PixelFormat.Format32bppArgb))
            {
                using (var graphics = Graphics.FromImage(image))
                {
                    graphics.Clear(Color.White);
                    graphics.CompositingMode = CompositingMode.SourceCopy;
                    graphics.CompositingQuality = CompositingQuality.HighQuality;
                    graphics.InterpolationMode = InterpolationMode.HighQualityBicubic;
                    graphics.SmoothingMode = SmoothingMode.HighQuality;
                    graphics.PixelOffsetMode = PixelOffsetMode.HighQuality;
                    graphics.DrawImage(source, 0, 0, width, height);
                }

                var rect = new Rectangle(0, 0, width, height);
                var bits = image.LockBits(rect, ImageLockMode.ReadWrite, PixelFormat.Format32bppArgb);
                int stride = bits.Stride;
                byte[] pixels = new byte[stride * height];
                Marshal.Copy(bits.Scan0, pixels, 0, pixels.Length);

                int count = width * height;
                var connected = new bool[count];
                var queue = new int[count];
                int head = 0, tail = 0;

                Func<int, int, int> differenceFromWhite = (x, y) =>
                {
                    int offset = y * stride + x * 4;
                    int db = 255 - pixels[offset];
                    int dg = 255 - pixels[offset + 1];
                    int dr = 255 - pixels[offset + 2];
                    return Math.Max(dr, Math.Max(dg, db));
                };

                Action<int, int> enqueue = (x, y) =>
                {
                    int index = y * width + x;
                    if (!connected[index] && differenceFromWhite(x, y) <= threshold)
                    {
                        connected[index] = true;
                        queue[tail++] = index;
                    }
                };

                for (int x = 0; x < width; x++)
                {
                    enqueue(x, 0);
                    enqueue(x, height - 1);
                }
                for (int y = 1; y < height - 1; y++)
                {
                    enqueue(0, y);
                    enqueue(width - 1, y);
                }

                while (head < tail)
                {
                    int index = queue[head++];
                    int x = index % width;
                    int y = index / width;
                    if (x > 0) enqueue(x - 1, y);
                    if (x + 1 < width) enqueue(x + 1, y);
                    if (y > 0) enqueue(x, y - 1);
                    if (y + 1 < height) enqueue(x, y + 1);
                }

                for (int y = 0; y < height; y++)
                {
                    for (int x = 0; x < width; x++)
                    {
                        int index = y * width + x;
                        int offset = y * stride + x * 4;
                        if (!connected[index])
                        {
                            pixels[offset + 3] = 255;
                            continue;
                        }

                        int difference = differenceFromWhite(x, y);
                        if (difference <= 1)
                        {
                            pixels[offset] = pixels[offset + 1] = pixels[offset + 2] = 0;
                            pixels[offset + 3] = 0;
                            continue;
                        }

                        int alpha = Math.Min(255, (difference - 1) * 255 / Math.Max(1, threshold - 1));
                        for (int channel = 0; channel < 3; channel++)
                        {
                            int value = 255 - ((255 - pixels[offset + channel]) * 255 / Math.Max(1, alpha));
                            pixels[offset + channel] = (byte)Math.Max(0, Math.Min(255, value));
                        }
                        pixels[offset + 3] = (byte)alpha;
                    }
                }

                Marshal.Copy(pixels, 0, bits.Scan0, pixels.Length);
                image.UnlockBits(bits);
                Directory.CreateDirectory(Path.GetDirectoryName(outputPath));
                image.Save(outputPath, ImageFormat.Png);
            }
        }
    }
}
'@

$drawingDirectory = Split-Path -Parent ([System.Drawing.Bitmap].Assembly.Location)
$drawingAssemblies = @(
    [System.Drawing.Bitmap].Assembly.Location,
    [System.Drawing.Rectangle].Assembly.Location,
    (Join-Path $drawingDirectory 'System.Private.Windows.GdiPlus.dll'),
    (Join-Path $drawingDirectory 'System.Private.Windows.Core.dll')
)
Add-Type -TypeDefinition $sourceCode -ReferencedAssemblies $drawingAssemblies
[WhiteBackgroundRemover]::Process($InputPath, $OutputPath, $MaxWidth, $WhiteThreshold)
