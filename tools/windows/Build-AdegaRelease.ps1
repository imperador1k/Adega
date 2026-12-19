[CmdletBinding()]
param([switch]$BuildOnly,[switch]$SignOnly,[switch]$VerifyOnly,[switch]$Install,[switch]$DryRun,
      [string]$OutputDirectory="$HOME/Adega-Releases",[string]$Store='C:\ADEGA-Keys\adega-release',
      [string]$AliasName,[string]$Apk,[string]$Serial)
. "$PSScriptRoot/Common.ps1"
if (([int][bool]$BuildOnly+[int][bool]$SignOnly+[int][bool]$VerifyOnly) -gt 1 -or ($Install -and $BuildOnly)) {throw 'Opções incompatíveis'}
Test-AdegaSource
$rev=git -C $Root rev-parse HEAD
Assert-AdegaExit
$dest="$OutputDirectory/$Code-$rev"
$unsigned="$Root/app/build/outputs/apk/release/app-release-unsigned.apk"
$final="$dest/adega-remote-$Code.apk"
Write-Host "ADEGA Remote $Version ($Code) · $rev · Build Tools $($Tools.Name)"
if ($DryRun) {Write-Host "Simulação · $final";return}
Push-Location $Root
try {
    if (!$SignOnly -and !$VerifyOnly) {
        & "$Root/gradlew.bat" --max-workers=2 testDebugUnitTest lintRelease assembleRelease
        Assert-AdegaExit
    } elseif ($Apk) {
        if ($VerifyOnly) {$final=$Apk} else {$unsigned=$Apk}
    }
    if (!$VerifyOnly) {
        $meta=Get-AdegaApk $unsigned
        if ($meta.code -ne $Code -or $meta.name -ne $Version) {throw 'Versão compilada inesperada'}
        if ($BuildOnly) {Get-FileHash $unsigned;return}
        if (!(Test-Path -LiteralPath $Store -PathType Leaf)) {throw 'Keystore local indisponível'}
        if ((Resolve-Path -LiteralPath $Store).Path.StartsWith($Root+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) {throw 'Guarda a keystore fora do projeto'}
        if (!$AliasName) {$AliasName=Read-Host 'Alias de distribuição'}
        if ($AliasName -notmatch '^[\w.-]+$') {throw 'Alias inválido'}
        if (Test-Path $dest) {throw 'Destino existente. Usa outra pasta ou -VerifyOnly.'}
        New-Item -ItemType Directory -Path $dest | Out-Null
        $aligned="$dest/aligned.apk"
        & "$Bt/zipalign.exe" -P 16 4 $unsigned $aligned
        Assert-AdegaExit
        & "$Bt/apksigner.bat" sign --ks $Store --ks-key-alias $AliasName --out $final $aligned
        Assert-AdegaExit
    }
    $meta=Get-AdegaApk $final -Signed
    if ($meta.code -ne $Code -or $meta.name -ne $Version) {throw 'Versão assinada inesperada'}
    & "$Bt/zipalign.exe" -c -P 16 4 $final
    Assert-AdegaExit
    $summary=[ordered]@{commit=$rev;version=$Version;versionCode=$Code;sha256=(Get-FileHash $final).Hash.ToLowerInvariant();sizeBytes=(Get-Item $final).Length;certificate=$Pin;verifiedUtc=[DateTime]::UtcNow.ToString('o')}
    $summary | ConvertTo-Json
    if (!$VerifyOnly) {$summary | ConvertTo-Json | Out-File "$dest/report.json" -NoClobber -Encoding utf8}
    if ($Install) {& "$PSScriptRoot/Install-AdegaAndroid.ps1" -Apk $final -Serial $Serial}
} finally {Pop-Location}
