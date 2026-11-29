param(
    [string]$InputImage = "C:\Users\thejo\Desktop\studio\mypet\renderings\market-exploded-fuller-v49.png",
    [string]$OutputImage = "C:\Users\thejo\Desktop\studio\mypet\renderings\market-exploded-fuller-annotated-v50.png"
)

Add-Type -AssemblyName System.Drawing

$canvasWidth = 3000
$canvasHeight = 1600
$imageX = 450
$imageY = 300
$imageWidth = 2100
$imageHeight = 1050

$bitmap = New-Object System.Drawing.Bitmap($canvasWidth, $canvasHeight)
$bitmap.SetResolution(144, 144)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$graphics.Clear([System.Drawing.ColorTranslator]::FromHtml("#F5F1ED"))

$source = [System.Drawing.Image]::FromFile($InputImage)
$graphics.DrawImage($source, $imageX, $imageY, $imageWidth, $imageHeight)

$titleFont = New-Object System.Drawing.Font("Segoe UI Semibold", 44, [System.Drawing.FontStyle]::Bold)
$subtitleFont = New-Object System.Drawing.Font("Segoe UI", 18, [System.Drawing.FontStyle]::Regular)
$labelFont = New-Object System.Drawing.Font("Segoe UI Semibold", 18, [System.Drawing.FontStyle]::Bold)
$cnFont = New-Object System.Drawing.Font("Microsoft YaHei UI", 13, [System.Drawing.FontStyle]::Regular)
$smallFont = New-Object System.Drawing.Font("Segoe UI", 17, [System.Drawing.FontStyle]::Regular)

$textBrush = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml("#3E332E"))
$mutedBrush = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml("#7A675D"))
$accentBrush = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml("#C96A2B"))
$accentPen = New-Object System.Drawing.Pen([System.Drawing.ColorTranslator]::FromHtml("#D97833"), 4)
$accentPen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$dotBrush = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml("#F7F1EB"))
$dotOutline = New-Object System.Drawing.Pen([System.Drawing.ColorTranslator]::FromHtml("#D97833"), 3)

$graphics.DrawString("EXPLODED STRUCTURE", $titleFont, $textBrush, 58, 38)
$graphics.DrawString("Compact AMOLED optical system · market-ready internal architecture", $subtitleFont, $mutedBrush, 62, 148)

$badgeRect = New-Object System.Drawing.RectangleF(2210, 42, 720, 94)
$badgePath = New-Object System.Drawing.Drawing2D.GraphicsPath
$radius = 24
$badgePath.AddArc($badgeRect.X, $badgeRect.Y, $radius, $radius, 180, 90)
$badgePath.AddArc($badgeRect.Right - $radius, $badgeRect.Y, $radius, $radius, 270, 90)
$badgePath.AddArc($badgeRect.Right - $radius, $badgeRect.Bottom - $radius, $radius, $radius, 0, 90)
$badgePath.AddArc($badgeRect.X, $badgeRect.Bottom - $radius, $radius, $radius, 90, 90)
$badgePath.CloseFigure()
$badgeBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(232, 224, 212))
$graphics.FillPath($badgeBrush, $badgePath)
$graphics.DrawString("Overall envelope  250 W × 260 D × 285 H mm", $smallFont, $textBrush, 2260, 72)

function Convert-Target([double]$sourceX, [double]$sourceY) {
    return [System.Drawing.PointF]::new(
        [single]($imageX + ($sourceX / 1774.0) * $imageWidth),
        [single]($imageY + ($sourceY / 887.0) * $imageHeight)
    )
}

function Draw-Callout {
    param(
        [string]$English,
        [string]$Chinese,
        [ValidateSet("Left", "Right")][string]$Side,
        [single]$Y,
        [double]$TargetX,
        [double]$TargetY
    )

    $target = Convert-Target $TargetX $TargetY
    if ($Side -eq "Left") {
        $textX = 58
        $lineStartX = 430
        $elbowX = 445
        $align = New-Object System.Drawing.StringFormat
        $align.Alignment = [System.Drawing.StringAlignment]::Near
        $graphics.DrawString($English, $labelFont, $textBrush, $textX, $Y)
        $graphics.DrawString($Chinese, $cnFont, $accentBrush, $textX, $Y + 34)
    } else {
        $textX = 2565
        $lineStartX = 2555
        $elbowX = 2545
        $align = New-Object System.Drawing.StringFormat
        $align.Alignment = [System.Drawing.StringAlignment]::Near
        $graphics.DrawString($English, $labelFont, $textBrush, $textX, $Y)
        $graphics.DrawString($Chinese, $cnFont, $accentBrush, $textX, $Y + 34)
    }

    $lineY = $Y + 25
    $graphics.DrawLine($accentPen, $lineStartX, $lineY, $elbowX, $lineY)
    $graphics.DrawLine($accentPen, $elbowX, $lineY, $target.X, $target.Y)
    $graphics.FillEllipse($dotBrush, $target.X - 8, $target.Y - 8, 16, 16)
    $graphics.DrawEllipse($dotOutline, $target.X - 8, $target.Y - 8, 16, 16)
    $align.Dispose()
}

Draw-Callout "Front oak frame" "前部橡木面框" Left 300 170 560
Draw-Callout "Six-stage time indicator" "六段时间刻度（一亮五灭）" Left 465 205 238
Draw-Callout "Smoked PMMA window" "低透烟灰色 PMMA 透明窗" Left 630 430 365
Draw-Callout "Acoustic textile liner" "燕麦色声学织物内胆" Left 795 595 420
Draw-Callout "RGB / ToF sensor" "RGB／ToF 视觉传感器" Left 960 680 160
Draw-Callout "Power + volume" "配对电源键与音量调节键" Left 1125 165 665

Draw-Callout "AMOLED cassette" "顶部光学舱 165 × 105 × 28 mm" Right 245 965 205
Draw-Callout "45° optical combiner" "45° 薄型光学合成片" Right 405 930 360
Draw-Callout "Removable cushion" "可拆软垫 200 × 190 × 35 mm" Right 565 930 500
Draw-Callout "Main control PCB" "主控与电源管理板" Right 725 980 625
Draw-Callout "Stereo speakers" "双声道扬声器模块" Right 885 1185 650
Draw-Callout "Blower + air duct" "静音风机与独立风道" Right 1045 1340 350
Draw-Callout "Rear service cover" "圆润加厚后部检修盖" Right 1205 1600 405
Draw-Callout "Base tray + feet" "底部结构托盘与硅胶脚垫" Right 1365 970 770

$footerPen = New-Object System.Drawing.Pen([System.Drawing.ColorTranslator]::FromHtml("#D7C9BC"), 2)
$graphics.DrawLine($footerPen, 60, 1545, 2940, 1545)
$graphics.DrawString("Flat 5.5-inch AMOLED display · short optical path · no bulky projector · fuller rear housing for cooling and service access", $smallFont, $mutedBrush, 62, 1550)

$bitmap.Save($OutputImage, [System.Drawing.Imaging.ImageFormat]::Png)

$source.Dispose()
$graphics.Dispose()
$bitmap.Dispose()
$titleFont.Dispose()
$subtitleFont.Dispose()
$labelFont.Dispose()
$cnFont.Dispose()
$smallFont.Dispose()
$textBrush.Dispose()
$mutedBrush.Dispose()
$accentBrush.Dispose()
$accentPen.Dispose()
$dotBrush.Dispose()
$dotOutline.Dispose()
$badgeBrush.Dispose()
$badgePath.Dispose()
$footerPen.Dispose()

Write-Output $OutputImage
