#requires -Version 7.4
param([Parameter(Mandatory)][string]$Acer,[switch]$Automatic)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if ($Acer -notmatch '^[a-zA-Z0-9][a-zA-Z0-9.-]*$') { throw 'Usa o IP ou o nome do Acer.' }
$sha='e400bb2792a28d972530051be2205cdbe512b240a8dd843e6647fac612aabf53'
$script=Get-Content "$PSScriptRoot/../rotate10.py" -Raw -Encoding utf8
$bytes=[Text.Encoding]::UTF8.GetBytes($script.Replace("`r`n","`n"))
if ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)) -ne $sha){throw 'Script de rotação divergente'}
$payload=[Convert]::ToBase64String($bytes)
$cmd=@'
set -eu
umask 077
file=$(mktemp)
trap 'rm -f "$file"' EXIT
printf '%s' '__SCRIPT__' | base64 -d > "$file"
echo "__HASH__  $file" | sha256sum -c -
systemctl --user is-active --quiet adega-update.socket
test "$(systemctl --user show -p LoadState --value adega-update.timer)" = loaded
test "$(systemctl --user show -p LoadState --value adega-update-check.service)" = loaded
if [ "$(python -IB "$file" check)" != "bed5289ed3d4c1d19d022733b8078c82eee99433d13a1de4decf2ff22dba3c58" ]; then
    python -IB "$file" install
fi
test "$(python -IB "$file" check)" = "bed5289ed3d4c1d19d022733b8078c82eee99433d13a1de4decf2ff22dba3c58"
__AUTO__
systemctl --user enable --now adega-update.timer
systemctl --user is-active adega-update.timer
systemctl --user list-timers adega-update.timer --no-pager
'@
$autoCommand=''
if ($Automatic) {
    $data=[Convert]::ToBase64String([IO.File]::ReadAllBytes("$PSScriptRoot/acer_status.py"))
    $autoCommand="printf '%s' '$data' | base64 -d | python -IB -"
}
$cmd=$cmd.Replace('__AUTO__',$autoCommand).Replace('__SCRIPT__',$payload).Replace('__HASH__',$sha).Replace("`r",'')
# Avoid the Windows SSH command-line length limit. Password input uses the TTY.
($cmd + "`n# end") | ssh "imperador1k@$Acer" 'bash -s'
