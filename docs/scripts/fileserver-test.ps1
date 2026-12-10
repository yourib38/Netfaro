# fileserver-test.ps1 - test de rechten op de fileserver met de testaccounts
# Versie 1 (10-12-2026)
#
# Draaien op hk-fs01, ingelogd als Administrator@intern.kernvers.nl,
# in PowerShell met Run as administrator, NA fileserver.ps1:
#   powershell -ExecutionPolicy Bypass -File C:\fileserver-test.ps1
#
# Het script start voor elk testaccount een onzichtbaar venster als dat account.
# Daarin kijkt het welke mappen het account ziet en waar het mag schrijven.
# Dat vergelijkt het met wat de bedoeling is (FR13, FR14, FR18, FR38).
# Daarna ruimt het de testbestanden op. Het venster blijft open.
# Alles wat je ziet, staat ook in C:\fileserver-test-log.txt.

$ErrorActionPreference = "Stop"

$versie     = "1 (10-12-2026)"
$logbestand = "C:\fileserver-test-log.txt"
$share      = "\\hk-fs01\Kernvers"
$schijf     = "Z"
$hoofdmap   = "$($schijf):\Kernvers"
$werkmap    = "C:\fileserver-test"

# Wat elk account moet zien en waar het mag schrijven
$verwacht = [ordered]@{
    "test.hr"        = @{ Ziet = @("Algemeen", "HR");                          Schrijft = @("Algemeen", "HR") }
    "test.kwaliteit" = @{ Ziet = @("Algemeen", "Recepten");                    Schrijft = @("Algemeen") }
    "test.rnd"       = @{ Ziet = @("Algemeen", "Recepten", "Recepten-Extern"); Schrijft = @("Algemeen", "Recepten", "Recepten-Extern") }
    "test.extern"    = @{ Ziet = @("Recepten-Extern");                         Schrijft = @("Recepten-Extern") }
}

function Kop($tekst) { Write-Host ""; Write-Host "== $tekst" -ForegroundColor Cyan }

function Wacht-Op-Enter {
    Write-Host ""
    Read-Host "Druk op Enter om dit venster te sluiten" | Out-Null
}

function Stop-Met($tekst) {
    Write-Host ""
    Write-Host "FOUT: $tekst" -ForegroundColor Red
    try { Stop-Transcript | Out-Null } catch { }
    Wacht-Op-Enter
    exit 1
}

trap {
    Write-Host ""
    Write-Host "FOUT: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Op regel $($_.InvocationInfo.ScriptLineNumber): $($_.InvocationInfo.Line.Trim())" -ForegroundColor Red
    Write-Host "Het script is gestopt. Maak een schermafbeelding van deze melding." -ForegroundColor Red
    try { Stop-Transcript | Out-Null } catch { }
    Wacht-Op-Enter
    exit 1
}

$script:fouten = 0
function Controle($omschrijving, $klopt) {
    if ($klopt) {
        Write-Host "   OK    $omschrijving" -ForegroundColor Green
    } else {
        Write-Host "   FOUT  $omschrijving" -ForegroundColor Red
        $script:fouten++
    }
}

# Dit draait als het testaccount. Het schrijft per regel wat het ziet en waar schrijven lukt.
$opdracht = @'
$share  = '\\hk-fs01\Kernvers'
$mappen = 'Algemeen', 'Finance', 'HR', 'Recepten', 'Recepten-Extern'
try {
    $zichtbaar = @(Get-ChildItem -Path $share -Directory -ErrorAction Stop | ForEach-Object { $_.Name })
    'ZIET=' + ($zichtbaar -join ',')
} catch {
    'ZIETFOUT=' + $_.Exception.Message
}
foreach ($map in $mappen) {
    $bestand = Join-Path $share ($map + '\fstest-' + $env:USERNAME + '.txt')
    try {
        Set-Content -Path $bestand -Value 'test' -ErrorAction Stop
        'SCHRIJFT=' + $map
    } catch { }
}
'@
$gecodeerd = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($opdracht))

# ---------------------------------------------------------------
Start-Transcript -Path $logbestand -Force | Out-Null
Write-Host "fileserver-test.ps1 versie $versie" -ForegroundColor Cyan

Kop "Controles vooraf"

