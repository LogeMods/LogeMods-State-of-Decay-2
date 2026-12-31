# Follower Earlier Healing — Beta 0.0.2

**Experimental · PC Steam Update 38.2 · Single-player only**

## Choose your healing variant

| Variant | Status | What it does |
|---|---|---|
| **75 health** | Available — Beta 0.0.2 | Raises the native bandage threshold from 50 to 75 health. |
| **Full recoverable health (up to 100%)** | In development | Intended to account for the follower's effective maximum health after trauma, rather than repeatedly bandaging an unreachable maximum. Not available yet. |

The 75-health variant preserves the native no-nearby-enemy condition and 30-second cooldown. The local package has passed byte-for-byte asset, PAK and ZIP verification on Steam Update 38.2. The earlier 65-health beta launched with two followers; actual healing behavior, trauma handling, carried-bandage consumption and Heartland still need in-game verification for 0.0.2. This is a threshold, not guaranteed healing to 75% or instant healing.

## Build and install — 75 health

1. Back up your game saves; use a disposable test community. Disable the previous 65-health variant, Companion AI Plus and other mods replacing the same human AI trees. Use only one healing variant at a time.
2. Download [build_earlier_healing_75_beta.py](build_earlier_healing_75_beta.py) using GitHub’s download button. Python 3 is required; no third-party packages.
3. Run `python build_earlier_healing_75_beta.py` in the folder containing it. For a non-default Steam installation, use `python build_earlier_healing_75_beta.py --paks "D:\SteamLibrary\steamapps\common\StateOfDecay2\StateOfDecay2\Content\Paks"` with your own path. It reads your unmodified local game files and creates a verified ZIP; it never edits your game or saves. An unrecognized game version is rejected.
4. Install the generated `LogeMods_Follower_Earlier_Healing_75_0.0.2_BETA.zip` via Vortex (Install From File), then deploy. Disable it in Vortex to remove it.

## Feedback

Please report health before and after the follower bandages, effective maximum health (especially after trauma), nearby enemies and held bandage count. Include game version, mode and other AI mods. Feedback on the [Steam discussion](https://steamcommunity.com/app/495420/discussions/0/572682348338969876/) or GitHub Issues is welcome.

This is an independent beta, not a replacement download for any Nexus packages awaiting review. No original game assets or third-party mod files are distributed.

---

## Deutsch

**75 Gesundheit — Beta 0.0.2:** Die native Schwelle für den Verband steigt von 50 auf 75 Gesundheit. Gegnerbedingung und 30 Sekunden Abklingzeit bleiben unverändert. ZIP und PAK wurden mit der lokalen Steam-Version 38.2 bytegenau geprüft. Die tatsächliche Heilung, Trauma-Verhalten, Inventarverbrauch und Heartland sind noch nicht im Spiel bestätigt.

**Bis zur verfügbaren Maximalgesundheit (max. 100 %):** In Entwicklung. Bei Trauma soll nur heilbare Gesundheit wiederhergestellt werden. Kein endloses Verbinden, wenn das Maximum reduziert ist. Noch nicht verfügbar.

Vorher Spielstände sichern, alte 65er-Variante und Companion AI Plus deaktivieren. Den oben verlinkten 75er-Builder herunterladen, ausführen und die erzeugte ZIP in Vortex installieren. Bitte nie zwei Heilungsvarianten gleichzeitig verwenden. Erfahrungen sind willkommen.
