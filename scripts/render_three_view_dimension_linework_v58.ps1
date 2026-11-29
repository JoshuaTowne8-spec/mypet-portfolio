param(
    [string]$OutputImage = "C:\Users\thejo\Desktop\studio\mypet\renderings\market-three-view-linework-white-v60.png"
)

Add-Type -AssemblyName System.Drawing

$width = 2700
$height = 1000
$bitmap = New-Object System.Drawing.Bitmap($width, $height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$bitmap.SetResolution(144, 144)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$graphics.Clear([System.Drawing.Color]::White)

$outline = [System.Drawing.ColorTranslator]::FromHtml("#191919")
$detail = [System.Drawing.ColorTranslator]::FromHtml("#2A2A2A")
$dark = [System.Drawing.ColorTranslator]::FromHtml("#111111")
$dim = [System.Drawing.ColorTranslator]::FromHtml("#242424")

$outerPen = New-Object System.Drawing.Pen($outline, 3.0)
$outerPen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$innerPen = New-Object System.Drawing.Pen($detail, 2.1)
$innerPen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$finePen = New-Object System.Drawing.Pen($detail, 1.5)
$dimPen = New-Object System.Drawing.Pen($dim, 1.4)
$dimBrush = New-Object System.Drawing.SolidBrush($dim)
$titleBrush = New-Object System.Drawing.SolidBrush($dark)
$dotBrush = New-Object System.Drawing.SolidBrush($detail)
$sensorBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(52, 56, 54))

$titleFont = New-Object System.Drawing.Font("Segoe UI Semibold", 24, [System.Drawing.FontStyle]::Bold)
$dimensionFont = New-Object System.Drawing.Font("Segoe UI", 19, [System.Drawing.FontStyle]::Regular)

function New-Path { return New-Object System.Drawing.Drawing2D.GraphicsPath }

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
    $ext = if ($Side -eq "Left") { $LineX - 12 } else { $LineX + 12 }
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
    $textX = if ($Side -eq "Left") { $LineX - $size.Width - 18 } else { $LineX + 18 }
    $graphics.DrawString($Label, $dimensionFont, $dimBrush, $textX, (($Y1+$Y2-$size.Height)/2))
}

# Shared orthographic scale: 2 px = 1 mm.
# FRONT VIEW: 250 W x 280 H mm = 500 x 560 px.
$graphics.DrawString("FRONT VIEW", $titleFont, $titleBrush, 375, 55)
$front = New-Path
$front.StartFigure()
$front.AddBezier(250,690, 240,590, 270,350, 340,245)
$front.AddBezier(340,245, 375,205, 430,190, 500,190)
$front.AddBezier(500,190, 570,190, 625,205, 660,245)
$front.AddBezier(660,245, 730,350, 760,590, 750,690)
$front.AddBezier(750,690, 746,730, 715,750, 675,750)
$front.AddLine(675,750,325,750)
$front.AddBezier(325,750, 285,750, 254,730, 250,690)
$front.CloseFigure()
$graphics.DrawPath($outerPen,$front)

$frontOpening = New-Path
$frontOpening.StartFigure()
$frontOpening.AddBezier(315,555, 312,465, 326,350, 370,292)
$frontOpening.AddBezier(370,292, 400,260, 442,250, 500,250)
$frontOpening.AddBezier(500,250, 558,250, 600,260, 630,292)
$frontOpening.AddBezier(630,292, 674,350, 688,465, 685,555)
$frontOpening.AddBezier(685,555, 682,603, 652,624, 610,632)
$frontOpening.AddBezier(610,632, 550,641, 450,641, 390,632)
$frontOpening.AddBezier(390,632, 348,624, 318,603, 315,555)
$frontOpening.CloseFigure()
$graphics.DrawPath($innerPen,$frontOpening)
$frontWindow = New-Path
$frontWindow.StartFigure()
$frontWindow.AddBezier(326,552, 323,467, 337,360, 378,306)
$frontWindow.AddBezier(378,306, 407,275, 448,265, 500,265)
$frontWindow.AddBezier(500,265, 552,265, 593,275, 622,306)
$frontWindow.AddBezier(622,306, 663,360, 677,467, 674,552)
$frontWindow.AddBezier(674,552, 671,591, 647,610, 606,617)
$graphics.DrawPath($finePen,$frontWindow)
$graphics.DrawEllipse($finePen,377,592,246,38)
$graphics.DrawArc($finePen,383,596,234,29,0,180)

