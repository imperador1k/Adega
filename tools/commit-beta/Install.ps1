#requires -Version 7.4
param([switch]$EnableBeta,[switch]$Disable,[switch]$SeparateKeyPassword,[switch]$ReuseCredentials)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if (!$IsWindows) {throw 'Requer Windows e DPAPI'}
$homeDir=Join-Path $env:LOCALAPPDATA ADEGA-Beta
$parent=(Resolve-Path "$PSScriptRoot/../../..").Path
$repos=@('Adega','ADEGA-OS')
$branch='beta/sofa'
if($Disable){
    if(Test-Path "$homeDir/enabled"){Remove-Item -LiteralPath "$homeDir/enabled"}
    foreach($repo in $repos){
        $hook="$parent/$repo/.git/hooks/post-commit"
        if((Test-Path $hook) -and ((Get-Content $hook -Raw) -match '# ADEGA-Beta-v1')){
            Remove-Item -LiteralPath $hook
        }
    }
    Write-Host 'Novas publicações desligadas. Os trabalhos iniciados podem terminar.'
    return
}
if(!$EnableBeta){throw 'Usa -EnableBeta para autorizar publicação automática apenas na Beta.'}
foreach($repo in $repos){
    $path="$parent/$repo"
    if(git -C $path status --porcelain){throw "Alterações por guardar em $repo"}
    if((git -C $path remote get-url origin) -notmatch "^https://github\.com/imperador1k/$repo(\.git)?$"){throw "Origem inesperada em $repo"}
    if((git -C $path config --list) -match '^core\.hookspath='){throw 'Já há hooks personalizados.'}
    if ((git -C $path branch --list --format='%(refname:short)' $branch) -and (git -C $path branch --show-current) -ne $branch) {
        throw "Já existe $branch em $repo. Revê e seleciona essa branch primeiro."
    }
    if(Test-Path "$path/.git/hooks/post-commit"){throw "Hook existente em $repo. Revê antes de instalar."}
}
. "$parent/Adega/tools/windows/Common.ps1"
$keys='C:\ADEGA-Keys'
$env:PATH="$Bt;C:\Program Files\Git\usr\bin;$env:PATH"
$openssl=(Get-Command openssl.exe).Source
$python=(Get-Command python.exe).Source
$null=Get-Command gh.exe,npm.cmd,git.exe,pwsh.exe
gh auth status --hostname github.com
if ((python.exe -c 'import sys; print(int(sys.version_info >= (3,11)))') -ne '1') { throw 'É necessário Python 3.11 ou posterior' }
if (!(Get-Command node.exe)) {throw 'Instala Node.js 24'}
if ((node.exe -p 'parseInt(process.versions.node)') -ne '24') { Write-Warning 'Recomenda-se Node.js 24 para o Website.' }
foreach ($repo in @('Adega','ADEGA-OS','Adega-Website')) {
    if ((gh api "repos/imperador1k/$repo" --jq '.permissions.push') -ne 'true') {throw "Sem permissão para $repo"}
}
if((git -C "$parent/ADEGA-OS" rev-parse HEAD:adega_ui/console.py).Length -lt 40){throw 'Falta a integração PS2'}
$null=git -C "$parent/Adega" config user.name
$null=git -C "$parent/Adega" config user.email
if((Get-FileHash "$keys/system10.pub").Hash -ne 'bed5289ed3d4c1d19d022733b8078c82eee99433d13a1de4decf2ff22dba3c58'){throw 'Chave pública incorreta'}
foreach($file in @("$keys/system10.pem","$keys/adega-release","$Bt/lib/apksigner.jar")){if(!(Test-Path $file)){throw "Falta $file"}}
New-Item $homeDir -ItemType Directory -Force | Out-Null
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
icacls.exe $homeDir /inheritance:r /grant:r "*${sid}:(OI)(CI)F" | Out-Null
$env:JAVA_HOME=Split-Path (Split-Path $Java)
$env:ANDROID_HOME=$Sdk
$env:PATH="$env:JAVA_HOME\bin;$env:PATH"
$config=@{state=$homeDir;root=$parent;auto=$true;manager=(git -C "$parent/Adega" rev-parse HEAD);keys=$keys;path=$env:PATH;java=$Java;openssl=$openssl;buildTools=$Bt;sdk=@{JAVA_HOME=$env:JAVA_HOME;ANDROID_HOME=$Sdk}}
$config | ConvertTo-Json | Set-Content "$homeDir/config.json" -Encoding utf8NoBOM
Copy-Item "$PSScriptRoot/beta.py","$PSScriptRoot/Sign.ps1" $homeDir
New-Item "$homeDir/update" -ItemType Directory -Force | Out-Null
Copy-Item "$parent/Adega/update/bundle.py","$parent/Adega/update/__init__.py" "$homeDir/update"
function Save-AdegaSecret($id,$message){
    $secret=Read-Host $message -AsSecureString
    if(!$secret.Length){throw 'Palavra-passe vazia'}
    $secret | ConvertFrom-SecureString | Set-Content "$homeDir/$id.dpapi" -NoNewline
    $secret.Dispose()
}
if ($ReuseCredentials) {
    foreach ($id in 'os','android','androidKey') {
        if (!(Test-Path "$homeDir/$id.dpapi" -PathType Leaf)) { throw 'Faltam credenciais locais. Repete sem -ReuseCredentials.' }
    }
} else {
    Save-AdegaSecret os 'Frase da system10.pem'
    Save-AdegaSecret android 'Palavra-passe do keystore Android'
    if($SeparateKeyPassword){Save-AdegaSecret androidKey 'Palavra-passe do alias Android'}
    else {Copy-Item "$homeDir/android.dpapi" "$homeDir/androidKey.dpapi"}
}
& "$homeDir/Sign.ps1" os "$keys/system10.pub" "$homeDir/probe.sig"
& $openssl pkeyutl -verify -pubin -inkey "$keys/system10.pub" -rawin -in "$keys/system10.pub" -sigfile "$homeDir/probe.sig"
foreach($repo in $repos){
    $path="$parent/$repo"
    if((git -C $path branch --show-current) -ne $branch){
        git -C $path switch -c $branch
    }
}
foreach($repo in $repos){
    $file="$parent/$repo/.git/hooks/post-commit"
    New-Item -ItemType Directory -Force (Split-Path $file) | Out-Null
    $py=$python.Replace('\','/')
    $worker=$homeDir.Replace('\','/')
    if("$py$worker".Contains("'")){throw 'Caminho com apóstrofo'}
    $body="#!/bin/sh`n# ADEGA-Beta-v1`nexec '$py' -IB '$worker/beta.py' enqueue $repo`n"
    [IO.File]::WriteAllText($file,$body,[Text.UTF8Encoding]::new($false))
}
New-Item "$homeDir/enabled" -ItemType File -Force | Out-Null
Write-Host "Beta ativa em $branch. Registos em $homeDir"
