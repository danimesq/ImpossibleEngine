# Retro-console targets and shared game IR

Status: architectural proposal, 28 November 2026.

## Objective

ImpossibleEngine should let creators author a game once in a coherent editor
and project model, then target multiple platforms through explicit capability
profiles and specialized backends.

The editor, project format, scene model, Event Sheets, add-on descriptors and
game semantics should not be tied to a specific graphics API or console CPU.
A target backend lowers the project's portable meaning into platform-specific
assets, code and runtime requirements.

The Sega Master System is a valuable constrained 8-bit target because the
Street Chaves SMS project provides a real game/ROM, documented hardware
behavior, asset formats and an incremental Rust migration. Atari 2600, NES
and Commodore 64 are also in scope, but each needs its own verified graphics,
audio, memory and output pipeline. Mega Drive, Nintendo 3DS and modern targets
reuse the authoring model while retaining their own execution models.

This document describes a future architecture. It does not claim that SMS,
Mega Drive, Atari 2600, NES or Commodore 64 code generation is currently
implemented in ImpossibleEngine.

## Responsibilities and boundaries

ImpossibleEngine owns:

- project authoring and editing experience;
- scenes, objects, components and logical identity;
- Event Sheets and gameplay semantics;
- add-on/plugin metadata and typed ACE contracts;
- asset references, source metadata and target-specific variants;
- a versioned, serializable intermediate representation (IR);
- target selection, feature diagnostics and build requests;
- editor preview integration and debugging UX.

RustMultiConsoleFoundation owns:

- concrete platform SDKs and runtime adapters;
- target hardware profiles and verified capability data;
- asset conversion and target-specific packers;
- compilers, assemblers, linkers and ROM/image packaging;
- platform emulators or verification harness integration;
- reproducible build orchestration and target conformance tests.

The SMS repository remains independently buildable and is the first
real-world compatibility reference. ImpossibleEngine must not become a
required dependency for the current SMS ROM build, nor should the editor
implement the SMS emulator, mapper or low-level VDP/PSG drivers.

## Shared project model versus backend implementation

Keep the current editor shell replaceable. GTK/Python, a future Rust/Bevy
editor, and CLI tooling should consume the same project model and compiler
contracts rather than owning game semantics in widgets.

The project model should preserve stable IDs and represent:

- scenes and scene transitions;
- entities/objects and component data;
- transforms and coordinate conventions;
- animation states, timelines and events;
- collision/hitbox/hurtbox descriptions;
- input actions and bindings;
- audio/music intent and references;
- asset identities, variants and import metadata;
- scripts, Event Sheets and add-on references;
- target profiles, budgets and sparse target overrides.

The IR is a compiler-facing representation, not a mirror of one backend's
runtime structs. It should be versioned, deterministic to serialize, and
capable of preserving unknown optional metadata for forward compatibility.

## Proposed IR layers

Avoid one giant target-agnostic schema that tries to pretend all hardware is
equivalent. Use layered IR:

1. **Authoring/project IR:** scenes, logical entities, components, assets,
   event graphs and editor metadata.
2. **Semantic/game IR:** normalized gameplay operations, state transitions,
   deterministic update order, input intent and animation/audio events.
3. **Resource IR:** logical assets, source provenance, frame timing, palette
   metadata, tile maps, audio event descriptions and target variants.
4. **Target-lowered IR:** backend-specific instructions/resources after
   capability checks and transformations.
5. **Build manifest:** toolchain versions, profile IDs, input hashes, generated
   files, budgets, diagnostics and output hashes.

The first two layers should be as portable as practical. Resource IR preserves
logical asset identity while allowing separate modern and console variants.
Target-lowered IR may contain SMS-specific tile indices, bank addresses or
PSG events; these details must not leak back into the authoring model.

## Target profiles and capability diagnostics

A project selects a target profile such as:

