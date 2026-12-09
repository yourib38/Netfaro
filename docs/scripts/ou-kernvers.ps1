# OU-structuur Kernvers (intern.kernvers.nl)
# Draaien op de DC (VM01) als domeinbeheerder: .\ou-kernvers.ps1
$domein = "DC=intern,DC=kernvers,DC=nl"
$k      = "OU=Kernvers,$domein"

New-ADOrganizationalUnit -Name "Kernvers" -Path $domein -ProtectedFromAccidentalDeletion $false

# Bovenliggende OU => onderliggende OU's (ouder staat altijd eerst)
$ous = [ordered]@{
    $k                                 = "Gebruikers", "Computers", "Servers", "Groepen", "Beheer", "Uitgeschakeld"
    "OU=Gebruikers,$k"                 = "Hoofdkantoor", "Winkels", "Distributiecentrum", "Externen"
    "OU=Hoofdkantoor,OU=Gebruikers,$k" = "Directie", "Finance", "HR", "ICT", "Kwaliteit en HACCP", "Planning en logistiek", "R&D", "Receptie"
    "OU=Externen,OU=Gebruikers,$k"     = "Receptpartners", "Leveranciers"
    "OU=Computers,$k"                  = "Laptops", "Vaste pc's", "Winkel-pc's"
    "OU=Groepen,$k"                    = "Afdelingen", "Mappen", "Toepassingen", "Beheer"
    "OU=Beheer,$k"                     = "Beheeraccounts", "Serviceaccounts"
}

foreach ($pad in $ous.Keys) {
    foreach ($naam in $ous[$pad]) {
        New-ADOrganizationalUnit -Name $naam -Path $pad -ProtectedFromAccidentalDeletion $false
        Write-Host "Aangemaakt: OU=$naam,$pad"
    }
}
