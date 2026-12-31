# Follower Earlier Healing — Beta 0.0.1

**Experimental · PC Steam Update 38.2 · Single-player only**

This independent test candidate increases the native follower bandage threshold from 50 to 65 health. The existing no-nearby-enemy condition and 30-second cooldown remain unchanged. The local package has passed byte-for-byte verification and a fresh campaign launch with two followers. Actual earlier healing is not yet demonstrated; healing during active combat, consuming carried bandages, and Heartland are not implemented or verified in this beta.

## Build and install

1. Back up your game saves; use a disposable test community. Disable Companion AI Plus and other mods replacing the same human AI trees.
2. Download [build_earlier_healing_beta.py](build_earlier_healing_beta.py) using GitHub’s download button. Review the plain Python source if you wish. Python 3 is required; no third-party packages.
3. Run `python build_earlier_healing_beta.py` in the folder containing it. For a non-default Steam installation, use `python build_earlier_healing_beta.py --paks "D:\SteamLibrary\steamapps\common\StateOfDecay2\StateOfDecay2\Content\Paks"` with your own path. It reads the unencrypted original game files and creates a verified ZIP; it never edits your game or saves. An unrecognized game version is rejected.
4. Install the generated `LogeMods_Follower_Earlier_Healing_0.0.1_BETA.zip` via Vortex (Install From File), then deploy. Disable it in Vortex to remove it.

## What to report

Please report whether a follower below 65 health heals when nearby enemies are gone, and whether held bandages decrease. Include before/after health and item count, game version, mode and other AI mods. Feedback on the [Steam discussion](https://steamcommunity.com/app/495420/discussions/0/572682348338969876/) or GitHub Issues is welcome.

This is a new, independent beta, not a replacement download for any Nexus packages awaiting review. No original game assets or third-party mod files are distributed.

---

## Deutsch

Experimentelle Beta 0.0.1 für die Steam-Version 38.2: Die Heilungsschwelle von Begleitern steigt von 50 auf 65 Gesundheit. Keine Änderung der Kampfbedingung oder 30-Sekunden-Abklingzeit. Spielstart mit zwei Begleitern geprüft, tatsächliche Heilung und Inventarverbrauch noch nicht nachgewiesen. Vorher Spielstände sichern, Companion AI Plus deaktivieren, das Python-Skript herunterladen und ausführen, anschließend die erzeugte ZIP in Vortex installieren. Bitte Erfahrungen mit Gesundheit und Verbandsanzahl vor und nach dem Heilvorgang melden.
