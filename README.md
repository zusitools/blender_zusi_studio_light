# Zusi-Lichtberechnung

Dieses Add-on stimmt die Beleuchtung des Blender-3D-Viewports auf die Lichtwerte ab, die Zusi verwendet.
Ziel ist, dass Modelle so dargestellt werden wie später im 3D-Editor oder Simulator.

Gedacht ist es für die Verwendung in der "Solid"-Ansicht (Umschalten mittels Taste "Z") mit der Einstellung "Color: Texture" (Umschalten im Dropdown "Viewport Shading" rechts oben in der 3D-Ansicht).

## Installation

1. Neuestes Release als ZIP-Datei herunterladen.
2. In Blender unter **Edit > Preferences > Add-ons** die ZIP-Datei über **Install from file** laden.
3. Das Add-on **Zusi-Lichtberechnung** aktivieren.

## Bedienung

1. Die 3D-Ansicht öffnen.
2. Über die Seitenleiste in den Reiter **Zusi** wechseln.
3. **Zusi-Lichtberechnung** anklicken.
4. Anschließend **Stunde** und **Jahreszeit** einstellen. Die Bedienelemente sind dieselben wie im 3D-Editor:
   - **Stunde:** `0` entspricht Mitternacht, `0,5` Mittag und `1` wieder Mitternacht.
   - **Jahreszeit:** `0` entspricht dem 1. Januar, `0,25` etwa dem 1. April, `0,5` dem 1. Juli und `1` dem 31. Dezember.

Die Einstellungen wirken sofort nach der Aktivierung der Lichtberechnung auf alle 3D-Ansichten.
Ein Zurückschalten auf die Blender-Standardwerte ist derzeit nicht implementiert.

## Hinweis

Die Lichtberechnung verändert die Viewport-Einstellungen und nicht die Lichtparameter für gerenderte Szenen.

Um maximale Farbtreue zu erreichen, wird die Farbverwaltung von Blender abgeschaltet (Einstellung "Raw").
Standardmäßig verwenden Texturen den Farbraum "sRGB" und werden falsch (zu dunkel) dargestellt, wenn das Add-on aktiv ist.
Das Add-on listet diese auf und bietet an, per Knopfdruck alle Farbräume auf "Raw" zu setzen.
