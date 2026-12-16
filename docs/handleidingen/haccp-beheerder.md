# HACCP-app: handleiding voor beheer

Voor filiaalmanagers, de afdeling Kwaliteit en ICT. Hoe het invullen gaat, staat in de [handleiding voor de winkel](haccp-medewerker.md). Hoe de server is gebouwd, staat bij [hk-haccp01](../servers/hk-haccp01.md).

## Rollen

| Rol | Voor wie | Mag |
|---|---|---|
| Medewerker | Iedereen in de winkel of de fabriek | Invullen voor de eigen vestiging |
| Filiaalmanager | Leidinggevende van een winkel | Plus: beheerpanel, afwijkingen afhandelen, metingen corrigeren, papieren lijst invoeren en exporteren. Alleen voor de eigen winkel |
| Kwaliteit | De afdeling kwaliteit en voedselveiligheid van Kernvers | Alle winkels en de fabriek zien, meetpunten, taken en grenzen instellen, export voor de NVWA, bewaren en back-up bekijken |
| Beheerder | ICT (Netfaro IT) | Alles, ook vestigingen, de bewaartermijn en het logboek |

**Kwaliteit** is de afdeling die bij Kernvers verantwoordelijk is voor voedselveiligheid: de kwaliteitsmedewerker of HACCP-coördinator op het hoofdkantoor of in de fabriek. Kwaliteit bepaalt de grenzen, kijkt over alle 34 winkels mee, handelt afwijkingen af en levert de gegevens aan als de NVWA erom vraagt. Het is geen rol voor ICT.

## Een gebruiker toevoegen en aan een winkel koppelen

De app haalt de winkel uit het veld **Office location** (Kantoor) van het Microsoft-account. Daar staat de code van de vestiging: `W01` t/m `W34`, of `FAB` voor de fabriek.

1. Ga naar entra.microsoft.com → **Users** → **All users** → **New user** → **Create new user**.
2. Vul in:
   - User principal name: `voornaam.achternaam`
   - Display name: voor- en achternaam
   - Zet het tijdelijke wachtwoord in Vaultwarden.
3. Tabblad **Properties** → **Office location**: de code van de winkel, bijvoorbeeld `W01`.
4. Klik op **Review + create** → **Create**.
5. Alleen voor Filiaalmanager, Kwaliteit of Beheerder: ga naar **Enterprise apps** → **HACCP Kernvers** → **Users and groups** → **Add user/group**. Kies de gebruiker, kies de rol en klik op **Assign**.

Een medewerker krijgt geen rol. Iedereen met een winkel bij Office location kan invullen.

**Naar een andere winkel:** pas **Office location** aan (Users → gebruiker → **Edit properties** → **Job information**). De nieuwe winkel geldt vanaf de volgende keer inloggen.

**Uit dienst:** Users → gebruiker → **Edit properties** → **Settings** → zet **Account enabled** uit. Wat de persoon heeft ingevuld, blijft bewaard.

**Let op:**
- Met Entra ID Free kun je alleen personen aan een rol koppelen, geen groepen.
- Komen de accounts later uit AD (Entra Connect), vul dan in AD bij Eigenschappen → Algemeen het veld **Kantoor** in.
- Ziet iemand "Je account hoort nog niet bij een vestiging"? Dan is Office location leeg of klopt de code niet.

## Beheerpanel

![Beheerpanel](afbeeldingen/b1-overzicht.png)

- Bovenin staat hoeveel vestigingen de opening al hebben gedaan, en hoeveel er achterlopen.
- In de balk met vestigingen kies je een winkel. **Groen:** op schema. **Oranje:** er moet opnieuw gemeten worden. **Rood:** te laat of een afwijking.
- **Alleen met iets open** laat alleen de vestigingen zien waar iets moet gebeuren.
- Met de pijltjes naast de datum kijk je terug naar een andere dag.
- Een filiaalmanager ziet alleen de eigen winkel.

## Afwijkingen afhandelen

![Afwijkingen](afbeeldingen/b2-afwijkingen.png)

Een afwijking ontstaat als ook de controlemeting fout is, als de controlemeting te laat is, of als bij ontvangst de verpakking of datum niet klopt. PIM+ geeft dan een melding, en Zammad maakt er een ticket van.

1. Ga naar **Beheer** → **Afwijkingen**.
2. Lees de afwijking en de maatregel van de winkel.
3. Klik op **Afhandelen** en schrijf op hoe het is opgelost. Bijvoorbeeld: "Monteur is geweest, thermostaat vervangen".
4. Klik op **Afwijking afhandelen**. De melding in PIM+ verdwijnt binnen een minuut.

