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

## Shared Foundation architecture

**All three exporters use RustMultiConsoleFoundation.** ImpossibleEngine owns the editor experience, project model and exporter selection UI; it must not grow three independent build/packaging implementations.

Each exporter is a thin target-selection and configuration adapter over Foundation APIs. Shared orchestration, compilation, runtime integration, resource staging and packaging capabilities belong in the Foundation. Target-specific differences are implemented behind Foundation's platform abstractions and target backends, not as competing pipelines inside ImpossibleEngine.

The current Foundation workspace provides these relevant building blocks:

- `foundation-runtime`: shared runtime API, native SDL3 host and browser Canvas 2D + WebAudio host.
- `foundation-packaging`: Foundation-owned packaging CLI/library, including the Cargo Packager adapter and source-driven WebAssembly build command.
- `foundation-platform-3ds`: Nintendo 3DS Horizon platform backend.

The exporter mapping is therefore:

| ImpossibleEngine exporter | Foundation integration direction |
|---|---|
| Desktop x64 | Foundation native runtime and packaging APIs, with the selected x64 target/toolchain and package format configured through Foundation. |
| Web | Foundation WebAssembly build pipeline, browser runtime and web packaging/staging APIs. |
| Nintendo 3DS | Foundation 3DS platform backend and its Rust3DS cross-build/package workflow. |

A shared Foundation does **not** mean that every target uses identical compiler flags, runtime hosts or packaging tools. It means the common contracts and orchestration live in one reusable project, while target-specific implementations remain inside Foundation.

## Interaction

Clicking any exporter closes the picker and displays an informational notice that the selected exporter is not implemented yet. The notice explicitly says no files were exported. No compiler, packaging tool or build pipeline is invoked by this mockup.

## Future boundary

The current UI metadata is presentation-only, not a functioning exporter registry or Foundation integration. Future work should replace the placeholder notice with a capability/configuration step and then invoke the appropriate Foundation API. The UI must report missing toolchains, unsupported capabilities and packaging prerequisites clearly; it must never silently substitute another target or claim that a build succeeded.
