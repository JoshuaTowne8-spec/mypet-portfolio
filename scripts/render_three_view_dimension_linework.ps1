param(
    [string]$OutputImage = "C:\Users\thejo\Desktop\studio\mypet\renderings\market-three-view-dimensions-transparent-v57.png"
)

Add-Type -AssemblyName System.Drawing

$width = 2600
$height = 1000
$bitmap = New-Object System.Drawing.Bitmap($width, $height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$bitmap.SetResolution(144, 144)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$graphics.Clear([System.Drawing.Color]::Transparent)

$outline = [System.Drawing.ColorTranslator]::FromHtml("#555A58")
$detail = [System.Drawing.ColorTranslator]::FromHtml("#777C79")
$dark = [System.Drawing.ColorTranslator]::FromHtml("#1F2422")
$dim = [System.Drawing.ColorTranslator]::FromHtml("#686D6A")

$outerPen = New-Object System.Drawing.Pen($outline, 4)
$outerPen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$innerPen = New-Object System.Drawing.Pen($detail, 2.6)
$innerPen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$finePen = New-Object System.Drawing.Pen($detail, 2)
$dimPen = New-Object System.Drawing.Pen($dim, 2)
$dimBrush = New-Object System.Drawing.SolidBrush($dim)
$titleBrush = New-Object System.Drawing.SolidBrush($dark)
$dotBrush = New-Object System.Drawing.SolidBrush($detail)
$sensorBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(38, 42, 40))

$titleFont = New-Object System.Drawing.Font("Segoe UI Semibold", 25, [System.Drawing.FontStyle]::Bold)
$dimensionFont = New-Object System.Drawing.Font("Segoe UI", 20, [System.Drawing.FontStyle]::Regular)

function New-Path {
    return New-Object System.Drawing.Drawing2D.GraphicsPath
}

function Draw-HorizontalDimension {
    param([float]$X1,[float]$X2,[float]$ObjectY,[float]$LineY,[string]$Label)
    $graphics.DrawLine($dimPen, $X1, $ObjectY, $X1, $LineY + 10)
    $graphics.DrawLine($dimPen, $X2, $ObjectY, $X2, $LineY + 10)
    $graphics.DrawLine($dimPen, $X1, $LineY, $X2, $LineY)
    $graphics.FillPolygon($dimBrush, [System.Drawing.PointF[]]@(
        [System.Drawing.PointF]::new($X1,$LineY),
        [System.Drawing.PointF]::new($X1+12,$LineY-6),
        [System.Drawing.PointF]::new($X1+12,$LineY+6)
    ))
    $graphics.FillPolygon($dimBrush, [System.Drawing.PointF[]]@(
        [System.Drawing.PointF]::new($X2,$LineY),
        [System.Drawing.PointF]::new($X2-12,$LineY-6),
        [System.Drawing.PointF]::new($X2-12,$LineY+6)
    ))
    $size = $graphics.MeasureString($Label, $dimensionFont)
    $graphics.DrawString($Label, $dimensionFont, $dimBrush, (($X1+$X2-$size.Width)/2), $LineY+8)
}

function Draw-VerticalDimension {
    param([float]$Y1,[float]$Y2,[float]$ObjectX,[float]$LineX,[string]$Label,[ValidateSet("Left","Right")][string]$Side)
    if ($Side -eq "Left") {
        $ext = $LineX - 12
    } else {
        $ext = $LineX + 12
    }
    $graphics.DrawLine($dimPen, $ObjectX, $Y1, $ext, $Y1)
    $graphics.DrawLine($dimPen, $ObjectX, $Y2, $ext, $Y2)
    $graphics.DrawLine($dimPen, $LineX, $Y1, $LineX, $Y2)
    $graphics.FillPolygon($dimBrush, [System.Drawing.PointF[]]@(
        [System.Drawing.PointF]::new($LineX,$Y1),
        [System.Drawing.PointF]::new($LineX-6,$Y1+12),
        [System.Drawing.PointF]::new($LineX+6,$Y1+12)
    ))
    $graphics.FillPolygon($dimBrush, [System.Drawing.PointF[]]@(
        [System.Drawing.PointF]::new($LineX,$Y2),
        [System.Drawing.PointF]::new($LineX-6,$Y2-12),
        [System.Drawing.PointF]::new($LineX+6,$Y2-12)
    ))
    $size = $graphics.MeasureString($Label, $dimensionFont)
    if ($Side -eq "Left") {
        $textX = $LineX - $size.Width - 18
    } else {
        $textX = $LineX + 18
    }
    $graphics.DrawString($Label, $dimensionFont, $dimBrush, $textX, (($Y1+$Y2-$size.Height)/2))
}