if ($env:USERDOMAIN -eq $env:COMPUTERNAME) {
    Stop-Met "Je bent ingelogd als $env:COMPUTERNAME\$env:USERNAME (lokaal account). Log in als Administrator@intern.kernvers.nl."
}
if (-not (Test-Path $share)) {
    Stop-Met "$share is niet bereikbaar. Draai eerst fileserver.ps1."
}
Write-Host "   $share is bereikbaar." -ForegroundColor Green

# De dienst Secondary Logon is nodig om iets als een ander account te starten
try {
    Set-Service -Name seclogon -StartupType Manual
    Start-Service -Name seclogon
} catch {
    Stop-Met "De dienst Secondary Logon (seclogon) start niet: $($_.Exception.Message)"
}

$wachtwoord = Read-Host -AsSecureString "   Typ het wachtwoord van de testaccounts"

if (-not (Test-Path $werkmap)) { New-Item -ItemType Directory -Path $werkmap | Out-Null }

# ---------------------------------------------------------------
foreach ($naam in $verwacht.Keys) {
    Kop $naam

    $uitvoer     = Join-Path $werkmap "$naam.txt"
    $foutbestand = Join-Path $werkmap "$naam-fout.txt"
    $inlog       = New-Object System.Management.Automation.PSCredential("$naam@intern.kernvers.nl", $wachtwoord)

    $opties = @{
        FilePath               = "powershell.exe"
        ArgumentList           = "-NoProfile -ExecutionPolicy Bypass -EncodedCommand $gecodeerd"
        Credential             = $inlog
        WorkingDirectory       = "C:\Windows"
        RedirectStandardOutput = $uitvoer
        RedirectStandardError  = $foutbestand
        WindowStyle            = "Hidden"
        Wait                   = $true
    }

    try {
        Start-Process @opties
    } catch {
        Controle "Inloggen als $naam ($($_.Exception.Message))" $false
        continue
    }

    $regels = @(Get-Content -Path $uitvoer -ErrorAction SilentlyContinue)
    $zietFout = $regels | Where-Object { $_ -like "ZIETFOUT=*" }
    if ($zietFout) {
        Controle "Share openen als $naam ($($zietFout -replace '^ZIETFOUT=', ''))" $false
        continue
    }

    $zietRegel     = "$($regels | Where-Object { $_ -like 'ZIET=*' } | Select-Object -First 1)" -replace '^ZIET=', ''
    $ziet          = @($zietRegel -split ',' | Where-Object { $_ } | Sort-Object)
    $schrijft      = @($regels | Where-Object { $_ -like 'SCHRIJFT=*' } | ForEach-Object { $_ -replace '^SCHRIJFT=', '' } | Sort-Object)
    $moetZien      = @($verwacht[$naam].Ziet | Sort-Object)
    $moetSchrijven = @($verwacht[$naam].Schrijft | Sort-Object)

    $zietTekst     = if ($ziet.Count -gt 0) { $ziet -join ', ' } else { 'niets' }
    $schrijftTekst = if ($schrijft.Count -gt 0) { $schrijft -join ', ' } else { 'nergens' }

    Controle "Ziet: $zietTekst (moet zijn: $($moetZien -join ', '))" (($ziet -join ',') -eq ($moetZien -join ','))
    Controle "Mag schrijven in: $schrijftTekst (moet zijn: $($moetSchrijven -join ', '))" (($schrijft -join ',') -eq ($moetSchrijven -join ','))
}

# ---------------------------------------------------------------
Kop "Opruimen"
Get-ChildItem -Path $hoofdmap -Recurse -Filter "fstest-*.txt" -ErrorAction SilentlyContinue | Remove-Item -Force
Remove-Item -Path $werkmap -Recurse -Force -ErrorAction SilentlyContinue
Write-Host "   Testbestanden verwijderd." -ForegroundColor Gray

Kop "Uitslag"
if ($script:fouten -eq 0) {
    Write-Host "   Alle tests geslaagd. De rechten werken zoals Kernvers wil." -ForegroundColor Green
} else {
    Write-Host "   $($script:fouten) test(s) mislukt. Kijk hierboven naar de regels met FOUT." -ForegroundColor Red
}
Write-Host "   Logbestand: $logbestand"

Stop-Transcript | Out-Null
Wacht-Op-Enter