## Een meting corrigeren

Een meting kan niet worden aangepast of verwijderd. Een correctie komt ernaast te staan. De oorspronkelijke waarde blijft altijd zichtbaar.

![Correctie](afbeeldingen/b3-correctie.png)

1. Open de vestiging en de dag in het beheerpanel.
2. Klik bij **Alles van deze dag** op **Correctie** naast de meting.
3. Vul de juiste waarde en de reden in.
4. Klik op **Correctie opslaan**.

## Wijzigingslog

![Wijzigingslog](afbeeldingen/b4-wijzigingslog.png)

Onder **Beheer** → **Wijzigingslog** staat elke correctie: wie, wanneer, van welke waarde naar welke en waarom. Kies een vestiging en een periode. Met **Downloaden voor Excel** krijg je de lijst als bestand.

Elke correctie gaat ook naar het logboek en naar de logserver [hk-log01](../servers/hk-log01.md). Zo is er een kopie buiten de HACCP-server.

## Papieren lijst

Werkt de app een keer niet, dan vult de winkel de papieren noodlijst in. Daarna voert de filiaalmanager die in de app in.

![Papieren lijst](afbeeldingen/b5-papieren-lijst.png)

**Vooraf: lijsten afdrukken.** Als de app niet werkt, kun je ook niet printen. Leg dus nu al lijsten klaar.

1. Ga naar **Beheer** → **Papieren lijst**.
2. Kies bij **Lege lijsten afdrukken** de vestiging en klik op **Lijst openen om af te drukken**.
3. Klik op **Afdrukken** en druk een stapel af (één lijst per dag). Leg ze in de HACCP-map van de winkel.

![Noodlijst](afbeeldingen/b6-noodlijst.png)

Op de lijst staan de meetpunten, taken en grenzen van die vestiging. Pas Kwaliteit iets aan, druk dan nieuwe lijsten af.

**Achteraf: de lijst invoeren.** Doe dit binnen één werkdag.

![Lijst invoeren](afbeeldingen/b7-papier-invoeren.png)

1. Ga naar **Beheer** → **Papieren lijst**.
2. Kies de vestiging en de datum die op de lijst staat. Klik op **Lijst invoeren**.
3. Vul bij **Op papier ingevuld door** de namen of parafen van de lijst in.
4. Neem per regel de tijd en de temperatuur over. Was een meting buiten de grens, vul dan ook de controlemeting en de maatregel in.
5. Vink de schoonmaaktaken aan die gedaan zijn, met de tijd.
6. Vul de leveringen en kerntemperaturen in.
7. Klik op **Lijst opslaan**.
8. Schrijf onderaan het papier de datum en je naam, en leg het terug in de HACCP-map.

Wat er al in de app stond, zie je grijs. Dat kun je niet nog een keer invoeren. De regels krijgen de tijden van het papier en het label **papier**. Afwijkingen van het papier komen bij **Afwijkingen** te staan, net als uit de app.

## Meetpunten, taken en grenzen (Kwaliteit)

![Meetpunten en taken](afbeeldingen/b8-meetpunten.png)

**Meetpunten en taken:**
1. Ga naar **Beheer** → **Meetpunten en taken** en kies de vestiging.
2. Pas een meetpunt aan of voeg er een toe: naam, soort en grenzen. Klik op **Opslaan**.
3. Voeg schoonmaaktaken toe voor de opening of de sluiting.
4. Moet het in alle winkels hetzelfde zijn? Klik op **Overnemen in alle winkels**.

Een meetpunt dat er niet meer is, zet je uit. Verwijderen kan niet, want de oude metingen moeten blijven.

**Grenzen en tijden:**

![Grenzen](afbeeldingen/b9-grenzen.png)

Onder **Beheer** → **Grenzen** staan de grenzen voor kerntemperatuur en ontvangst, en de tijden: na hoeveel minuten opnieuw meten, wanneer de controlemeting te laat is, en hoe lang na openen en sluiten alles klaar moet zijn.

## Andere vestiging (Kwaliteit en Beheerder)

![Andere vestiging](afbeeldingen/b10-andere-vestiging.png)

Kwaliteit en Beheerder kunnen voor elke vestiging invullen, bijvoorbeeld tijdens een controle in een winkel. Tik bovenin op **Andere vestiging**, zoek de winkel en tik erop. Je ziet meteen hoe het daar vandaag gaat.

## Export voor de NVWA

![Export](afbeeldingen/b11-export.png)

