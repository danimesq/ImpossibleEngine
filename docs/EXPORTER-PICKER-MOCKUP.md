# Exporter picker mockup

## Purpose

Add an Export project entry point to the editor, using the platform-picker interaction pattern documented in Construct 2. This is an ImpossibleEngine-native UI mockup, not a port of Construct code or assets.

## Exporters

| Name | Stable ID | Icon |
|---|---|---|
| Desktop x64 | desktop-x64 | computer-symbolic |
| Web | web | applications-internet-symbolic |
| Nintendo 3DS | nintendo-3ds | applications-games-symbolic |

Each exporter has a user-facing name, icon and short description. The picker is available from Home > Build > Export and File > Export project.

## Interaction

Clicking any exporter closes the picker and displays an informational notice that the selected exporter is not implemented yet. The notice explicitly says no files were exported. No compiler, packaging tool or build pipeline is invoked.

## Future boundary

This metadata is presentation-only, not a functioning exporter registry. Web/WASM and Nintendo 3DS packaging remain separate target pipelines; the 3DS direction follows the existing Rust runtime and RustMultiConsoleFoundation plan. Desktop x64 must report unsupported capabilities rather than silently substituting another target.