# Titles
$graphics.DrawString("FRONT VIEW", $titleFont, $titleBrush, 350, 55)
$graphics.DrawString("RIGHT SIDE VIEW", $titleFont, $titleBrush, 1130, 55)
$graphics.DrawString("TOP VIEW", $titleFont, $titleBrush, 2050, 55)

# FRONT VIEW — current envelope 250 W x 285 H mm
$front = New-Path
$front.StartFigure()
$front.AddBezier(250,715, 238,625, 262,365, 335,245)
$front.AddBezier(335,245, 368,197, 424,182, 470,182)
$front.AddBezier(470,182, 523,182, 580,203, 612,247)
$front.AddBezier(612,247, 682,360, 706,625, 694,715)
$front.AddBezier(694,715, 688,752, 662,770, 626,770)
$front.AddLine(626,770,315,770)
$front.AddBezier(315,770, 279,770, 255,751, 250,715)
$front.CloseFigure()
$graphics.DrawPath($outerPen,$front)

$frontOpening = New-Path
$frontOpening.StartFigure()
$frontOpening.AddBezier(320,568, 315,495, 326,367, 365,307)
$frontOpening.AddBezier(365,307, 390,272, 425,260, 470,260)
$frontOpening.AddBezier(470,260, 516,260, 552,273, 575,307)
$frontOpening.AddBezier(575,307, 615,367, 626,495, 619,568)
$frontOpening.AddBezier(619,568, 615,606, 590,625, 555,630)
$frontOpening.AddBezier(555,630, 505,637, 430,637, 383,630)
$frontOpening.AddBezier(383,630, 346,625, 323,606, 320,568)
$frontOpening.CloseFigure()
$graphics.DrawPath($innerPen,$frontOpening)

$cushion = New-Object System.Drawing.RectangleF(365,596,210,32)
$graphics.DrawEllipse($finePen,$cushion)

# six time markers
$markerXs = @(382,417,452,487,522,557)
for ($i=0; $i -lt $markerXs.Count; $i++) {
    $graphics.DrawLine($innerPen,$markerXs[$i],235 - [Math]::Abs(470-$markerXs[$i])*0.16,$markerXs[$i]+5,257 - [Math]::Abs(470-$markerXs[$i])*0.11)
}

$sensorRect = New-Object System.Drawing.RectangleF(415,268,110,28)
$graphics.FillEllipse($sensorBrush, 415,268,28,28)
$graphics.FillEllipse($sensorBrush, 497,268,28,28)
$graphics.FillRectangle($sensorBrush,429,268,82,28)
$graphics.DrawEllipse($finePen,461,273,18,18)
$graphics.DrawEllipse($finePen,467,279,6,6)

$graphics.DrawEllipse($innerPen,380,679,44,44)
$graphics.DrawLine($innerPen,402,686,402,704)
$graphics.DrawArc($innerPen,391,691,22,22,-45,270)
$graphics.DrawRectangle($innerPen,454,685,92,34)
$graphics.DrawLine($innerPen,470,702,487,702)
$graphics.DrawLine($innerPen,513,702,532,702)
$graphics.DrawLine($innerPen,522,693,522,711)
$graphics.DrawLine($finePen,292,770,292,778)
$graphics.DrawLine($finePen,648,770,648,778)

Draw-VerticalDimension 182 770 250 190 "285 mm" Left
Draw-HorizontalDimension 250 694 770 848 "250 mm"

# RIGHT SIDE VIEW — current envelope 260 D x 285 H mm
$side = New-Path
$side.StartFigure()
$side.AddBezier(1080,712,1072,635,1083,485,1110,340)
$side.AddBezier(1110,340,1122,270,1150,220,1200,195)
$side.AddBezier(1200,195,1290,164,1405,182,1465,245)
$side.AddBezier(1465,245,1525,330,1548,540,1540,715)
$side.AddBezier(1540,715,1538,750,1510,770,1478,770)
$side.AddLine(1478,770,1120,770)
$side.AddBezier(1120,770,1090,770,1082,748,1080,712)
$side.CloseFigure()
$graphics.DrawPath($outerPen,$side)