- modern native;
- WebAssembly;
- Nintendo 3DS;
- Sega Master System;
- Sega Mega Drive;
- Atari 2600;
- Nintendo Entertainment System (NES);
- Commodore 64.

These profiles are not interchangeable. In particular, Atari 2600 needs a
TIA/RIOT scanline-aware renderer and ROM generator; NES needs a PPU/APU and
mapper-aware pipeline; Commodore 64 needs a 6510/VIC-II/SID/CIA-aware pipeline.
A shared 6502-family toolchain may help with code generation, but it does not
provide the target-specific display, audio, memory or packaging layers.

A profile describes the execution model, CPU/ABI, memory budgets, display,
graphics, audio, input, storage, artifact format and supported runtime
features. Hardware limits must be sourced from manuals, validated SDK
documentation or measurements. Unknown values stay unknown.

Separate three concepts:

- **hardware limit:** a property of the actual target hardware;
- **project budget:** a conservative limit selected for this game/build;
- **backend status:** whether the current toolchain implementation supports
  the feature.

Diagnostics should explain the difference. A game may be within the hardware
limit but still blocked because the backend has not implemented a conversion
or runtime service.

When a feature is unavailable, the editor/compiler should:
1. identify the exact object, behavior, event or asset affected;
2. explain the target capability gap;
3. offer a documented fallback if one preserves acceptable semantics;
4. otherwise produce an actionable build error;
5. never silently discard a source construct or claim success.

The existing platform-variant model remains relevant: logical assets and
objects keep stable IDs, while target variants and sparse overrides provide
specific graphics, collision, animation, palette and rendering settings.

## SMS as the first constrained target

The Master System profile needs verified descriptions of:

- Z80 execution and calling convention;
- ROM mapper and bank layout;
- fixed RAM and stack budgets;
- VDP display modes, VRAM, CRAM, tiles, name tables and sprites;
- controller ports and input sampling;
- PSG audio and timing;
- cartridge header and ROM artifact format;
- interrupt and frame-timing policy.

For graphics, the resource pipeline must understand SMS 8x8 tiles, 4bpp planar
encoding, palette constraints, tile deduplication, background/sprite
composition, per-line sprite limits and VRAM placement.

For audio, the portable project should express musical/effect intent. The SMS
lowering pass may generate PSG-compatible patterns and register/event streams.
Modern audio assets remain separate target variants. A sample-based effect may
need a designed PSG approximation or an explicit unsupported diagnostic.

For gameplay, only semantics that can be represented and validated on the
target should be lowered. The SMS backend must not silently substitute
unbounded floating-point physics, dynamic allocation or modern host services
for constrained hardware behavior.

## Atari 2600, NES and Commodore 64

These three targets belong in the same high-level authoring family but must
have independent lowering passes. Atari 2600 is especially unusual: the TIA
has no conventional framebuffer or tilemap, so the Foundation must generate
and validate scanline kernels and TIA object schedules from render intent.
The ImpossibleEngine author supplies logical sprites and target variants,
not hand-written scanline code. NES and Commodore 64 have different graphics
and audio chips and must not inherit the Atari renderer.

See [Built-in Pong: shared game contract and Atari 2600 export](BUILTIN-PONG-MULTITARGET-PLAN.md)
for the first proposed vertical slice and its current implementation-status
audit.

## Mega Drive and modern targets

The same editor and high-level IR can support Mega Drive and modern platforms,
but the backends are not interchangeable.

Mega Drive requires its own verified CPU/runtime, VDP, memory map, cartridge
layout, audio devices, controller interface, asset conversion and linker
strategy. It must not inherit SMS-specific assumptions such as the Z80 as the
main CPU or SMS palette/tile rules.

Modern native and WebAssembly backends can retain richer rendering, audio,
memory and host-service features. They should still consume the same stable
project/semantic model and expose their own capability reports.

## Preview and debugging

The editor may eventually provide a target preview through a Foundation
runtime/emulator adapter. For SMS, this could show the actual target output
while exposing editor-level inspection data where instrumentation is
available:

