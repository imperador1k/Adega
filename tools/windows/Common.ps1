$ErrorActionPreference='Stop'
$Root=(Resolve-Path "$PSScriptRoot/../..").Path
$Pin=(Get-Content "$PSScriptRoot/distribution-cert.sha256" -Raw).Trim()
if ($Pin -notmatch '^[a-f0-9]{64}$') {throw 'Referência pública inválida'}
function Assert-AdegaExit {
    if ($LASTEXITCODE -ne 0) {throw "Operação recusada (código $LASTEXITCODE)"}
}
function Find-AdegaSdk {
    $dirs=@($env:ANDROID_HOME,$env:ANDROID_SDK_ROOT,"$env:LOCALAPPDATA/Android/Sdk")
    foreach ($dir in $dirs) {
        if ($dir -and (Test-Path "$dir/platform-tools/adb.exe")) {return $dir}
    }
    throw 'Instala Android SDK Platform Tools ou define ANDROID_HOME.'
}
$Sdk=Find-AdegaSdk
$Adb="$Sdk/platform-tools/adb.exe"
$Tools=Get-ChildItem "$Sdk/build-tools" -Directory | Where-Object {
    $_.Name -match '^\d+\.\d+\.\d+$' -and [version]$_.Name -ge [version]'35.0.0' -and
    (Test-Path "$($_.FullName)/apksigner.bat") -and (Test-Path "$($_.FullName)/zipalign.exe") -and (Test-Path "$($_.FullName)/aapt2.exe")
} | Sort-Object @{Expression={ [version]$_.Name };Descending=$true} | Select-Object -First 1
if (!$Tools) {throw 'Instala Build Tools 36.0.0 ou posteriores compatíveis.'}
$Bt=$Tools.FullName
if (!$env:JAVA_HOME -and (Test-Path "$env:ProgramFiles/Android/Android Studio/jbr/bin/java.exe")) {
    $env:JAVA_HOME="$env:ProgramFiles/Android/Android Studio/jbr"
}
$Java=if ($env:JAVA_HOME) {"$env:JAVA_HOME/bin/java.exe"} else {(Get-Command java).Source}
if (!(Test-Path $Java)) {throw 'JDK indisponível'}
$Build=Get-Content "$Root/app/build.gradle.kts" -Raw
$Code=[int]([regex]::Match($Build,'versionCode\s*=\s*(\d+)').Groups[1].Value)
$Version=[regex]::Match($Build,'versionName\s*=\s*"([\w.-]+)"').Groups[1].Value
if ($Code -lt 11 -or !$Version) {throw 'Versão inválida'}
function Get-AdegaApk([string]$File,[switch]$Signed) {
    $meta=& "$Bt/aapt2.exe" dump badging $File
    Assert-AdegaExit
    if (($meta -match 'application-debuggable| split=') -or !($meta[0] -match "^package: name='pt\.adega\.mobile' versionCode='(\d+)' versionName='([^']+)'")) {throw 'APK inválido'}
    $id=[int]$Matches[1]
    $label=$Matches[2]
    if ($Signed) {
        $report=& "$Bt/apksigner.bat" verify --verbose --print-certs $File
        Assert-AdegaExit
        $digests=@($report | ForEach-Object {
            if ($_ -match '^(?:V[23](?:\.\d+)? Signer:|Signer #\d+) certificate SHA-256 digest: ([0-9a-f]{64})$') {$Matches[1]}
        } | Sort-Object -Unique)
        if (!($report -match '^Number of signers: 1$') -or $digests.Count -ne 1 -or $digests[0] -ne $Pin -or !($report -match '^Verified using v[23].*: true$')) {throw 'Assinatura recusada'}
    }
    return @{code=$id;name=$label}
}
function Test-AdegaSource {
    if ((Get-FileHash "$Root/gradle/wrapper/gradle-wrapper.jar").Hash -ne '76805e32c009c0cf0dd5d206bddc9fb22ea42e84db904b764f3047de095493f3') {throw 'Wrapper alterado. Verifica a origem.'}
    $dirty=git -C $Root status --porcelain
    Assert-AdegaExit
    if ($dirty) {throw 'Guarda as alterações locais num commit antes de preparar a distribuição.'}
}
