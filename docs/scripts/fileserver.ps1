# fileserver.ps1 - richt de fileserver hk-fs01 in
# Versie 3 (10-12-2026)
#
# Draaien op hk-fs01, ingelogd als Administrator@intern.kernvers.nl,
# in PowerShell met Run as administrator:
#   powershell -ExecutionPolicy Bypass -File C:\fileserver.ps1
#
# Je kunt het script vaker draaien. Wat al bestaat, slaat het over.
# Aan het einde controleert het zelf of alles klopt, en het venster blijft open.
# Alles wat je ziet, staat ook in C:\fileserver-log.txt.
# Namen en rechten volgen docs/OU/ad-ou-structuur.md (afd- en map-groepen).

$ErrorActionPreference = "Stop"

$versie       = "3 (10-12-2026)"
$logbestand   = "C:\fileserver-log.txt"
$domein       = "DC=intern,DC=kernvers,DC=nl"
$kernvers     = "OU=Kernvers,$domein"
$groepenOU    = "OU=Groepen,$kernvers"
$gebruikersOU = "OU=Gebruikers,$kernvers"
$schijf       = "Z"                  # letter van de dataschijf van de fileserver
$hoofdmap     = "$($schijf):\Kernvers"
$sharenaam    = "Kernvers"

function Kop($tekst)  { Write-Host ""; Write-Host "== $tekst" -ForegroundColor Cyan }
function Goed($tekst) { Write-Host "   $tekst" -ForegroundColor Green }
function Info($tekst) { Write-Host "   $tekst" -ForegroundColor Gray }

function Wacht-Op-Enter {
    Write-Host ""
    Read-Host "Druk op Enter om dit venster te sluiten" | Out-Null
}

function Stop-Met($tekst) {
    Write-Host ""
    Write-Host "FOUT: $tekst" -ForegroundColor Red
    Write-Host "Logbestand: $logbestand" -ForegroundColor Red
    try { Stop-Transcript | Out-Null } catch { }
    Wacht-Op-Enter
    exit 1
}

trap {
    Write-Host ""
    Write-Host "FOUT: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Op regel $($_.InvocationInfo.ScriptLineNumber): $($_.InvocationInfo.Line.Trim())" -ForegroundColor Red
    Write-Host "Het script is gestopt. Maak een schermafbeelding van deze melding." -ForegroundColor Red
    Write-Host "Logbestand: $logbestand" -ForegroundColor Red
    try { Stop-Transcript | Out-Null } catch { }
    Wacht-Op-Enter
    exit 1
}

function Zorg-OU($naam, $pad) {
    $dn = "OU=$naam,$pad"
    try {
        Get-ADOrganizationalUnit -Identity $dn | Out-Null
    } catch {
        New-ADOrganizationalUnit -Name $naam -Path $pad -ProtectedFromAccidentalDeletion $false
        Goed "OU gemaakt: $dn"
    }
}

function Zorg-Groep($naam, $bereik, $pad) {
    try {
        Get-ADGroup -Identity $naam | Out-Null
        Info "Bestaat al: $naam"
    } catch {
        New-ADGroup -Name $naam -SamAccountName $naam -GroupScope $bereik -GroupCategory Security -Path $pad
        Goed "Groep gemaakt: $naam"
    }
}

function Leden-Van($groep) {
    return @(Get-ADGroupMember -Identity $groep | ForEach-Object { $_.SamAccountName })
}

