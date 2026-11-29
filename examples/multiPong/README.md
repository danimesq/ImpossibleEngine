#🌈 multiPong

A small ImpossibleEngine reference project used to exercise the generic declarative-to-Rust compiler.

##🌈 Contents

- `project.ieproj`: canonical editable source index and versioned `editorModel`.
- `objectTypes/`: Ball, Court, Paddle, Score and MenuChoice descriptors.
- `layouts/`: Menu, HowToPlay and Game.
- `eventSheets/`: typed MenuEvents, HowToPlayEvents and GameEvents.
- `images/`: original SVG source art and explicit Atari 2600, NES and Commodore 64 variants.

The Event Sheets describe state transitions, numeric movement, paddle tracking, collisions, scoring and sound requests through typed values and operations. The Rust compiler does not infer gameplay from prose-like marker strings.

##🌈 Generate Rust

From the ImpossibleEngine repository root:

```sh
impossible export --project ./examples/multiPong/project.ieproj --target pc-modern
impossible export --project ./examples/multiPong/project.ieproj --target web-wasm
impossible export --project ./examples/multiPong/project.ieproj --target nintendo-3ds
impossible export --project ./examples/multiPong/project.ieproj --target atari-2600
```

Native, Web and Nintendo 3DS currently generate the same semantic Rust consumer crate under `build/exports/<target>/generated-rust`. The target selection is recorded in `export-manifest.json`; target-specific host entrypoints, final linking and packaging are still separate implementation stages. The generated crate depends on Foundation's generic `foundation-runtime`, never a Pong-specific Foundation crate.

The current compiler slice generates Event Sheet state/update logic and semantic beep requests. It does **not** yet lower object/layout rendering, texture decoding, all add-on ACEs, or target host entrypoints, so this is source generation rather than a playable binary export.

Atari produces `atari-2600-preflight.json` and source/asset inventory only. It does not produce a ROM. NES and Commodore 64 remain project profiles and art variants without executable backends.

##🌈 Reference and provenance

The project studies menu/AI/score flow from [2023 Pong in three tools](https://github.com/gustadimas/2023-pong-em-tres-ferramentas). No source code or art from that repository is bundled; the SVGs here are original.
