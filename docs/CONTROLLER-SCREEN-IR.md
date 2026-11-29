# Controller Screen IR (initial contract)

Controller Screens are project-authored resources, not AirConsole-owned UI. They are
kept separate from Main Screen layouts and from gameplay code. Each widget maps
touch/pointer interaction to one or more logical action IDs. Adapters for AirConsole,
Nintendo 3DS and Nintendo DS consume this same normalized source.

## Version 1 JSON

```json
{
  "format": "impossible-controller-screen",
  "version": 1,
  "name": "Player Controller",
  "designResolution": { "width": 320, "height": 240 },
  "widgets": [
    {
      "id": "left",
      "type": "button",
      "rect": { "x": 0.02, "y": 0.68, "width": 0.22, "height": 0.28 },
      "actions": ["MOVE_LEFT"]
    },
    {
      "id": "right",
      "type": "button",
      "rect": { "x": 0.26, "y": 0.68, "width": 0.22, "height": 0.28 },
      "actions": ["MOVE_RIGHT"]
    },
    {
      "id": "jump",
      "type": "button",
      "rect": { "x": 0.72, "y": 0.68, "width": 0.26, "height": 0.28 },
      "actions": ["JUMP"]
    }
  ]
}
```

## Contract and validation

- Geometry uses normalized `[0,1]` coordinates. Platform display dimensions are applied
  only by the adapter, avoiding hard-coded DS/3DS pixels in authoring data.
- `designResolution` records editor preview proportions and does not change runtime
  coordinate conversion.
- `id` is unique within the screen and stable across edits.
- `actions` are logical identifiers; they are not physical button names, socket
  messages, or platform SDK codes.
- Widget kinds currently recognized by the source parser: `button`, `dpad`,
  `joystick`, `gesture-area`. A parser recognizes these kinds, not a claim that all
  adapters already render or emulate every kind.
- V1 has one contact per widget interaction. DS and 3DS hardware remain single-touch;
  no multitouch semantics are promised.
- Target validation should report unsupported widget/gesture features as diagnostics.
  It must not silently drop a widget or change an action.

The initial IR parser is independent of GTK and the export pipeline. Project indexing,
editor tooling, target adapters, transport, and export packaging will be separate follow-up
slices.