- current scene/entity and logical IDs;
- game-state and animation transitions;
- input actions;
- target memory/bank diagnostics;
- asset and palette mapping;
- build warnings and unsupported features.

The emulator itself belongs to the Foundation or a separately integrated
emulator project, not inside the editor's project semantics. Preview must
distinguish instrumented simulation from execution on physical hardware.

## CLI and automation

The CLI should expose the same project and build operations as the GUI:
inspect targets, list capabilities, validate a project, report unsupported
features, convert assets, build an artifact, run conformance tests and emit
machine-readable diagnostics.

This keeps the engine usable by CI and AI-driven workflows without requiring
GUI automation. GUI and CLI must call the same project/compiler services.

## Relationship with the other repositories

- **StreetChavesRust:** modern implementation and a consumer/reference for
  shared game semantics and source asset metadata. It should not depend on the
  SMS toolchain to build its modern targets.
- **Street Chaves SMS:** independent existing ROM and incremental Rust-to-Z80
  proof project. It must continue building without ImpossibleEngine.
- **RustMultiConsoleFoundation:** owns target profiles, SDKs, runtime adapters,
  asset converters, toolchains, backend implementations and validation.
- **ImpossibleEngine:** owns authoring, project semantics, IR and developer
  experience.

The long-term flow is:

```text
ImpossibleEngine editor / CLI
          |
          v
Project model + versioned IR
          |
          v
Target selection + capability analysis
          |
          v
RustMultiConsoleFoundation
   |          |          |
   v          v          v
 SMS       Mega Drive   Modern/Web
 backend    backend     backends
   |          |          |
   v          v          v
 ROM       ROM/image   executable
```

The Foundation is a service/library boundary, not a requirement that all
projects share one monolithic runtime. Backends can be selected and built
independently.

## Migration plan

1. Document the project/IR boundaries and target capability schema.
2. Keep the existing project format stable; add versioned target metadata
   without breaking older projects.
3. Define a minimal semantic IR for entities, transforms, input, animation and
   deterministic events.
4. Define a backend interface and diagnostics contract without claiming an
   SMS backend exists.
5. Add a read-only SMS target profile backed by verified facts from the SMS
   repository and hardware documentation.
6. Add Atari 2600, NES and Commodore 64 as separate read-only profiles, each
   backed by its own hardware and toolchain research.
7. Prototype target-specific asset validation and preview using Foundation
   tooling.
8. Integrate each console build only after the Foundation can independently
   build and validate a real target artifact.
9. Add Mega Drive after its own hardware and toolchain research, not by
   copying the SMS backend.

## Acceptance criteria

- The GUI, CLI and future Rust/Bevy editor share one project model.
- Project/semantic IR is versioned and independent of GTK, Bevy and backend
  implementation details.
- Target-specific assets retain stable logical IDs and explicit variants.
- Capability gaps produce actionable diagnostics; nothing disappears silently.
- A target backend can be tested without launching the editor.
- The SMS project remains independently buildable.
- A genuine SMS ROM is only advertised as supported after emulator/hardware
  execution and regression evidence.
- Mega Drive and modern targets reuse the architecture, not one another's
  hardware assumptions.

## Related documents

- [ImpossibleEngine architecture](ARCHITECTURE.md)
- [Platform-specific asset and object variants](PLATFORM-VARIANTS.md)
- [CLI contract](CLI.md)
- [Bevy integration and Rust editor strategy](BEVY-INTEGRATION-AND-RUST-EDITOR.md)
- [Foundation SMS/Z80 backend plan](https://github.com/danimesq/RustMultiConsoleFoundation/blob/main/docs/sms-z80-backend-and-multiconsole-toolchains.md)
- [SMS repository Rust migration](https://github.com/danimesq/street-chaves-hack-sms/blob/main/docs/RUST-PORT-PLAN.md)
