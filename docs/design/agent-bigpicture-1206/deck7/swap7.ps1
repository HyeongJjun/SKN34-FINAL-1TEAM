param([string]$Pptx, [string]$Video, [string]$Json)
$ErrorActionPreference = "Stop"
$cfg = Get-Content -Raw -Encoding UTF8 $Json | ConvertFrom-Json
$app = New-Object -ComObject PowerPoint.Application
foreach ($q in $app.Presentations) { if ($q.FullName -eq $Pptx) { throw "합본이 PowerPoint에 열려 있음, 닫고 다시" } }
$p = $app.Presentations.Open($Pptx, $false, $false, $false)
$s = $p.Slides.Item(21)
function Get-Sh($n) { $s.Shapes.Item($n) }
# 영상 바꾸기
(Get-Sh "시연 영상").Delete()
$m = $s.Shapes.AddMediaObject2($Video, $false, $true, 50, 131, 489.5, 350)
$m.Name = "시연 영상"
# 글
(Get-Sh "TextBox 12").TextFrame.TextRange.Text = $cfg.lead
(Get-Sh "TextBox 13").TextFrame.TextRange.Text = $cfg.label
foreach ($n in "Rectangle 8","Rectangle 9","TextBox 22","TextBox 23","TextBox 24","TextBox 25") { (Get-Sh $n).Delete() }
for ($i = 0; $i -lt 4; $i++) {
  $T = 150 + $i * 85
  $r = Get-Sh ("Rectangle " + (4 + $i)); $r.Top = $T; $r.Height = 70
  $num = Get-Sh ("TextBox " + (14 + 2 * $i)); $num.Top = $T + 12
  $tt = Get-Sh ("TextBox " + (15 + 2 * $i))
  $row = $cfg.rows[$i]
  $num.TextFrame.TextRange.Text = $row[0]
  $tt.TextFrame.TextRange.Text = $row[1]; $tt.TextFrame.WordWrap = 0; $tt.Top = $T + 10
  $d = $tt.Duplicate().Item(1)
  $d.Left = $tt.Left; $d.Top = $T + 38
  $d.TextFrame.TextRange.Text = $row[2]
  $d.TextFrame.TextRange.Font.Size = [Math]::Round($tt.TextFrame.TextRange.Font.Size * 0.78)
  $d.TextFrame.TextRange.Font.Bold = 0
  $d.TextFrame.TextRange.Font.Color.RGB = 107 + 114 * 256 + 128 * 65536
  $d.Name = "Desc " + ($i + 1)
}
# 노트
foreach ($k in $cfg.notes.PSObject.Properties) {
  $ns = $p.Slides.Item([int]$k.Name).NotesPage.Shapes
  foreach ($x in $ns) { if ($x.Type -eq 14 -and $x.PlaceholderFormat.Type -eq 2) { $x.TextFrame.TextRange.Text = $k.Value } }
}
$p.Save()
$s.Export((Join-Path (Split-Path $Json) "s21.png"), "PNG", 1920, 1080)
$p.SaveAs(($Pptx -replace '\.pptx$', '.pdf'), 32)
$p.Close()
"done"