function Zorg-Lid($groep, $lid) {
    if ((Leden-Van $groep) -contains $lid) {
        Info "$lid zit al in $groep"
    } else {
        Add-ADGroupMember -Identity $groep -Members $lid
        Goed "$lid -> $groep"
    }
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

# ---------------------------------------------------------------
# Wat er moet komen

$ous = [ordered]@{
    $kernvers                       = "Gebruikers", "Computers", "Servers", "Groepen", "Beheer", "Uitgeschakeld"
    $gebruikersOU                   = "Hoofdkantoor", "Winkels", "Distributiecentrum", "Externen"
    "OU=Hoofdkantoor,$gebruikersOU" = "Directie", "Finance", "HR", "ICT", "Kwaliteit en HACCP", "Planning en logistiek", "R&D", "Receptie"
    "OU=Externen,$gebruikersOU"     = "Receptpartners", "Leveranciers"
    "OU=Computers,$kernvers"        = "Laptops", "Vaste pc's", "Winkel-pc's"
    $groepenOU                      = "Afdelingen", "Mappen", "Toepassingen", "Beheer"
    "OU=Beheer,$kernvers"           = "Beheeraccounts", "Serviceaccounts"
}

$afdelingen = "afd-directie", "afd-finance", "afd-hr", "afd-ict", "afd-kwaliteit", "afd-planning", "afd-rnd", "afd-receptie",
              "afd-winkels", "afd-winkelmanagers", "afd-distributiecentrum", "afd-receptpartners", "afd-leveranciers", "afd-iedereen"
$mapgroepen = "map-recepten", "map-recepten-lezen", "map-recepten-extern", "map-hr", "map-finance", "map-algemeen"

$lidmaatschappen = [ordered]@{
    "afd-winkels"         = @("afd-winkelmanagers")
    "afd-iedereen"        = @("afd-directie", "afd-finance", "afd-hr", "afd-ict", "afd-kwaliteit", "afd-planning", "afd-rnd", "afd-receptie", "afd-winkels", "afd-distributiecentrum")
    "map-recepten"        = @("afd-rnd")
    "map-recepten-lezen"  = @("afd-kwaliteit", "afd-directie")
    "map-recepten-extern" = @("afd-rnd", "afd-receptpartners")
    "map-hr"              = @("afd-hr")
    "map-finance"         = @("afd-finance")
    "map-algemeen"        = @("afd-iedereen")
}

$testaccounts = [ordered]@{
    "test.rnd"       = @("OU=R&D,OU=Hoofdkantoor,$gebruikersOU", "afd-rnd")
    "test.kwaliteit" = @("OU=Kwaliteit en HACCP,OU=Hoofdkantoor,$gebruikersOU", "afd-kwaliteit")
    "test.hr"        = @("OU=HR,OU=Hoofdkantoor,$gebruikersOU", "afd-hr")
    "test.extern"    = @("OU=Receptpartners,OU=Externen,$gebruikersOU", "afd-receptpartners")
}

# M = wijzigen, RX = lezen
$mappen = [ordered]@{
    "Recepten"        = [ordered]@{ "map-recepten" = "M"; "map-recepten-lezen" = "RX" }
    "Recepten-Extern" = [ordered]@{ "map-recepten-extern" = "M" }
    "HR"              = [ordered]@{ "map-hr" = "M" }
    "Finance"         = [ordered]@{ "map-finance" = "M" }
    "Algemeen"        = [ordered]@{ "map-algemeen" = "M" }
}

# ---------------------------------------------------------------
Start-Transcript -Path $logbestand -Force | Out-Null
Write-Host "fileserver.ps1 versie $versie" -ForegroundColor Cyan

Kop "Controles vooraf"

if ($env:USERDOMAIN -eq $env:COMPUTERNAME) {
    Stop-Met "Je bent ingelogd als $env:COMPUTERNAME\$env:USERNAME (lokaal account). Log uit, kies Other user en log in als Administrator@intern.kernvers.nl."
}

$ik = [Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]$ik).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Stop-Met "Start PowerShell met Run as administrator."
}

$dataschijf = Get-Volume -DriveLetter $schijf -ErrorAction SilentlyContinue
if (-not $dataschijf -or "$($dataschijf.DriveType)" -ne "Fixed") {
    Stop-Met "Schijf $($schijf): is er niet, of het is een cd-station. Controleer de dataschijf in diskmgmt.msc."
}
Goed "Ingelogd als $env:USERDOMAIN\$env:USERNAME, schijf $($schijf): is er."

# ---------------------------------------------------------------
Kop "Rollen"

