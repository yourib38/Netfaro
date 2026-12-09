# Groepen Kernvers (intern.kernvers.nl)
# Draaien op de DC (VM01) als domeinbeheerder, na ou-kernvers.ps1: .\groepen-kernvers.ps1
$g = "OU=Groepen,OU=Kernvers,DC=intern,DC=kernvers,DC=nl"

# afd-  wie je bent
"afd-directie", "afd-finance", "afd-hr", "afd-ict", "afd-kwaliteit", "afd-planning", "afd-rnd", "afd-receptie",
"afd-winkels", "afd-winkelmanagers", "afd-distributiecentrum", "afd-receptpartners", "afd-leveranciers", "afd-iedereen" |
    % { New-ADGroup $_ -GroupScope Global -Path "OU=Afdelingen,$g"; Write-Host "Groep: $_" }

# map-  bij welke map je mag (zonder toevoeging = wijzigen)
"map-recepten", "map-recepten-lezen", "map-recepten-extern", "map-hr", "map-finance", "map-algemeen" |
    % { New-ADGroup $_ -GroupScope DomainLocal -Path "OU=Mappen,$g"; Write-Host "Groep: $_" }

# app-  welke toepassing je mag gebruiken
"app-vpn", "app-fortipam", "app-zammad", "app-piket" |
    % { New-ADGroup $_ -GroupScope Global -Path "OU=Toepassingen,$g"; Write-Host "Groep: $_" }

# beheer-  wat een beheerder mag
"beheer-servers", "beheer-werkplekken", "beheer-helpdesk" |
    % { New-ADGroup $_ -GroupScope Global -Path "OU=Beheer,$g"; Write-Host "Groep: $_" }

# Groep => groepen die erin zitten
$leden = [ordered]@{
    "afd-winkels"         = "afd-winkelmanagers"
    "afd-iedereen"        = "afd-directie", "afd-finance", "afd-hr", "afd-ict", "afd-kwaliteit", "afd-planning", "afd-rnd", "afd-receptie", "afd-winkels", "afd-distributiecentrum"
    "map-recepten"        = "afd-rnd"
    "map-recepten-lezen"  = "afd-kwaliteit", "afd-directie"
    "map-recepten-extern" = "afd-rnd", "afd-receptpartners"
    "map-hr"              = "afd-hr"
    "map-finance"         = "afd-finance"
    "map-algemeen"        = "afd-iedereen"
    "app-zammad"          = "afd-ict"
}

foreach ($groep in $leden.Keys) {
    Add-ADGroupMember $groep -Members $leden[$groep]
    Write-Host "Leden: $groep <= $($leden[$groep] -join ', ')"
}
