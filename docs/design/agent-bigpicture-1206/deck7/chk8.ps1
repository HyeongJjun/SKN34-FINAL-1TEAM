param([string]$Pptx)
$ErrorActionPreference = "Stop"
$app = New-Object -ComObject PowerPoint.Application
foreach ($q in $app.Presentations) { if ($q.FullName -eq $Pptx) { throw "열려 있음" } }
$p = $app.Presentations.Open($Pptx, $true, $false, $false)
$dir = Split-Path $PSCommandPath
foreach ($i in 49,50,51,52) { $p.Slides.Item($i).Export((Join-Path $dir "chk$i.png"), "PNG", 1920, 1080) }
# 글 넘침
foreach ($sh in $p.Slides.Item(50).Shapes) { if ($sh.HasTextFrame) { $tf = $sh.TextFrame2; if ($tf.TextRange.BoundHeight -gt $sh.Height + 2) { "넘침: " + $tf.TextRange.Text } } }
# 쪽 번호
$out = @()
for ($i = 48; $i -le $p.Slides.Count; $i++) { $n = ""; foreach ($sh in $p.Slides.Item($i).Shapes) { if ($sh.HasTextFrame -and $sh.Top -gt 489 -and $sh.Height -lt 36 -and $sh.TextFrame.TextRange.Text -match '^\d+$') { $n = $sh.TextFrame.TextRange.Text } }; $out += "$i=$n" }
$out -join " "
$p.SaveAs(($Pptx -replace '\.pptx$', '.pdf'), 32)
$p.Close()
