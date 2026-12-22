#requires -Version 7.4
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$site=(Resolve-Path "$PSScriptRoot/../../../Adega-Website").Path
$folder="$HOME/Adega-Releases/beta-2"
$pub='C:\ADEGA-Keys\system10.pub'
$zip='6cbca41cf9ae7d8f2c4acdddb7a886ba3f6e3c6224cdc17ee015c528532b9503'
$pin='bed5289ed3d4c1d19d022733b8078c82eee99433d13a1de4decf2ff22dba3c58'
if ((git -C $site branch --show-current) -ne 'fix/system10-rotation') {throw 'Confirma a branch do site.'}
foreach ($p in @($pub,"$site/release-public.pem")) {
    if ((Get-FileHash $p).Hash -ne $pin) {throw 'Chave pública divergente.'}
}
if ((Get-FileHash "$folder/unsigned.json").Hash -ne '0e898faf38c9ec529f2c92eecd9aa3009e88a8935b2d2bd33007ee7b48db3a0e' -or
    (Get-FileHash "$folder/$zip.zip").Hash -ne $zip) {throw 'O candidato RC10 mudou.'}
$old=$env:PATH
Push-Location $site
try {
    if (!(Get-Command openssl.exe -ErrorAction SilentlyContinue)) {
        $env:PATH="C:\Program Files\Git\usr\bin;$old"
    }
    openssl version
    python -B scripts/feed.py --base HEAD
    & "$PSScriptRoot/Publish-AdegaSystem.ps1" -Folder $folder -Key 'C:\ADEGA-Keys\system10.pem' -PublicKey $pub -OutputDirectory "$site/public/updates"
    python -B scripts/feed.py --base HEAD
} finally {
    $env:PATH=$old
    Pop-Location
}
