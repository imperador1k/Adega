param([string]$Apk,[string]$Serial,[switch]$DryRun,[string]$OutputDirectory="$HOME/Adega-Releases")
. "$PSScriptRoot/Common.ps1"
if (!$Apk) {
    $rev=git -C $Root rev-parse HEAD
    Assert-AdegaExit
    $Apk="$OutputDirectory/$Code-$rev/adega-remote-$Code.apk"
}
$target=Get-AdegaApk $Apk -Signed
if ($target.code -ne $Code -or $target.name -ne $Version) {throw 'APK de outra versão'}
$devices=@(& $Adb devices)
Assert-AdegaExit
$rows=@($devices | Where-Object {$_ -match '^\S+\s+(device|unauthorized|offline)\s*$'})
if ($rows -match 'unauthorized') {Write-Warning 'Desbloqueia o telemóvel e confirma a autorização USB.'}
if (!$Serial -and $rows.Count -eq 1) {$Serial=($rows[0] -split '\s+')[0]}
if (!$Serial -or !($rows -match ('^'+[regex]::Escape($Serial)+'\s+device\s*$'))) {throw 'Seleciona um único dispositivo autorizado com -Serial.'}
$packages=& $Adb -s $Serial shell pm list packages pt.adega.mobile
Assert-AdegaExit
if ($packages -contains 'package:pt.adega.mobile') {
    $paths=@(& $Adb -s $Serial shell pm path pt.adega.mobile)
    Assert-AdegaExit
    if ($paths[0] -notmatch '^package:(/[^\s]+/base\.apk)$') {throw 'Não foi possível verificar a versão instalada'}
    $remote=$Matches[1]
    $tmp=[IO.Path]::GetTempFileName()
    try {
        & $Adb -s $Serial pull $remote $tmp
        Assert-AdegaExit
        $old=Get-AdegaApk $tmp -Signed
        if ($old.code -ge $target.code) {throw 'Recusada instalação repetida ou inferior.'}
    } finally {[IO.File]::Delete($tmp)}
}
Write-Host "Dispositivo $Serial · versão $Version · manter dados"
if ($DryRun) {return}
if ((Read-Host 'Escreve INSTALAR para continuar') -cne 'INSTALAR') {throw 'Cancelado'}
& $Adb -s $Serial install -r $Apk
Assert-AdegaExit
$info=& $Adb -s $Serial shell dumpsys package pt.adega.mobile
Assert-AdegaExit
if (!($info -match "versionCode=$Code\b")) {throw 'Confirma a versão no dispositivo'}
