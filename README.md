# SCHLACHTHAUS

Survival-Horror für den Game Boy (DMG), geschrieben in C mit GBDK-2020.

Fünf dunkle Räume, nur der Kegel der Taschenlampe ist sichtbar. Ein Schlachter mit Schweinemaske jagt dich. Durchsuche die Leichen nach Schlüsseln, versteck dich in Spinden und finde den Weg nach draußen.

## Steuerung

| Taste | Wirkung |
|---|---|
| Steuerkreuz | Gehen |
| A | Leiche durchsuchen / Spind / Tür |
| B (halten) | Rennen (verbraucht Ausdauer) |
| START | Start |

## Bauen

Voraussetzungen:
- [GBDK-2020](https://github.com/gbdk-2020/gbdk-2020) 4.6.0 (Standardpfad `C:\gbdk`)
- Python 3 mit den Paketen aus `requirements.txt`
- Eine POSIX-Shell (unter Windows z. B. Git Bash)

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
PY=.venv/Scripts/python ./build.sh          # -> build/game.gb
```

Liegt GBDK woanders: `LCC=/pfad/zu/lcc ./build.sh`.
Das Skript erzeugt Grafik, Level und Musik aus den Python-Werkzeugen in `tools/` und prüft am Ende die Größe aller ROM-Bänke.

Spielen z. B. mit `python -m pyboy build/game.gb` oder jedem anderen Game-Boy-Emulator.

## Aufbau

| Ordner | Inhalt |
|---|---|
| `src/` | Spiel-Code (C), eigener Sound-Treiber |
| `tools/` | Erzeugt Grafiken und Level (`make_assets.py`) |
| `tests/` | Tests mit PyBoy: Bot, Ruckel-Messung, Screenshots |

## Lizenz

MIT, siehe `LICENSE`.
