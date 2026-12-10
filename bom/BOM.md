# Bill of Materials (BOM)

## Vorhandene Komponente

| # | Komponente | Spezifikation | Menge | Quelle | Gesamtpreis |
|---|-----------|---------------|-------|--------|------------|
| 1 | XIAO ESP32C3 | WiFi/BLE, USB-C, 4MB Flash | **20** | AliExpress | 77.80 EUR |
| 2 | XIAO ESP32-C5 | WiFi 6 (2.4+5GHz), BT5, Zigbee, 8MB | **2** | AliExpress | 11.78 EUR |
| 3 | NiceRF LoRa2021 | LR2021 Gen4, Sub-GHz+2.4GHz, FLRC, RTToF, 19.72x15x2.2mm | **4** | NiceRF | ~40 EUR |
| 4 | Solarzellen 52x19mm | 0.5V 400mA, polykristallin | **100** | Amazon (AOSHIKE) | 16.92 EUR |
| 5 | Solarzellen 78x39mm | 0.54W 0.5V, polykristallin | **50** | AliExpress | 2.59 EUR |
| 6 | Drucksensor + Pumpe | Fuer Ballon-Drucktest | **je 1** | - | - |

## Noch zu beschaffen - Nach Prioritaet

### Prioritaet 1: DIY-Prototyp (sofort noetig)

| # | Komponente | Spezifikation | Menge | Preis ca. | Lieferant |
|---|-----------|---------------|-------|-----------|-----------|
| 7 | BMP280 Breakout | I2C Druck/Temperatur | 1 | ~1 EUR | AliExpress |
| 8 | 30 AWG Kupferdraht | Verbindungen, Antennen | 2m | ~2 EUR | Amazon |
| 9 | Protoboard | Fuer DIY-Aufbau | 1-2 | ~2 EUR | AliExpress |
| 10 | 100nF Keramik-Caps | Entkopplung LR2021/ESP32 | 5-10 | ~0.30 EUR | LCSC |

**Subtotal DIY**: ~5 EUR

### Prioritaet 2: Solarbetriebener Test

| # | Komponente | Spezifikation | Menge | Preis ca. | Lieferant |
|---|-----------|---------------|-------|-----------|-----------|
| 11 | Supercapacitor 3.3F 2.7V | AVX SCC Serie | 2 | ~6 EUR | DigiKey |
| 12 | TPS7A02 LDO | 3.3V, 25nA IQ, SOT-23 | 1 | ~0.50 EUR | LCSC |

**Subtotal Solar**: ~7 EUR

### Prioritaet 3: Flight-Board (Minimal)

| # | Komponente | Spezifikation | Menge | Gewicht | Preis ca. | Lieferant |
|---|-----------|---------------|-------|---------|-----------|-----------|
| 13 | ESP-C3-12F bare | RISC-V, 4MB Flash | 1 | 1.0g | ~2 EUR | AliExpress |
| 14 | Supercap 1F 5.5V oder 2x 3.3F 2.7V | je nach Plan | 1-2 | 2-3g | 3-6 EUR | DigiKey |
| 15 | PCB Bestellung | 0.4mm FR4, Hub+/-Wings | 1 Set | 2-3g | ~15 EUR | JLCPCB |

**Subtotal Flight Minimal**: ~20-23 EUR

### Prioritaet 4: Flight-Board (Komfort-Optionen)

| # | Komponente | Spezifikation | Menge | Gewicht | Preis ca. | Lieferant |
|---|-----------|---------------|-------|---------|-----------|-----------|
| 16 | SKY66112-11 FEM | 2.4GHz PA+LNA | 1 | 0.1g | ~3 EUR | DigiKey |
| 17 | SP4T RF Switch | SKY13351-378LF | 1 | 0.1g | ~2 EUR | DigiKey |
| 18 | Passive (R,C,Ferrites) | Balancing, Pullups, Bypass | Set | 0.2g | ~1.50 EUR | LCSC |

**Subtotal Komfort-Optionen**: ~6.50 EUR

### Prioritaet 5: Flug

| # | Komponente | Spezifikation | Menge | Preis | Lieferant |
|---|-----------|---------------|-------|-------|-----------|
| 19 | Yokohama 32" Crystal Clear | Nylon/PE, ventillos, 10er Pack | 1 Set | 105.95 EUR | yokohamaballoon.com |
| 20 | **Zertifiziertes Helium He 4.6 (99.996 %) oder He 5.0 (99.999 %)** | Fuer Yokohama-Dauerfluege: Reinheitsnachweis erforderlich, kein unzertifiziertes Partygas. Flasche/Regler nach Lieferantenanweisung, gesichert, geeignet belueftet fuellen (ADR-011 §2) | Bedarf/Fuellmenge TBD | **TBD (Angebot ausstehend)** | Linde / Air Liquide / Messer (Anfragekandidaten) |
| 21 | Impuls-Heissiegelgeraet | Fuer Yokohama Nahtversiegelung | 1 | ~15 EUR | Amazon |
| 22 | Kapton Tape | Fuer Nahtverstaerkung | 1 Rolle | ~5 EUR | Amazon |
| 23 | u-blox MAX-M10S GPS | UART, ~0.6g, 25 mW | 1 | ~15-20 EUR | DigiKey/Mouser |

