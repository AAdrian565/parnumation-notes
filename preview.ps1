# Render Parnumation text to a PNG so you can see it without ProPresenter.
# Usage: powershell -NoProfile -File preview.ps1 -Out out.png -In lines.txt [-Size 100] [-Label]
#        (one line of Parnumation text per line of lines.txt; -Text "..." works for a single line)
param([Parameter(Mandatory)][string]$Out, [string]$In, [string]$Text, [int]$Size = 100, [switch]$Label)
if ($In) { $Lines = @(Get-Content -LiteralPath $In -Encoding UTF8 | Where-Object { $_ -ne '' }) } elseif ($Text) { $Lines = @($Text) } else { throw "give -In file or -Text" }
Add-Type -AssemblyName System.Drawing
$font = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts\Parnumation 3.ttf'
if (-not (Test-Path $font)) { $font = 'C:\Windows\Fonts\Parnumation 3.ttf' }
if (-not (Test-Path $font)) { throw "Parnumation 3.ttf not found" }
$pfc = New-Object System.Drawing.Text.PrivateFontCollection; $pfc.AddFontFile($font)
$f = New-Object System.Drawing.Font($pfc.Families[0], [single]$Size, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$lf = New-Object System.Drawing.Font('Consolas', [single]22, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$fmt = [System.Drawing.StringFormat]::GenericTypographic
$fmt.FormatFlags = $fmt.FormatFlags -bor [System.Drawing.StringFormatFlags]::MeasureTrailingSpaces
$lineH = [int]($Size * 1.9) + ($(if ($Label) { 30 } else { 0 }))
$probe = [System.Drawing.Graphics]::FromImage((New-Object System.Drawing.Bitmap(1, 1)))
$w = 200; foreach ($t in $Lines) { $w = [Math]::Max($w, [int]$probe.MeasureString($t, $f, 100000, $fmt).Width + 80) }
$bmp = New-Object System.Drawing.Bitmap($w, ($lineH * $Lines.Count + 20))
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::Black); $g.TextRenderingHint = 'AntiAlias'
$y = 10
foreach ($t in $Lines) {
  if ($Label) { $g.DrawString($t, $lf, [System.Drawing.Brushes]::Gray, 20, $y); $y += 30 }
  $g.DrawString($t, $f, [System.Drawing.Brushes]::White, 40, [single]($y + $Size * 0.2), $fmt)
  $y += $lineH - ($(if ($Label) { 30 } else { 0 }))
}
$bmp.Save($Out); "wrote $Out"
