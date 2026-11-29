# 🌈 ImpossibleEngine

A cross-platform visual authoring environment built around Event Sheets,
platform-independent project data and an extensible add-on catalogue.

## 🌈 Editor

The desktop prototype uses GTK 3, PyGObject and GtkBuilder. The Python project
model, JSON persistence, add-on registry and authoring operations are kept
independent from GTK so they can also be used in automation.

## 🌈 Add-on catalogue

The built-in catalogue lives at `addons/builtin-v1.json` and is validated by
`impossible.addons`. Plugins, behaviors and effects expose typed Conditions,
Actions and Expressions with stable IDs, categories and picker metadata.
Current catalogue entries are specifications, not claims of executable runtime
support.

Third-party packages can be dropped into
`add-ons/<vendor>/<package>/addon.json`. The metadata loader checks the
manifest and entrypoint paths without executing package code.

See [docs/ADDON-SYSTEM.md](docs/ADDON-SYSTEM.md),
[docs/CLI.md](docs/CLI.md) and the
[Runtime implementation roadmap](docs/RUNTIME-IMPLEMENTATION-ROADMAP.md) for the
compiler/runtime backlog, RedoxOS portability investigation and RustPython migration plan.

## 🌈 Headless CLI

Install the project and use the same project model without opening GTK:

```sh
python3 -m pip install -e .
impossible --help
impossible addons list --kind behavior --format json
impossible addons show plugin.sprite
impossible addons add plugin.sprite --project ./MyProject.ieproj
impossible addons list --project ./MyProject.ieproj --format json
impossible events list --project ./MyProject.ieproj
impossible resources list --project ./MyProject.ieproj --kind event-sheet
impossible project validate --project ./MyProject.ieproj --format json
```

Running `impossible` with no arguments still opens the graphical editor.
Machine-readable JSON output is available for scripts and AI agents with
`--format json`.

Compile the included multiPong fixture to a consumer-owned Rust crate:

    impossible project validate --project ./examples/multiPong/project.ieproj --format json
    impossible assets list --project ./examples/multiPong/project.ieproj --format json
    impossible export --project ./examples/multiPong/project.ieproj --target pc-modern

ImpossibleEngine owns declarative project interpretation and Rust source
generation. The generated crate depends on Foundation's game-agnostic runtime;
Foundation owns platform services, target adapters and packaging. Native,
WebAssembly and Nintendo 3DS currently share the same generated semantic source,
but final target entrypoints, linking and packages are separate unfinished
stages. Atari 2600 emits a TIA asset preflight report only and does not generate
a ROM. See docs/EVENT-SHEETS-JSON-TO-RUST.md.

## 🌈 Tests

```sh
python3 -m compileall -q impossible tests
python3 -m unittest discover -s tests -v
```

## 🌈 Architecture

GUI and CLI share the toolkit-independent operations in
`impossible.operations`. Add-on selection is stored in the project `usedAddons`
field. The CLI does not introduce a second project model or a parallel add-on
registry.

## 🌈 Bevy research

See [Bevy integration and Rust editor options](docs/BEVY-INTEGRATION-AND-RUST-EDITOR.md)
for two independent, compatible proposals: an optional Bevy ECS/2D/3D runtime
and a possible Rust + Bevy UI editor. This is an architectural investigation,
not an implementation or a commitment to remove GTK.

## 🌈 Console project exports

See [Nintendo 3DS project export and runtime plan](docs/NINTENDO-3DS-EXPORT-PLAN.md) for the proposed route from validated Event Sheet/project data through the compiled Rust runtime and RustMultiConsoleFoundation to a homebrew `.3dsx`. The desktop editor remains a desktop authoring tool; this does not propose porting GTK or Python to the 3DS.

See [multiPong: one declarative project, consumer-owned Rust](docs/BUILTIN-PONG-MULTITARGET-PLAN.md) for the multi-target architecture and [examples/multiPong/README.md](examples/multiPong/README.md) for the .ieproj fixture. The current compiler generates an initial slice of consumer-owned Rust source for Native, Web and 3DS; it does not yet produce playable binaries. Atari produces a clearly labelled asset preflight only. NES and Commodore 64 have separate profiles and art variants, not implemented exporters.


## 🌈 Compiler boundary

ImpossibleEngine owns the generic Event Sheet compiler and Rust code generation. Generated projects are consumer-owned crates that depend on Foundation's game-agnostic runtime, not Foundation game-specific crates. See [Event Sheets to IR to Rust](docs/EVENT-SHEETS-JSON-TO-RUST.md) for the implemented compiler slice and explicit remaining stages.

## 🌈 Website & documentation

- **[ImpossibleEngine website](https://gamlr.github.io/ImpossibleEngineSite/)** — the project introduction and its **The Post-AI game engine** positioning.
- **[ImpossibleEngine Documentation](https://github.com/danimesq/ImpossibleEngineDocs)** — the MkDocs handbook covering setup, architecture, Event Sheet compilation, Foundation integration, exports, platform status, and contribution workflow.

The documentation is maintained separately from the engine source so architecture and platform contracts can be reviewed and evolved independently.