**Bekannter Subtotal Flug ohne Gas**: 105.95 + 15 + 5 + (15–20) = ~140.95–145.95 EUR (inkl. 10 Yokohama Ballons; bestehende Preisansaetze, kein neues Angebot).
**Subtotal Flug inkl. Gas**: TBD. Gasangebot muss Fuellmenge, Flasche/Pfand/Miete, Regler, Transport und Steuern ausweisen.

## Kostenuebersicht

| Kategorie | Kosten |
|-----------|--------|
| Bereits gekauft (Inventar; nicht Teil der Nachbeschaffung) | ~149 EUR |
| DIY Start (Prioritaet 1; gerundet) | ~5 EUR |
| Solar-Erweiterung (Prioritaet 2; gerundet) | ~7 EUR |
| Flight Minimal (Prioritaet 3) | ~20–23 EUR |
| Komfort-Optionen (Prioritaet 4) | ~6.50 EUR |
| Flug-Vorbereitung (Prioritaet 5), ohne Gas | ~140.95–145.95 EUR |
| **Bekannter Nachbeschaffungs-Subtotal ohne Gas** | **~179.45–187.45 EUR** |
| Gasbeschaffung (Position 20) | **TBD** |
| **Nachbeschaffung Gesamt inkl. Gas** | **TBD** |

Der bekannte Subtotal verwendet die oben ausgewiesenen Kategorieansaetze:
5 + 7 + (20–23) + 6.50 + (140.95–145.95) = ~179.45–187.45 EUR.
Das ist eine Planungsrechnung mit bestehenden, teils gerundeten Preisen, kein
verifiziertes Gesamtangebot. Das bereits bezahlte Inventar (~149 EUR) bleibt
separat. Die urspruenglichen ~209 EUR waren zwar als Nachbeschaffung korrekt
abgegrenzt (ohne Inventar: 5 + 7 + 20 + 7 + 170 = 209 EUR), beruhten aber auf
einer Summe alter Kategorie-Schaetzungen, nicht auf einem verifizierten
Einzelangebot: der Flug-Subtotal von 170 EUR ist durch die Einzelpositionen
(105.95 + 15 + 5 + 15–20) nicht gedeckt — dieser Wert ist ~140.95–145.95 EUR.

**Gas-Policy und Evidenzgrenze:** Fuer **Yokohama-Dauerfluege** ist zertifiziertes
He 4.6 (99.996 %) oder He 5.0 (99.999 %) mit Reinheitsnachweis vorgeschrieben
(ADR-011 §2). Diese Vorgabe gilt fuer Dauerfluege und ist **keine Flugfreigabe**:
Flugfreigabe regelt das Flight-Readiness-Verfahren, nicht diese BOM.

Die **bestehende, separat geregelte Ausnahme fuer kurze DecoGlee-Shakedowns**
(Partygas-Restbestand, nur kurze Shakedowns, nie ein Yokohama-Dauerflug) bleibt
unveraendert und wird hier nur querverwiesen — siehe
`docs/prestretch/PRE-STRETCHING-PROTOCOL.md` §B.5 (Party Helium Limitation) und `docs/flight/first-flight-checklist.md`.
Diese BOM erweitert diese Ausnahme nicht und schafft keine neue Erlaubnis.

Die fruehere BOM-Angabe „Bauhaus Party Factory 99.6 %“ ist hier nicht verifiziert
und darf nicht mit der in ADR-011 genannten US-Party-Store-Stichprobe (~80 %)
gleichgesetzt werden. Die dort berichteten 0/9 bzw. 2/3 Umrundungen sind kleine,
beobachtende Stichproben, kein kontrollierter Vergleich und kein kausaler Nachweis
fuer einen Reinheitseffekt oder eine Erfolgswahrscheinlichkeit dieses Projekts.
Ohne vergleichbare Angebote laesst sich auch keine Ersparnis oder ein
Preisaufschlag pro Fuellung angeben.

## Lieferanten

| Lieferant | Website | Bemerkung |
|-----------|---------|-----------|
| LCSC | lcsc.com | Passive, ESP-Module, guenstig |
| AliExpress | aliexpress.com | Module, Solarzellen, Sensoren |
| DigiKey | digikey.com | SKY66112, SP4T Switch, TPS7A02, Supercaps |
| Mouser | mouser.com | Alternative fuer DigiKey |
| JLCPCB | jlcpcb.com | PCB Fertigung (guenstig) |
| PCBWay | pcbway.com | Alternative PCB Fertigung |
| NiceRF | nicerf.com | LoRa2021 Module |
| Yokohama | yokohamaballoon.com | 32" Crystal Clear Ballons |
| Linde / Air Liquide / Messer | linde.de, airliquide.de, messer.de | Anfragekandidaten fuer zertifiziertes He 4.6 / 5.0; Angebot und Reinheitsnachweis ausstehend |
| Bauhaus | bauhaus.info | Frueher genannter Party-Factory-Anbieter; Reinheit hier unbestaetigt, keine Flugfreigabe ohne erfuellten zertifizierten Grade |