$markerXs = @(397,438,479,520,561,602)
for ($i=0; $i -lt $markerXs.Count; $i++) {
    $arc = [Math]::Abs(500-$markerXs[$i]) * 0.13
    $graphics.DrawLine($innerPen,$markerXs[$i],226+$arc,$markerXs[$i]+5,249+$arc)
}

$graphics.DrawArc($innerPen,438,258,27,27,90,180)
$graphics.DrawLine($innerPen,451.5,258,548.5,258)
$graphics.DrawArc($innerPen,535,258,27,27,270,180)
$graphics.DrawLine($innerPen,451.5,285,548.5,285)
$graphics.FillEllipse($sensorBrush,490,261,22,22)
$graphics.DrawEllipse($finePen,496,267,10,10)
$graphics.FillEllipse($sensorBrush,451,267,8,8)
$graphics.FillEllipse($sensorBrush,541,267,8,8)

$graphics.DrawEllipse($innerPen,397,675,44,44)
$graphics.DrawLine($innerPen,419,682,419,700)
$graphics.DrawArc($innerPen,408,687,22,22,-45,270)
$graphics.DrawRectangle($innerPen,470,681,102,34)
$graphics.DrawLine($innerPen,486,698,505,698)
$graphics.DrawLine($innerPen,538,698,558,698)
$graphics.DrawLine($innerPen,548,689,548,707)
$graphics.DrawLine($finePen,292,750,292,758)
$graphics.DrawLine($finePen,708,750,708,758)

Draw-VerticalDimension 190 750 250 185 "280 mm" Left
Draw-HorizontalDimension 250 750 750 840 "250 mm"

# RIGHT SIDE VIEW: 250 D x 280 H mm = 500 x 560 px.
$graphics.DrawString("RIGHT SIDE VIEW", $titleFont, $titleBrush, 1120, 55)
$side = New-Path
$side.StartFigure()
$side.AddBezier(1050,690, 1042,600, 1058,430, 1092,315)
$side.AddBezier(1092,315, 1112,245, 1155,205, 1215,190)
$side.AddBezier(1215,190, 1325,170, 1445,215, 1495,315)
$side.AddBezier(1495,315, 1540,420, 1558,610, 1550,690)
$side.AddBezier(1550,690, 1547,730, 1517,750, 1475,750)
$side.AddLine(1475,750,1125,750)
$side.AddBezier(1125,750, 1083,750, 1053,730, 1050,690)
$side.CloseFigure()
$graphics.DrawPath($outerPen,$side)

$sideOpening = New-Path
$sideOpening.StartFigure()
$sideOpening.AddBezier(1077,568, 1080,462, 1094,362, 1124,290)
$sideOpening.AddBezier(1124,290, 1140,254, 1158,229, 1182,210)
$sideOpening.AddBezier(1173,316, 1168,420, 1170,505, 1167,565)
$sideOpening.AddBezier(1167,565, 1140,592, 1103,600, 1076,592)
$sideOpening.CloseFigure()
$graphics.DrawPath($innerPen,$sideOpening)

$sideWindow = New-Path
$sideWindow.StartFigure()
$sideWindow.AddBezier(1088,557, 1090,463, 1103,371, 1131,304)
$sideWindow.AddBezier(1131,304, 1143,274, 1156,252, 1172,237)
$sideWindow.AddBezier(1164,330, 1161,420, 1162,500, 1159,554)
$sideWindow.AddBezier(1159,554, 1137,575, 1108,583, 1088,578)
$graphics.DrawPath($finePen,$sideWindow)

$graphics.DrawEllipse($finePen,1280,328,58,58)
$graphics.DrawArc($finePen,1294,342,30,30,-58,116)
$graphics.DrawArc($finePen,1301,349,16,16,-58,116)