$sideOpening = New-Path
$sideOpening.StartFigure()
$sideOpening.AddBezier(1110,550,1113,465,1126,370,1152,300)
$sideOpening.AddBezier(1152,300,1165,270,1180,248,1200,230)
$sideOpening.AddBezier(1192,320,1188,414,1190,505,1187,565)
$sideOpening.AddBezier(1187,565,1160,590,1125,598,1108,592)
$sideOpening.CloseFigure()
$graphics.DrawPath($innerPen,$sideOpening)
$graphics.DrawArc($finePen,1265,330,58,58,0,360)
$graphics.DrawArc($finePen,1282,347,24,24,-60,120)
$graphics.DrawArc($finePen,1287,352,14,14,-60,120)

# upper service seam
$serviceTop = New-Path
$serviceTop.StartFigure()
$serviceTop.AddBezier(1192,195,1235,182,1320,180,1365,192)
$serviceTop.AddBezier(1365,192,1375,201,1377,212,1370,220)
$serviceTop.AddBezier(1370,220,1325,208,1240,208,1195,220)
$graphics.DrawPath($finePen,$serviceTop)

# triangular speaker perforation field
for ($row=0; $row -lt 9; $row++) {
    for ($col=0; $col -le $row+2; $col++) {
        $x = 1390 + ($col*10)
        $y = 620 + ($row*10)
        $graphics.FillEllipse($dotBrush,$x,$y,3.6,3.6)
    }
}
$graphics.DrawLine($finePen,1102,770,1102,778)
$graphics.DrawLine($finePen,1518,770,1518,778)

Draw-VerticalDimension 182 770 1540 1600 "285 mm" Right
Draw-HorizontalDimension 1080 1540 770 848 "260 mm"

# TOP VIEW — current envelope 250 W x 260 D mm
$top = New-Path
$top.StartFigure()
$top.AddBezier(1935,250,1935,205,1995,178,2160,172)
$top.AddBezier(2160,172,2325,178,2385,205,2385,250)
$top.AddLine(2385,250,2385,650)
$top.AddBezier(2385,650,2385,705,2320,742,2160,748)
$top.AddBezier(2160,748,2000,742,1935,705,1935,650)
$top.CloseFigure()
$graphics.DrawPath($outerPen,$top)

$topSeam = New-Path
$topSeam.StartFigure()
$topSeam.AddBezier(1955,350,2010,300,2080,285,2160,285)
$topSeam.AddBezier(2160,285,2240,285,2310,300,2365,350)
$graphics.DrawPath($innerPen,$topSeam)

$topHatch = New-Object System.Drawing.RectangleF(2080,215,160,72)
$graphics.DrawArc($innerPen,2080,215,48,48,180,90)
$graphics.DrawLine($innerPen,2104,215,2216,215)
$graphics.DrawArc($innerPen,2192,215,48,48,270,90)
$graphics.DrawLine($innerPen,2240,239,2240,263)
$graphics.DrawArc($innerPen,2192,239,48,48,0,90)
$graphics.DrawLine($innerPen,2216,287,2104,287)
$graphics.DrawArc($innerPen,2080,239,48,48,90,90)
$graphics.DrawLine($innerPen,2080,263,2080,239)

$topOpening = New-Path
$topOpening.StartFigure()
$topOpening.AddBezier(1995,610,2040,575,2100,565,2160,565)
$topOpening.AddBezier(2160,565,2220,565,2280,575,2325,610)
$topOpening.AddBezier(2325,610,2320,670,2270,700,2160,705)
$topOpening.AddBezier(2160,705,2050,700,2000,670,1995,610)
$topOpening.CloseFigure()
$graphics.DrawPath($innerPen,$topOpening)

$graphics.DrawEllipse($finePen,2050,676,26,18)
$graphics.DrawRectangle($finePen,2095,677,82,16)
$graphics.DrawLine($finePen,2110,685,2125,685)
$graphics.DrawLine($finePen,2148,685,2165,685)

Draw-HorizontalDimension 1935 2385 748 848 "250 mm"
# User-requested placement: vertical top-view dimension line on the far right
Draw-VerticalDimension 172 748 2385 2435 "260 mm" Right

$bitmap.Save($OutputImage,[System.Drawing.Imaging.ImageFormat]::Png)

$front.Dispose(); $frontOpening.Dispose(); $side.Dispose(); $sideOpening.Dispose(); $serviceTop.Dispose(); $top.Dispose(); $topSeam.Dispose(); $topOpening.Dispose()
$outerPen.Dispose(); $innerPen.Dispose(); $finePen.Dispose(); $dimPen.Dispose(); $dimBrush.Dispose(); $titleBrush.Dispose(); $dotBrush.Dispose(); $sensorBrush.Dispose()
$titleFont.Dispose(); $dimensionFont.Dispose(); $graphics.Dispose(); $bitmap.Dispose()

Write-Output $OutputImage
