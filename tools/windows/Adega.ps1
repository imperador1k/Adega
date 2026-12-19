param([ValidateSet('doctor','test','build','sign','install','release','status')]$Command='doctor',[switch]$DryRun,[string]$Serial)
. "$PSScriptRoot/Common.ps1"
switch ($Command) {
    doctor {
        git -C $Root status -sb
        Assert-AdegaExit
        & $Java -version
        Assert-AdegaExit
        Write-Host "SDK $Sdk · ADB $Adb · Build Tools $Bt · versão $Version ($Code)"
        Write-Host "Keystore presente · $(Test-Path 'C:\ADEGA-Keys\adega-release')"
        Test-AdegaSource
    }
    status {git -C $Root status -sb; Assert-AdegaExit; & $Adb devices; Assert-AdegaExit}
    test {& "$Root/gradlew.bat" -p $Root testDebugUnitTest lintDebug; Assert-AdegaExit}
    build {& "$PSScriptRoot/Build-AdegaRelease.ps1" -BuildOnly -DryRun:$DryRun}
    sign {& "$PSScriptRoot/Build-AdegaRelease.ps1" -SignOnly -DryRun:$DryRun}
    install {& "$PSScriptRoot/Install-AdegaAndroid.ps1" -Serial $Serial -DryRun:$DryRun}
    release {
        & "$PSScriptRoot/Build-AdegaRelease.ps1" -VerifyOnly -DryRun:$DryRun
        Write-Host 'Revê o hash, as notas e os testes físicos. Nenhum ficheiro foi enviado.'
    }
}
