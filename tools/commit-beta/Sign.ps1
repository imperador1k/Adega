#requires -Version 7.4
param([ValidateSet("android","os")][string]$Kind,[string]$Source,[string]$Destination)
$ErrorActionPreference='Stop'
if (!$IsWindows) {throw 'Assinatura apenas no Windows do proprietário'}
$config=Get-Content "$PSScriptRoot/config.json" -Raw | ConvertFrom-Json
$start=[Diagnostics.ProcessStartInfo]::new()
$start.UseShellExecute=$false
$start.RedirectStandardInput=$true
$start.StandardInputEncoding=[Text.UTF8Encoding]::new($false)
$keys=$config.keys
if ($Kind -eq 'os') {
    $start.FileName=$config.openssl
    $params=@('pkeyutl','-sign','-inkey',"$keys/system10.pem",'-passin','stdin','-rawin','-in',$Source,'-out',$Destination)
} else {
    $start.FileName=$config.java
    $params=@('-jar',"$($config.buildTools)/lib/apksigner.jar",'sign','--ks',"$keys/adega-release",'--ks-key-alias','adega-release','--ks-pass','stdin','--key-pass','stdin','--out',$Destination,$Source)
}
foreach($item in $params){$start.ArgumentList.Add($item)}
$proc=[Diagnostics.Process]::Start($start)
try {
    # Git for Windows OpenSSL may treat CR in CRLF as part of the phrase.
    $proc.StandardInput.NewLine = "`n"
    foreach ($id in $(if ($Kind -eq 'os') {'os'} else {'android';'androidKey'})) {
        $secret=Get-Content "$PSScriptRoot/$id.dpapi" -Raw | ConvertTo-SecureString
        try {
            $cred=[PSCredential]::new('local',$secret)
            $proc.StandardInput.WriteLine($cred.GetNetworkCredential().Password)
        } finally { $secret.Dispose() }
    }
    $proc.StandardInput.Close()
    $proc.WaitForExit()
    if ($proc.ExitCode -ne 0) { throw 'Assinatura recusada. Verifica as credenciais locais.' }
} finally { $proc.Dispose() }
