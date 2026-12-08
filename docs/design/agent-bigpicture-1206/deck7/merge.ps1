# 합본: 정석 판 1~20쪽(시연 표지까지) + 시연 영상 장 + 6차 에이전트 플로우 뒤 (장 표지는 정석 판 것)
param([string]$Base, [string]$Mine, [string]$Video, [string]$Out)
$ErrorActionPreference = "Stop"
Copy-Item $Base $Out -Force
$app = New-Object -ComObject PowerPoint.Application
$p = $app.Presentations.Open($Out, $false, $false, $false)
$his = @{}; for ($i = 1; $i -le $p.Slides.Count; $i++) { $his[$i] = $p.Slides.Item($i).SlideID }
$n = $p.Slides.Count
[void]$p.Slides.InsertFromFile($Mine, $n, 25, 65)
$mn = @{}; for ($k = 25; $k -le 65; $k++) { $mn[$k] = $p.Slides.Item($n + $k - 24).SlideID }
$n = $p.Slides.Count
[void]$p.Slides.InsertFromFile((Resolve-Path "$PSScriptRoot\vtmp.pptx").Path, $n, 1, 1)
$vid = $p.Slides.Item($n + 1).SlideID

$order = @()
1..20 | % { $order += $his[$_] }
$order += $vid; $order += $his[21]
25..36 | % { $order += $mn[$_] }; $order += $his[35]
37..40 | % { $order += $mn[$_] }; $order += $his[42]
41..49 | % { $order += $mn[$_] }; $order += $his[53]
50..53 | % { $order += $mn[$_] }; $order += $his[58]
54..57 | % { $order += $mn[$_] }; $order += $his[62]; $order += $his[63]
60..65 | % { $order += $mn[$_] }
for ($k = 0; $k -lt $order.Count; $k++) { $p.Slides.FindBySlideID($order[$k]).MoveTo($k + 1) }
while ($p.Slides.Count -gt $order.Count) { $p.Slides.Item($p.Slides.Count).Delete() }

function Swap($slide, $old, $new) {
  foreach ($sh in $slide.Shapes) { if ($sh.HasTextFrame -and $sh.TextFrame.HasText) {
    $tr = $sh.TextFrame.TextRange; if ($tr.Text.Contains($old)) { [void]$tr.Replace($old, $new); return 1 } } }
  throw "없음: $old"
}
$toc = $p.Slides.Item(2)
[void](Swap $toc "의도 분류 ML · DL, 지식 검색, 답 품질" "의도 분류, 지식 검색, 에이전트 평가")
[void](Swap $toc "팀 회고, 추후 확장성, 수익 모델, 결론" "추후 확장성, 수익 모델, 결론")
[void](Swap $toc "단계별 상세, 시스템 아키텍처, 출처" "시스템 아키텍처, 상세 표, 출처")
foreach ($s in $p.Slides) {
  foreach ($pair in @(@("의도 분류 ML · DL, 지식 검색, 답 품질", "의도 분류, 지식 검색, 에이전트 평가"),
                      @("팀 회고, 추후 확장성, 수익 모델, 결론", "추후 확장성, 수익 모델, 결론"),
                      @("단계별 상세, 시스템 아키텍처, 출처", "시스템 아키텍처, 상세 표, 출처"))) {
    if ($s.SlideIndex -gt 2) { try { [void](Swap $s $pair[0] $pair[1]) } catch {} }
  }
}

# 시연 영상
$vs = $p.Slides.Item(21)
$m = $vs.Shapes.AddMediaObject2($Video, $false, $true, 50, 131, 489.5, 350)
$m.Name = "시연 영상"

# 쪽 번호 = 장 순서 (21쪽부터)
for ($k = 21; $k -le $p.Slides.Count; $k++) {
  foreach ($sh in $p.Slides.Item($k).Shapes) {
    if ($sh.HasTextFrame -and $sh.TextFrame.HasText) {
      $t = $sh.TextFrame.TextRange.Text.Trim()
      if ($t -match '^[1-9]\d{0,2}$' -and $sh.Top -gt 489 -and $sh.Height -lt 36) { $sh.TextFrame.TextRange.Text = "$k" }
    }
  }
}
$p.Save()
"slides $($p.Slides.Count)"
$p.Close()
