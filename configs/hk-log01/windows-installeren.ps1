# Zet Fluent Bit op een Windows-server, zodat de Windows-logboeken naar hk-log01 gaan.
# Draaien in PowerShell als administrator:
#   irm https://raw.githubusercontent.com/yourib38/Netfaro/main/configs/hk-log01/windows-installeren.ps1 | iex
# Opnieuw draaien is veilig (werkt ook om bij te werken).
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = 'SilentlyContinue'

$versie = '5.2.1'
$sha256 = '0211206273e96f14d5022baa04f6a4d10f695bfb5539393468c1d01592d6a0ca'
$map    = 'C:\Program Files\fluent-bit'
$data   = 'C:\ProgramData\fluent-bit'
$conf   = 'https://raw.githubusercontent.com/yourib38/Netfaro/main/configs/hk-log01/fluent-bit.conf'

$zip = Join-Path $env:TEMP "fluent-bit-$versie-win64.zip"
Invoke-WebRequest -UseBasicParsing "https://packages.fluentbit.io/windows/fluent-bit-$versie-win64.zip" -OutFile $zip
$hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
if ($hash -ne $sha256) { throw "Download klopt niet (SHA256 $hash). Niets geinstalleerd." }

if (Get-Service fluent-bit -ErrorAction SilentlyContinue) { Stop-Service fluent-bit -ErrorAction SilentlyContinue }
$uit = Join-Path $env:TEMP 'fluent-bit-uitgepakt'
Remove-Item $uit -Recurse -Force -ErrorAction SilentlyContinue
Expand-Archive $zip $uit -Force
$exe = Get-ChildItem $uit -Recurse -Filter fluent-bit.exe | Select-Object -First 1
New-Item -ItemType Directory -Force $map, $data | Out-Null
Copy-Item (Join-Path $exe.Directory.Parent.FullName '*') $map -Recurse -Force
Invoke-WebRequest -UseBasicParsing $conf -OutFile (Join-Path $map 'conf\logserver.conf')

if (-not (Get-Service fluent-bit -ErrorAction SilentlyContinue)) {
  New-Service -Name fluent-bit -DisplayName 'Fluent Bit (logs naar hk-log01)' -StartupType Automatic `
    -BinaryPathName "`"$map\bin\fluent-bit.exe`" -c `"$map\conf\logserver.conf`"" | Out-Null
  sc.exe failure fluent-bit reset= 86400 actions= restart/60000/restart/60000/restart/60000 | Out-Null
}
Start-Service fluent-bit
Start-Sleep 3
Remove-Item $zip, $uit -Recurse -Force -ErrorAction SilentlyContinue
"$env:COMPUTERNAME : fluent-bit $((Get-Service fluent-bit).Status)"
