param([int]$Week = 1)
Add-Type -AssemblyName System.Drawing
$root = Split-Path $PSScriptRoot -Parent
$inputDir = Join-Path $root ('slide-picture/week-{0:00}' -f $Week)
$outputDir = Join-Path $root 'content/_audit/slides'
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
$files = @(Get-ChildItem -LiteralPath $inputDir -Filter '*.jpg' | Sort-Object { [int]($_.BaseName -replace '\D','') })
for ($start=0; $start -lt $files.Count; $start+=12) {
    $page = [System.Drawing.Bitmap]::new(1800, 4*280)
    $g = [System.Drawing.Graphics]::FromImage($page)
    $g.Clear([System.Drawing.Color]::White)
    $font = [System.Drawing.Font]::new('Arial',14)
    for ($j=0; $j -lt 12 -and $start+$j -lt $files.Count; $j++) {
        $f = $files[$start+$j]
        $img = [System.Drawing.Image]::FromFile($f.FullName)
        $x = ($j%3)*600; $y = [math]::Floor($j/3)*280
        $g.DrawImage($img, [int]$x, [int]($y+22), 595, 252)
        $g.DrawString($f.BaseName,$font,[System.Drawing.Brushes]::Black,[single]$x,[single]$y)
        $img.Dispose()
    }
    $out = Join-Path $outputDir ('week-{0:00}-{1:00}.jpg' -f $Week,([int]($start/12)+1))
    $page.Save($out,[System.Drawing.Imaging.ImageFormat]::Jpeg)
    $g.Dispose(); $page.Dispose(); $font.Dispose()
    Write-Output $out
}
