<#
  무료 웹폰트(SIL OFL) 확인·설치 (Windows, 현재 사용자 전용, 관리자 권한 불필요)
  확인만:  & .\install_fonts.ps1 -Family NanumGothic
  설치:    & .\install_fonts.ps1 -Family NanumGothic -Install
  -Install 없이 실행하면 글꼴을 내려받거나 설정을 바꾸지 않는다(크기 확인용 요청만 보낸다).
#>
param(
  [ValidateSet('NotoSansKR','NotoSerifKR','NanumGothic','NanumMyeongjo','IBMPlexSansKR','GothicA1','GowunDodum','GowunBatang')]
  [string[]]$Family = @('NotoSansKR'),
  [switch]$Install
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
$base = 'https://raw.githubusercontent.com/google/fonts/main/ofl'
$catalog = @{
  NotoSansKR    = @{ Name='Noto Sans KR';     Dir='notosanskr';    Files=@('NotoSansKR[wght].ttf') }
  NotoSerifKR   = @{ Name='Noto Serif KR';    Dir='notoserifkr';   Files=@('NotoSerifKR[wght].ttf') }
  NanumGothic   = @{ Name='Nanum Gothic';     Dir='nanumgothic';   Files=@('NanumGothic-Regular.ttf','NanumGothic-Bold.ttf') }
  NanumMyeongjo = @{ Name='Nanum Myeongjo';   Dir='nanummyeongjo'; Files=@('NanumMyeongjo-Regular.ttf','NanumMyeongjo-Bold.ttf') }
  IBMPlexSansKR = @{ Name='IBM Plex Sans KR'; Dir='ibmplexsanskr'; Files=@('IBMPlexSansKR-Regular.ttf','IBMPlexSansKR-Bold.ttf') }
  GothicA1      = @{ Name='Gothic A1';        Dir='gothica1';      Files=@('GothicA1-Regular.ttf','GothicA1-Bold.ttf') }
  GowunDodum    = @{ Name='Gowun Dodum';      Dir='gowundodum';    Files=@('GowunDodum-Regular.ttf') }
  GowunBatang   = @{ Name='Gowun Batang';     Dir='gowunbatang';   Files=@('GowunBatang-Regular.ttf','GowunBatang-Bold.ttf') }
}
Add-Type -AssemblyName System.Drawing
# 공백을 무시하고 비교한다(Nanum Gothic / NanumGothic). 한글 Windows의 한글 글꼴명 대비 영문 이름(1033)도 본다.
function Get-FontKey([string]$Name) { ($Name -replace '\s', '').ToLowerInvariant() }
function Get-InstalledName([string]$Name) {
  $want = Get-FontKey $Name
  foreach ($f in (New-Object System.Drawing.Text.InstalledFontCollection).Families) {
    if ((Get-FontKey $f.Name) -eq $want -or (Get-FontKey $f.GetName(1033)) -eq $want) { return $f.Name }
  }
  return $null
}
function Get-FontUrl($f, $file) { "$base/$($f.Dir)/" + [Uri]::EscapeDataString($file) }

$failed = $false
foreach ($key in $Family) {
  $f = $catalog[$key]
  $installed = Get-InstalledName $f.Name
  if ($installed) { "[설치됨] $($f.Name)  (PPTX에 쓸 이름: $installed)"; continue }
  "[없음]   $($f.Name)"
  $tmp = $null
  try {
    foreach ($file in $f.Files) {
      $r = Invoke-WebRequest -Uri (Get-FontUrl $f $file) -Method Head -UseBasicParsing
      $mb = [math]::Round([double](@($r.Headers['Content-Length'])[0]) / 1MB, 1)
      "         $file  ${mb}MB  $(Get-FontUrl $f $file)"
    }
    if (-not $Install) { continue }
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ('font_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $tmp | Out-Null
    $ready = @()
    foreach ($file in $f.Files) {
      $local = Join-Path $tmp ($file -replace '[\[\]]', '_')
      Invoke-WebRequest -Uri (Get-FontUrl $f $file) -OutFile $local -UseBasicParsing
      $sig = [BitConverter]::ToString([IO.File]::ReadAllBytes($local)[0..3])
      if ($sig -notin '00-01-00-00', '4F-54-54-4F') { throw "글꼴 파일이 아닙니다: $file ($sig)" }
      $pfc = New-Object System.Drawing.Text.PrivateFontCollection
      try {
        $pfc.AddFontFile($local)
        $names = @($pfc.Families | ForEach-Object { $_.GetName(1033) })
      } finally { $pfc.Dispose() }
      $want = Get-FontKey $f.Name
      if (-not ($names | Where-Object { (Get-FontKey $_).StartsWith($want) })) { throw "글꼴 이름이 다릅니다: $file ($($names -join ', '))" }
      $ready += $local
    }
    # 모든 파일을 확인한 뒤에만 설치한다
    $dest = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts'
    $reg = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts'
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    if (-not (Test-Path $reg)) { New-Item -Path $reg -Force | Out-Null }
    foreach ($local in $ready) {
      $leaf = Split-Path $local -Leaf
      $target = Join-Path $dest $leaf
      if (Test-Path -LiteralPath $target) { "[건너뜀] 같은 이름의 파일이 있음: $target"; continue }
      Copy-Item -LiteralPath $local -Destination $target
      $regName = '{0} (TrueType)' -f [IO.Path]::GetFileNameWithoutExtension($leaf)
      New-ItemProperty -Path $reg -Name $regName -Value $target -PropertyType String -Force | Out-Null
      "[설치]   $target"
    }
    '         PowerPoint와 브라우저를 다시 열면 적용됩니다. 보이지 않으면 로그아웃 후 다시 로그인하세요.'
  } catch {
    $failed = $true
    "[실패]   $($f.Name): $($_.Exception.Message)"
  } finally {
    if ($tmp -and (Test-Path -LiteralPath $tmp)) { try { Remove-Item -LiteralPath $tmp -Recurse -Force -Confirm:$false } catch {} }
  }
}
if ($failed) { exit 1 }
