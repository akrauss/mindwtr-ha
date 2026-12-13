# Mindwtr für Home Assistant 0.2.0

Testversion für Mindwtr Cloud mit HTTPS. Pro Verbindung einen eigenen Namen
und den jeweiligen Sync-Token verwenden. Mehrere Tokens auf demselben Server
können auf dieselben Daten zeigen. Der Server bestimmt die Kontentrennung.
Alle Listen können für andere HA-Nutzer sichtbar sein.

Beim Update den Ordner custom_components/mindwtr sichern, dann Dateien
überschreiben und HA neu starten. Bestehende Verbindung über Neu konfigurieren
benennen. Registrierte Entitäts-IDs bleiben beim Umbenennen erhalten.

Offen zeigt alle offenen Aufgaben. Mit Fälligkeit angelegte Aufgaben gehen
nach Nächstes, sonst in den Eingang. Wer in Offen einem undatierten
Eingangseintrag ein Datum gibt, verschiebt ihn nach Nächstes. Entfernen eines
Datums ändert den Status nicht. Die Listen Eingang, Nächstes, Abwarten,
Irgendwann und Referenz geben beim Anlegen ihren Status vor. Erledigt zeigt
abgeschlossene Aufgaben (hide_completed deaktivieren). Wiederöffnen nutzt
die Datumsregel. Für Statuswechsel mindwtr.set_status auf der Quellliste
mit uid aus todo.get_items und status inbox, next, waiting, someday, reference
oder done verwenden. Alle Listen teilen eine Abfrage alle 60 Sekunden.

## Marketplace

[Mindwtr im Marketplace öffnen](https://my.home-assistant.io/redirect/marketplace_repository/?repository=akrauss%2Fmindwtr-ha&category=integration)

Alternativ https://github.com/akrauss/mindwtr-ha als benutzerdefiniertes
Repository der Kategorie Integration hinzufügen. Vor dem Wechsel von einer
manuellen Installation ein Backup erstellen. Im Marketplace herunterladen,
Home Assistant neu starten und bestehende Verbindungen prüfen.

## Lokale Installation

1. Im GitHub-Quellarchiv den Ordner custom_components im Home-Assistant-Konfigurationsverzeichnis entpacken. Prüfen, dass
   `custom_components/mindwtr/manifest.json` direkt unter diesem Verzeichnis liegt.
2. Home Assistant neu starten. Unter Einstellungen → Geräte & Dienste →
   Integration hinzufügen nach Mindwtr suchen.
3. HTTPS-Basisadresse ohne /v1/data und den Sync-Token eingeben.
   Der Token liegt in der HA-Konfiguration. Backups entsprechend schützen.
4. Eine Aufgabenlisten-Karte hinzufügen und die neue Entität wählen.

```yaml
type: todo-list
entity: todo.mindwtr_privat_offen  # tatsächliche ID prüfen
title: Mindwtr
hide_completed: true
```

## Abnahme vor Veröffentlichung

Eine eindeutig benannte Testaufgabe in HA erstellen, auf dem Handy synchronisieren,
dort umbenennen und nach ca. einer Minute in HA prüfen. In HA abhaken und
in Mindwtr nach erneutem Sync den Abschluss kontrollieren. Bei Zeitüberschreitung
vor erneutem Anlegen den Eingang prüfen. Bei Fehlern die Serverversion und
Unterstützung für GET/POST /v1/tasks, PATCH /v1/tasks/{id} und
POST /v1/tasks/{id}/complete prüfen. Keine echten Tokens in Fehlerberichte aufnehmen.

## Entwicklung

Python 3.14 mit homeassistant==2026.12.2. Tests mit `python -m unittest`.

## Lizenz

Diese Integration steht unter der [Apache License 2.0](LICENSE).

## KI-Unterstützung

Bei der Entwicklung des Codes, der Tests und der Dokumentation kam OpenAI Codex zum Einsatz. Die Integration schreibt Änderungen direkt an den Mindwtr-Server. Sichere deine Aufgaben vor dem ersten Test.