$serviceTop = New-Path
$serviceTop.StartFigure()
$serviceTop.AddBezier(1192,225, 1240,207, 1338,205, 1395,224)
$serviceTop.AddBezier(1395,224, 1405,229, 1408,237, 1398,244)
$serviceTop.AddBezier(1398,244, 1338,229, 1242,229, 1195,245)
$serviceTop.AddBezier(1195,245, 1188,240, 1187,232, 1192,225)
$serviceTop.CloseFigure()
$graphics.DrawPath($finePen,$serviceTop)

for ($row=0; $row -lt 9; $row++) {
    for ($col=0; $col -le $row+2; $col++) {
        $graphics.FillEllipse($dotBrush,1372+($col*10),616+($row*10),3.6,3.6)
    }
}
$graphics.DrawLine($finePen,1090,750,1090,758)
$graphics.DrawLine($finePen,1510,750,1510,758)

Draw-VerticalDimension 190 750 1550 1610 "280 mm" Right
Draw-HorizontalDimension 1050 1550 750 840 "250 mm"

# TOP VIEW: 250 W x 250 D mm = 500 x 500 px.
$graphics.DrawString("TOP VIEW", $titleFont, $titleBrush, 2075, 55)
$top = New-Path
$top.StartFigure()
$top.AddBezier(1930,290, 1930,240, 2015,210, 2180,210)
$top.AddBezier(2180,210, 2345,210, 2430,240, 2430,290)
$top.AddLine(2430,290,2430,590)
$top.AddBezier(2430,590, 2430,670, 2340,710, 2180,710)
$top.AddBezier(2180,710, 2020,710, 1930,670, 1930,590)
$top.CloseFigure()
$graphics.DrawPath($outerPen,$top)

$topSeam = New-Path
$topSeam.StartFigure()
$topSeam.AddBezier(1952,344, 2010,300, 2090,285, 2180,285)
$topSeam.AddBezier(2180,285, 2270,285, 2350,300, 2408,344)
$graphics.DrawPath($innerPen,$topSeam)

$graphics.DrawArc($innerPen,2088,220,52,52,180,90)
$graphics.DrawLine($innerPen,2114,220,2246,220)
$graphics.DrawArc($innerPen,2220,220,52,52,270,90)
$graphics.DrawLine($innerPen,2272,246,2272,269)
$graphics.DrawArc($innerPen,2220,243,52,52,0,90)
$graphics.DrawLine($innerPen,2246,295,2114,295)
$graphics.DrawArc($innerPen,2088,243,52,52,90,90)
$graphics.DrawLine($innerPen,2088,269,2088,246)

$topOpening = New-Path
$topOpening.StartFigure()
$topOpening.AddBezier(1998,575, 2045,540, 2110,530, 2180,530)
$topOpening.AddBezier(2180,530, 2250,530, 2315,540, 2362,575)
$topOpening.AddBezier(2362,575, 2355,646, 2295,680, 2180,684)
$topOpening.AddBezier(2180,684, 2065,680, 2005,646, 1998,575)
$topOpening.CloseFigure()
$graphics.DrawPath($innerPen,$topOpening)
$graphics.DrawEllipse($finePen,2070,655,26,18)
$graphics.DrawRectangle($finePen,2112,656,86,16)
$graphics.DrawLine($finePen,2128,664,2144,664)
$graphics.DrawLine($finePen,2168,664,2186,664)

Draw-HorizontalDimension 1930 2430 710 840 "250 mm"
# User requirement: place the top-view vertical dimension on the far right.
Draw-VerticalDimension 210 710 2430 2490 "250 mm" Right

$bitmap.Save($OutputImage,[System.Drawing.Imaging.ImageFormat]::Png)

$front.Dispose(); $frontOpening.Dispose(); $frontWindow.Dispose(); $side.Dispose(); $sideOpening.Dispose(); $sideWindow.Dispose(); $serviceTop.Dispose(); $top.Dispose(); $topSeam.Dispose(); $topOpening.Dispose()
$outerPen.Dispose(); $innerPen.Dispose(); $finePen.Dispose(); $dimPen.Dispose(); $dimBrush.Dispose(); $titleBrush.Dispose(); $dotBrush.Dispose(); $sensorBrush.Dispose()
$titleFont.Dispose(); $dimensionFont.Dispose(); $graphics.Dispose(); $bitmap.Dispose()

Write-Output $OutputImage
