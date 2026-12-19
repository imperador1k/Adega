param([Parameter(Mandatory)][string]$Folder,[Parameter(Mandatory)][string]$OutputDirectory,
      [Parameter(Mandatory)][string]$Key,[Parameter(Mandatory)][string]$PublicKey,[switch]$DryRun)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../..").Path
$folder=(Resolve-Path $Folder).Path
$manifest=Join-Path $folder 'unsigned.json'
$m=Get-Content $manifest -Raw | ConvertFrom-Json
$approval=(Get-FileHash $manifest).Hash.ToLowerInvariant()
if ($m.channel -notin 'stable','beta') {throw 'Canal de laboratório'}
$m | Select-Object version,channel,sequence,parts,notes,commits,size,sha256 | Format-List
Write-Host "Manifesto $approval"
if ($DryRun) {return}
$key=(Resolve-Path $Key).Path
$PublicKey=(Resolve-Path $PublicKey).Path
$OutputDirectory=[IO.Path]::GetFullPath($OutputDirectory)
foreach ($dir in @($root,$OutputDirectory,$folder)) {
    if ($key.StartsWith($dir,[StringComparison]::OrdinalIgnoreCase)) {throw 'Mantém a chave fora do código e da pasta servida.'}
}
if ((Read-Host 'Confirma o hash do manifesto revisto') -cne $approval) {throw 'Cancelado'}
Push-Location $root
try {
    & python -B -m update.sign $folder $Key $PublicKey $OutputDirectory --channel $m.channel --approve $approval
    if ($LASTEXITCODE -ne 0) {throw 'Publicação recusada'}
    Write-Host 'Canal local preparado. Confirma o acesso HTTPS antes de pedir a instalação.'
} finally {Pop-Location}