Install-WindowsFeature FS-FileServer, RSAT-AD-PowerShell | Out-Null
Import-Module ActiveDirectory
try {
    Enable-NetFirewallRule -DisplayGroup "File and Printer Sharing"
} catch {
    Info "Firewallgroep File and Printer Sharing niet gevonden, overgeslagen."
}
Goed "File Server en de AD-module staan erop."

$domainAdmins = "$((Get-ADDomain).DomainSID.Value)-512"
if ($ik.Groups.Value -notcontains $domainAdmins) {
    Stop-Met "Dit account zit niet in Domain Admins. Log in als Administrator@intern.kernvers.nl."
}

# ---------------------------------------------------------------
Kop "OU's"

Zorg-OU "Kernvers" $domein
foreach ($pad in $ous.Keys) {
    foreach ($naam in $ous[$pad]) {
        Zorg-OU $naam $pad
    }
}
Info "Alle OU's staan er."

# ---------------------------------------------------------------
Kop "Groepen"

foreach ($groep in $afdelingen) { Zorg-Groep $groep "Global" "OU=Afdelingen,$groepenOU" }
foreach ($groep in $mapgroepen) { Zorg-Groep $groep "DomainLocal" "OU=Mappen,$groepenOU" }
foreach ($groep in $lidmaatschappen.Keys) {
    foreach ($lid in $lidmaatschappen[$groep]) {
        Zorg-Lid $groep $lid
    }
}

# ---------------------------------------------------------------
Kop "Testaccounts"

$wachtwoord = Read-Host -AsSecureString "   Typ het wachtwoord voor de testaccounts (zet het eerst in Vaultwarden)"

foreach ($naam in $testaccounts.Keys) {
    $ou  = $testaccounts[$naam][0]
    $afd = $testaccounts[$naam][1]
    try {
        Get-ADUser -Identity $naam | Out-Null
        Info "Bestaat al: $naam"
    } catch {
        New-ADUser -Name $naam -SamAccountName $naam -UserPrincipalName "$naam@intern.kernvers.nl" -Path $ou
        Goed "Account gemaakt: $naam"
    }
    Set-ADAccountPassword -Identity $naam -Reset -NewPassword $wachtwoord
    Enable-ADAccount -Identity $naam
    Zorg-Lid $afd $naam
}

# ---------------------------------------------------------------
Kop "hk-fs01 in de OU Servers"

$computer = Get-ADComputer -Identity $env:COMPUTERNAME
if ($computer.DistinguishedName -like "*,OU=Servers,$kernvers") {
    Info "Staat al in Kernvers\Servers."
} else {
    Move-ADObject -Identity $computer.DistinguishedName -TargetPath "OU=Servers,$kernvers"
    Goed "Verplaatst naar Kernvers\Servers."
}

# ---------------------------------------------------------------
Kop "Mappen en rechten"

if (-not (Test-Path $hoofdmap)) {
    New-Item -ItemType Directory -Path $hoofdmap | Out-Null
    Goed "Map gemaakt: $hoofdmap"
}

# Hoofdmap: SYSTEM en Administrators volledig, ingelogde gebruikers mogen alleen deze map openen
icacls $hoofdmap /inheritance:r /grant "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-11:RX" | Out-Null
if ($LASTEXITCODE -ne 0) { Stop-Met "icacls op $hoofdmap is mislukt." }
Goed "$hoofdmap -> SYSTEM en Administrators volledig, Authenticated Users alleen openen"

foreach ($map in $mappen.Keys) {
    $pad = Join-Path $hoofdmap $map
    if (-not (Test-Path $pad)) {
        New-Item -ItemType Directory -Path $pad | Out-Null
        Goed "Map gemaakt: $pad"
    }
    foreach ($groep in $mappen[$map].Keys) {
        $recht = $mappen[$map][$groep]
        $sid = (Get-ADGroup -Identity $groep).SID.Value
        icacls $pad /grant "*$($sid):(OI)(CI)$recht" | Out-Null
        if ($LASTEXITCODE -ne 0) { Stop-Met "icacls op $pad voor $groep is mislukt." }
        Goed "$pad -> $groep ($recht)"
    }
}