1. Ga naar **Beheer** → **Export NVWA**.
2. Kies de vestiging en de periode.
3. Klik op **Bekijken en afdrukken** (of opslaan als pdf), of op **Downloaden voor Excel**.

In de export staan ook controlemetingen, maatregelen, correcties, wat van papier komt en hoe afwijkingen zijn afgehandeld.

## Bewaren en back-up

![Bewaren en back-up](afbeeldingen/b12-bewaren.png)

- **Bewaartermijn:** 8 jaar, minimaal 7 (eis van Kernvers). Registraties, correcties, afwijkingen en het logboek kunnen in die tijd niet worden gewijzigd of verwijderd. De database houdt dat zelf tegen. Eens per maand ruimt de server op wat ouder is.
- **Back-up:** elke nacht om 01:30. De server controleert de back-up meteen door hem uit te pakken en na te lopen. Veeam neemt de hele server daarna mee, ook naar buiten het pand.
- **PIM+:** staat de back-up niet op "In orde", dan komt er een ticket in Zammad.

Alleen de Beheerder kan de bewaartermijn aanpassen.

## Voor ICT: commando's op hk-haccp01

Back-up en controle:

```bash
sudo haccp-beheer backup
sudo haccp-beheer backup-controleren
sudo haccp-beheer controleren
sudo haccp-beheer opruimen
```

- `backup-controleren` pakt de nieuwste back-up uit en kijkt of hij heel is. Dat is de hersteltest.
- `controleren` kijkt of de database heel is, of de beveiliging erop staat en of de keten van het logboek klopt.
- `opruimen` laat zien wat ouder is dan de bewaartermijn. Pas met `--uitvoeren` wordt het verwijderd.

Een back-up terugzetten:

1. Zoek de back-up die je wilt terugzetten:
   ```bash
   ls -lh /var/backups/haccp/
   ```
2. Zet hem terug (vervang de bestandsnaam):
   ```bash
   sudo systemctl stop haccp
   sudo mkdir /var/lib/haccp/oud-$(date +%F)
   sudo mv /var/lib/haccp/haccp.db* /var/lib/haccp/oud-$(date +%F)/
   sudo sh -c 'gunzip -c /var/backups/haccp/haccp-2026-12-15-0130.db.gz > /var/lib/haccp/haccp.db'
   sudo chown haccp:haccp /var/lib/haccp/haccp.db
   sudo systemctl start haccp
   sudo haccp-beheer controleren
   ```

**Let op:**
- Alles wat na de back-up is ingevuld, ben je kwijt. Die regels staan nog wel op de logserver (`/var/log/ontvangen/haccp/`). Laat de winkels zo nodig de papieren lijst gebruiken.
- Is de hele server weg? Zet dan de VM terug met Veeam.

## Logboek

![Logboek](afbeeldingen/b13-logboek.png)

Onder **Beheer** → **Logboek** (alleen Beheerder) staat wie wanneer heeft ingelogd, ingevuld, gecorrigeerd of iets heeft ingesteld. Elke regel heeft een vingerafdruk die ook de regel ervoor bevat. Wordt er met de database geknoeid, dan ziet `haccp-beheer controleren` dat.

## Problemen

| Melding | Wat doe je |
|---|---|
| "Je account hoort nog niet bij een vestiging" | Vul in Entra ID bij de gebruiker **Office location** in, bijvoorbeeld `W01`. Laat de gebruiker opnieuw inloggen. |
| "Geen toegang" bij Beheer | De gebruiker heeft geen rol. Wijs de rol toe bij Enterprise apps → HACCP Kernvers → Users and groups. |
| Rol of winkel klopt nog niet | Uitloggen en opnieuw inloggen. Een nieuwe rol geldt pas na opnieuw inloggen. |
| AADSTS50011 bij inloggen | Het adres van de app staat niet bij de Redirect URI's van HACCP Kernvers. |
| AADSTS7000215 bij inloggen | In `haccp.env` staat het verkeerde secret, of het secret is verlopen. Maak een nieuw secret (zie [hk-haccp01](../servers/hk-haccp01.md)). |
| De app opent niet op een telefoon | Telefoon op de wifi van Kernvers? Vertrouwt de telefoon Kernvers-CA? Zie [hk-haccp01](../servers/hk-haccp01.md#op-de-telefoon-zetten). |
| "Geen verbinding" blijft staan | Controleer de wifi. Wat is ingevuld, wacht op de telefoon en gaat vanzelf door. |

---
Laatst bijgewerkt: 16 december 2026
