[CmdletBinding()]
param([string]$Command='menu',[string]$Target,[string]$Parts='os,core,engine,content,web',
      [long]$Sequence,[string]$Version,[string]$Notes,[string]$Acer,[string]$Serial,[switch]$DryRun)
if ($PSVersionTable.PSVersion -lt [version]'7.4') {throw 'Instala PowerShell 7.4 ou posterior com winget install Microsoft.PowerShell e abre pwsh.'}
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$app=if(Test-Path "$PSScriptRoot/tools/windows/Common.ps1"){$PSScriptRoot}else{"$PSScriptRoot/Adega"}
$parent=Split-Path $app
$os="$parent/ADEGA-OS"
$site="$parent/Adega-Website"
$tools="$app/tools/windows"
$out="$HOME/Adega-Releases"
$pub='C:\ADEGA-Keys\system10.pub'
$pin='bed5289ed3d4c1d19d022733b8078c82eee99433d13a1de4decf2ff22dba3c58'
$branch='feature/adega-rc9-1-distribution'
function Confirm-Adega([string]$phrase){
    if((Read-Host "Escreve $phrase para confirmar") -cne $phrase){throw 'Cancelado'}
}
function Test-AdegaTree($dir){
    if(git -C $dir status --porcelain){throw "Alterações pendentes em $dir"}
}
if($Command -eq 'menu'){
    $actions=@('sair','doctor','status','sync','test','build android','sign','install-android','build system','release beta','release stable','publish','audit','rollback','clean','migrate-rc91','verify')
    Write-Host 'ADEGA MANAGER'
    for($i=0;$i -lt $actions.Length;$i++){Write-Host "$i · $($actions[$i])"}
    $choice=Read-Host 'Opção'
    if($choice -notmatch '^([0-9]|1[0-6])$'){throw 'Opção inválida'}
    if($choice -eq '0'){return}
    $Command,$Target=$actions[[int]$choice].Split(' ')
}
if($DryRun -and $Command -notin 'audit','status','doctor'){
    Write-Host "Simulação sem alterações · $Command $Target · $Parts · $Sequence · $site"
    return
}
$oldPath=$env:PATH
Push-Location $app
try{
    if(!(Get-Command openssl -ErrorAction SilentlyContinue)){
        $bin=Split-Path (Split-Path (Get-Command git).Source)
        $env:PATH="$bin/usr/bin;$env:PATH"
    }
    switch($Command){
        {$_ -in 'status','audit','sync'} {
            foreach($dir in @($app,$os,$site)){
                Write-Host $dir
                git -C $dir status -sb
                git -C $dir log -1 --oneline
                if($Command -eq 'audit'){
                    git -C $dir branch -vv
                    git -C $dir stash list
                    git -C $dir log --branches --not --remotes --oneline
                    git -C $dir status --short --ignored=matching
                }
                if($Command -eq 'sync'){
                    Test-AdegaTree $dir
                    if((git -C $dir branch --show-current) -ne $branch){throw 'Seleciona a branch RC9.1 primeiro'}
                    git -C $dir fetch origin
                    git -C $dir merge --ff-only "origin/$branch"
                }
            }
            if($Command -eq 'audit'){Get-ChildItem (Split-Path $parent) -Directory -Filter 'ADEGA*' | Select-Object FullName}
            break
        }
        doctor {
            Get-Command git,python,openssl,node,npm,ssh,scp
            python -c "import sys; assert sys.version_info >= (3,11)"
            openssl version
            & "$tools/Adega.ps1" doctor
            if($env:JAVA_HOME){Get-Item "$env:JAVA_HOME/bin/keytool.exe"}else{Get-Command keytool}
            if((Get-FileHash $pub).Hash -ne $pin){throw 'Chave pública incorreta'}
            break
        }
        test {
            & "$tools/Adega.ps1" test
            Set-Location $site
            python -B -m unittest discover -s scripts
            npm ci
            npm run build
            node scripts/audit-dist.mjs
            break
        }
        sign {& "$tools/Build-AdegaRelease.ps1" -SignOnly -AliasName adega-release;break}
        install-android {& "$tools/Install-AdegaAndroid.ps1" -Serial $Serial;break}
        {$_ -in 'build','release'} {
            if($Target -eq 'android'){& "$tools/Build-AdegaRelease.ps1" -BuildOnly;break}
            if($Target -notin 'beta','stable','system'){throw 'Indica android, system, beta ou stable'}
            if(!$Sequence){$Sequence=[long](Read-Host 'Sequência global nova')}
            if(!$Version){$Version=Read-Host 'Versão'}
            if(!$Notes){$Notes=Read-Host 'Novidades'}
            if($Sequence -lt 1 -or !$Notes.Trim()){throw 'Revê a sequência e as novidades'}
            $channel=if($Target -eq 'system'){'development'}else{$Target}
            $folder="$out/$channel-$Sequence"
            python -B -m update.bundle $os $site $folder --parts $Parts --version $Version --sequence $Sequence --notes $Notes --channel $channel
            if($channel -eq 'development'){break}
            if((Get-FileHash $pub).Hash -ne $pin){throw 'Chave pública inesperada'}
            & "$tools/Publish-AdegaSystem.ps1" -Folder $folder -OutputDirectory "$site/public/updates" -Key 'C:\ADEGA-Keys\system10.pem' -PublicKey $pub
            if(!(Test-Path "$site/release-public.pem")){Copy-Item $pub "$site/release-public.pem"}
            python -B "$site/scripts/feed.py" --base HEAD
            break
        }
        android-feed {
            . "$tools/Common.ps1"
            $env:PATH="$Bt;$env:PATH"
            $rev=git rev-parse HEAD
            $apk="$out/$Code-$rev/adega-remote-$Code.apk"
            $file="$app/docs/releases/notes/$Code.txt"
            python -B "$site/scripts/channel.py" $Target $apk $file
            $hash=Read-Host 'SHA-256 aprovado'
            python -B "$site/scripts/channel.py" $Target $apk $file --approve $hash
            break
        }
        {$_ -in 'publish','verify'} {
            . "$tools/Common.ps1"
            $env:PATH="$Bt;$env:PATH"
            Set-Location $site
            if($Command -eq 'verify'){
                python -B scripts/verify_release.py --live
                python -B scripts/feed.py --live
                break
            }
            if((git branch --show-current) -ne 'fix/system10-rotation'){throw 'Publicação de revisão apenas na branch fix/system10-rotation'}
            if(git diff --cached --name-only){throw 'Existem alterações já preparadas'}
            python -B scripts/feed.py --base HEAD
            python -B scripts/verify_release.py
            npm ci
            npm run build
            node scripts/audit-dist.mjs
            $paths=@('public/version.json','public/beta/version.json','last-version-code.txt','src/history.json')
            foreach($f in @('release-public.pem','public/updates')){if(Test-Path $f){$paths+=$f}}
            foreach($f in @('public/version.json','public/beta/version.json')){
                $m=Get-Content $f -Raw|ConvertFrom-Json
                if($m.available){$paths+=$m.path.Insert(0,'public')}
            }
            git add -f -- @paths
            git diff --cached --stat
            Confirm-Adega 'REVER'
            git commit -m 'Prepare approved distribution for review'
            python -B scripts/verify_release.py --base HEAD~1
            git push origin "HEAD:refs/heads/fix/system10-rotation"
            Write-Host 'Candidato enviado para revisão. Produção separada.'
            break
        }
        {$_ -in 'migrate-rc91','rollback'} {
            Test-AdegaTree $app
            if(!$Acer){$Acer=Read-Host 'Endereço do Acer'}
            if($Acer -notmatch '^[a-zA-Z0-9][a-zA-Z0-9.-]*$'){throw 'Endereço inválido'}
            $dest="imperador1k@$Acer"
            $tmp=Join-Path ([IO.Path]::GetTempPath()) ("adega-"+[guid]::NewGuid()+'.py')
            python -B tools/migrate91.py $tmp
            $digest=(Get-FileHash $tmp).Hash.ToLowerInvariant()
            $name="adega-$digest.py"
            scp $tmp "${dest}:$name"
            $prefix="echo '$digest  $name' | sha256sum -c - && python -I -B $name"
            ssh $dest "$prefix check"
            $action=if($Command -eq 'rollback'){'rollback'}else{'install'}
            Confirm-Adega $action
            ssh $dest "$prefix $action"
            if($action -eq 'install'){ssh $dest "$prefix verify"}
            break
        }
        clean {
            $files=Get-ChildItem ([IO.Path]::GetTempPath()) -File -Filter 'adega-*.py' | Where-Object Name -Match '^adega-[a-f0-9-]{36}\.py$'
            $files|Select-Object FullName
            if($files){Confirm-Adega 'LIMPAR';$files|Remove-Item -Confirm}
            break
        }
        default {throw 'Comando desconhecido. Usa .\Adega.ps1 menu'}
    }
}finally{Pop-Location;$env:PATH=$oldPath}
