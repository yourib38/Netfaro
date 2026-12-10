# GPO's Kernvers - draaien op de DC (10.1.20.10)

$dn     = "DC=intern,DC=kernvers,DC=nl"
$k      = "OU=Kernvers,$dn"
$dcs    = "OU=Domain Controllers,$dn"
$beheer = "10.1.30.0/24"
$sys    = "HKLM\Software\Microsoft\Windows\CurrentVersion\Policies\System"

function GPO($naam, $links) {
    $g = New-GPO $naam
    $links | % { New-GPLink -Guid $g.Id -Target $_ | Out-Null }
}
function Reg($gpo, $key, $naam, $waarde) {
    $type = if ($waarde -is [string]) { "String" } else { "DWord" }
    Set-GPRegistryValue -Name $gpo -Key $key -ValueName $naam -Type $type -Value $waarde | Out-Null
}

# Wachtwoordbeleid
Set-ADDefaultDomainPasswordPolicy intern.kernvers.nl -MinPasswordLength 8 -ComplexityEnabled $true -MaxPasswordAge 90.00:00:00 -LockoutThreshold 5 -LockoutDuration 00:30:00 -LockoutObservationWindow 00:30:00

# Schermvergrendeling
GPO "gpo-schermvergrendeling" "OU=Laptops,OU=Computers,$k", "OU=Vaste pc's,OU=Computers,$k"
Reg "gpo-schermvergrendeling" $sys "InactivityTimeoutSecs" 600

# Inlogmelding
GPO "gpo-inlogmelding" $k, $dcs
Reg "gpo-inlogmelding" $sys "legalnoticecaption" "Kernvers"
Reg "gpo-inlogmelding" $sys "legalnoticetext" "Dit systeem is van Kernvers. Alleen voor bevoegd gebruik. Activiteiten worden vastgelegd."

# Certificaten
GPO "gpo-certificaten" $k, $dcs
Reg "gpo-certificaten" "HKLM\Software\Policies\Microsoft\Cryptography\AutoEnrollment" "AEPolicy" 7
Reg "gpo-certificaten" "HKCU\Software\Policies\Microsoft\Cryptography\AutoEnrollment" "AEPolicy" 7

# Firewall
GPO "gpo-firewall" "OU=Computers,$k", "OU=Servers,$k"
"Domain", "Private", "Public" | % {
    Reg "gpo-firewall" "HKLM\Software\Policies\Microsoft\WindowsFirewall\$($_)Profile" "EnableFirewall" 1
    Reg "gpo-firewall" "HKLM\Software\Policies\Microsoft\WindowsFirewall\$($_)Profile" "DefaultInboundAction" 1
    Reg "gpo-firewall" "HKLM\Software\Policies\Microsoft\WindowsFirewall\$($_)Profile" "DefaultOutboundAction" 0
}
New-NetFirewallRule -PolicyStore "intern.kernvers.nl\gpo-firewall" -DisplayName "Ping vanaf beheer" -Protocol ICMPv4 -IcmpType 8 -RemoteAddress $beheer | Out-Null
New-NetFirewallRule -PolicyStore "intern.kernvers.nl\gpo-firewall" -DisplayName "Zabbix vanaf beheer" -Protocol TCP -LocalPort 10050 -RemoteAddress $beheer | Out-Null

# RDP op servers
GPO "gpo-rdp-servers" "OU=Servers,$k"
Reg "gpo-rdp-servers" "HKLM\Software\Policies\Microsoft\Windows NT\Terminal Services" "fDenyTSConnections" 0
Reg "gpo-rdp-servers" "HKLM\Software\Policies\Microsoft\Windows NT\Terminal Services" "UserAuthentication" 1
New-NetFirewallRule -PolicyStore "intern.kernvers.nl\gpo-rdp-servers" -DisplayName "RDP vanaf beheer" -Protocol TCP -LocalPort 3389 -RemoteAddress $beheer | Out-Null
New-NetFirewallRule -PolicyStore "intern.kernvers.nl\gpo-rdp-servers" -DisplayName "RDP buiten beheer blokkeren" -Protocol TCP -LocalPort 3389 -RemoteAddress "0.0.0.0-10.1.29.255", "10.1.31.0-255.255.255.255" -Action Block | Out-Null

# USB blokkeren
GPO "gpo-usb-blokkeren" "OU=Computers,$k"
"{53f5630d-b6bf-11d0-94f2-00a0c91efb8b}", "{6AC27878-A6FA-4155-BA85-F98F491D4F33}", "{F33FDC04-D1AC-4E8E-9A30-19BBD4B108AE}" | % {
    Reg "gpo-usb-blokkeren" "HKLM\Software\Policies\Microsoft\Windows\RemovableStorageDevices\$_" "Deny_Read" 1
    Reg "gpo-usb-blokkeren" "HKLM\Software\Policies\Microsoft\Windows\RemovableStorageDevices\$_" "Deny_Write" 1
}

# Logging
GPO "gpo-logging" $k
Reg "gpo-logging" "HKLM\Software\Policies\Microsoft\Windows\PowerShell\ScriptBlockLogging" "EnableScriptBlockLogging" 1
Reg "gpo-logging" "HKLM\Software\Policies\Microsoft\Windows\EventLog\Security" "MaxSize" 196608
Reg "gpo-logging" "HKLM\Software\Policies\Microsoft\Windows NT\DNSClient" "EnableMulticast" 0

# Winkel-pc
GPO "gpo-winkel-pc" "OU=Winkels,OU=Gebruikers,$k"
Reg "gpo-winkel-pc" "HKCU\Software\Microsoft\Windows\CurrentVersion\Policies\Explorer" "NoControlPanel" 1
Reg "gpo-winkel-pc" "HKCU\Software\Policies\Microsoft\Windows\System" "DisableCMD" 2
Reg "gpo-winkel-pc" "HKCU\Software\Microsoft\Windows\CurrentVersion\Policies\System" "DisableRegistryTools" 1