# ---------------------------------------------------------------
Kop "Share"

$bestaand = Get-SmbShare -Name $sharenaam -ErrorAction SilentlyContinue
if ($bestaand) {
    Set-SmbShare -Name $sharenaam -FolderEnumerationMode AccessBased -Force
    Info "Share \\$env:COMPUTERNAME\$sharenaam bestond al. Access-based enumeration staat aan."
} else {
    New-SmbShare -Name $sharenaam -Path $hoofdmap -ChangeAccess "Authenticated Users" -FullAccess "Administrators" -FolderEnumerationMode AccessBased | Out-Null
    Goed "Share gemaakt: \\$env:COMPUTERNAME\$sharenaam"
}

# ---------------------------------------------------------------
Kop "Oude groepen (GG- en DL-)"

$oud = @(Get-ADGroup -Filter "Name -like 'GG-*' -or Name -like 'DL-*'" -SearchBase $kernvers)
if ($oud.Count -eq 0) {
    Info "Geen oude groepen gevonden."
} else {
    Info "Deze groepen horen niet meer bij de afspraken: $(($oud | ForEach-Object { $_.Name }) -join ', ')"
    $antwoord = Read-Host "   Verwijderen? Typ j voor ja"
    if ($antwoord -eq "j") {
        $oud | ForEach-Object { Remove-ADGroup -Identity $_.DistinguishedName -Confirm:$false; Goed "Verwijderd: $($_.Name)" }
    } else {
        Info "Niet verwijderd."
    }
}

# ---------------------------------------------------------------
Kop "Controle: klopt alles?"

foreach ($groep in $mapgroepen) {
    Controle "Groep $groep bestaat" ([bool](Get-ADGroup -Filter "Name -eq '$groep'"))
}
foreach ($groep in $lidmaatschappen.Keys) {
    $leden = Leden-Van $groep
    foreach ($lid in $lidmaatschappen[$groep]) {
        Controle "$lid zit in $groep" ($leden -contains $lid)
    }
}
foreach ($naam in $testaccounts.Keys) {
    $account = Get-ADUser -Filter "SamAccountName -eq '$naam'"
    Controle "Account $naam staat aan" ($account -and $account.Enabled)
    Controle "$naam zit in $($testaccounts[$naam][1])" ((Leden-Van $testaccounts[$naam][1]) -contains $naam)
}
Controle "hk-fs01 staat in Kernvers\Servers" ((Get-ADComputer -Identity $env:COMPUTERNAME).DistinguishedName -like "*,OU=Servers,$kernvers")

$share = Get-SmbShare -Name $sharenaam -ErrorAction SilentlyContinue
Controle "Share Kernvers wijst naar $hoofdmap" ($share -and $share.Path -eq $hoofdmap)
Controle "Access-based enumeration staat aan" ($share -and "$($share.FolderEnumerationMode)" -eq "AccessBased")

foreach ($map in $mappen.Keys) {
    $pad = Join-Path $hoofdmap $map
    $rechten = (icacls $pad) -join " "
    foreach ($groep in $mappen[$map].Keys) {
        $recht = $mappen[$map][$groep]
        $patroon = "\\" + [regex]::Escape($groep) + ":\(OI\)\(CI\)\(" + $recht + "\)"
        Controle "Map $map heeft $groep ($recht)" ($rechten -match $patroon)
    }
}

# ---------------------------------------------------------------
Kop "Uitslag"
if ($script:fouten -eq 0) {
    Write-Host "   Alles is goed gegaan. Draai nu fileserver-test.ps1." -ForegroundColor Green
} else {
    Write-Host "   $($script:fouten) controle(s) mislukt. Kijk hierboven naar de regels met FOUT." -ForegroundColor Red
}
Write-Host "   Logbestand: $logbestand"

Stop-Transcript | Out-Null
Wacht-Op-Enter
