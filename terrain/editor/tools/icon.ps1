# Generate a self-contained Windows icon using the same contour as the XAML header.
param([string]$Destination)
Add-Type -AssemblyName System.Drawing
$bitmap = [System.Drawing.Bitmap]::new(128,128)
$canvas = [System.Drawing.Graphics]::FromImage($bitmap)
$canvas.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$canvas.Clear([System.Drawing.ColorTranslator]::FromHtml('#19242D'))
$pen = [System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml('#77E2BF'),7)
$pen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$canvas.DrawPolygon($pen,[System.Drawing.Point[]]@([System.Drawing.Point]::new(10,98),[System.Drawing.Point]::new(48,29),[System.Drawing.Point]::new(68,62),[System.Drawing.Point]::new(82,39),[System.Drawing.Point]::new(118,98)))
$canvas.DrawLine($pen,45,97,69,59)
$canvas.DrawLine($pen,68,97,83,74)
$canvas.DrawLine($pen,83,72,98,97)
$bytes = [System.IO.MemoryStream]::new()
$bitmap.Save($bytes,[System.Drawing.Imaging.ImageFormat]::Png)
$writer = [System.IO.BinaryWriter]::new([System.IO.File]::Create($Destination))
try {
    $writer.Write([byte[]]@(0,0,1,0,1,0,128,128,0,0,1,0,32,0))
    $writer.Write([int]$bytes.Length)
    $writer.Write([int]22)
    $writer.Write($bytes.ToArray())
} finally {
    $writer.Dispose()
    $bytes.Dispose()
    $pen.Dispose()
    $canvas.Dispose()
    $bitmap.Dispose()
}
