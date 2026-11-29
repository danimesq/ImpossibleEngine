#🌈 multiPong: one declarative project, consumer-owned Rust

**Architecture decision (2026-11-29):** multiPong is an ImpossibleEngine sample project and compiler conformance fixture. It is not a built-in Foundation game. No per-game gameplay crate belongs in RustMultiConsoleFoundation.

##🌈 Ownership

- **ImpossibleEngine** owns the editable project.ieproj, indexed resources, typed Event Sheet semantics, compiler IR, diagnostics and Rust code generation.
- **Generated consumer crate** owns the project's state machine, gameplay rules, object updates, collision decisions, scoring and presentation intent.
- **RustMultiConsoleFoundation** owns reusable platform services, host adapters, capability reporting, target toolchains and packaging.
- **Target backends** map generic runtime services to SDL3, Web APIs, Horizon services and other platform APIs.

The Foundation must not know that a consumer is Pong, Flappy Madruga, Street Chaves or any other named game. Adding a new game must not add a game-specific crate, game rules, menu implementation, CPU opponent or score logic to the Foundation workspace.

##🌈 Compiler pipeline

Project source and indexed resources → validation → typed nodes → canonical IR → Rust consumer crate → Foundation host/target link → package.

The current compiler PR implements an initial slice: it validates typed Event Sheet JSON and generates consumer-owned Rust for scalar state, source-frame events, comparisons, arithmetic, selected generic state actions and semantic beep requests.

The canonical reusable typed IR layer is still planned. Object/instance storage, layout rendering, draw-command generation, texture decoding, the full add-on ACE catalogue, target entrypoints, final linking and packaging are also unfinished. The generated sample is source code, not yet a playable Native, Web or 3DS binary.

Unsupported actions and expressions must fail with diagnostics. They must never be translated from prose-like marker strings, silently ignored or routed to a Pong-specific fallback. Fixed-step execution is rejected until an actual deterministic scheduler and input-edge handling exist.

##🌈 What multiPong should exercise

Pong is a useful small compiler conformance project because it can exercise multiple layouts, layout-start events, menu state, keyboard/controller input, scalar state, numeric expressions, paddle movement, bounded CPU tracking, ball integration, collision conditions, score updates, win conditions, sound intents, logical objects and target-specific asset variants.

Those behaviors belong in the authored project and the Rust code generated from it. The Foundation consumes generic draw/input/audio/resource operations and provides the device-facing implementations.

##🌈 Target responsibilities

| Target | Consumer responsibility | Foundation responsibility | Current export status |
|---|---|---|---|
| Native desktop | Compiled gameplay/state and render intent | SDL3 window, normalized input, presentation, audio | Rust source generated; executable host integration pending |
| WebAssembly | Same semantic Rust consumer | Canvas 2D/WebAudio host and Web packaging | Rust source generated; browser app entrypoint/bundle pending |
| Nintendo 3DS | Same Rust consumer compiled for Horizon | Dual-screen host, input/audio/display services and package tooling | Rust source generated; consumer entrypoint/final 3DSX integration pending |
| Atari 2600 | Future target lowering to a TIA-aware ROM representation | Reusable target tooling/build orchestration and packaging where applicable | Asset preflight only; no ROM or cycle-verified kernel |
| NES | Future NES-specific lowering | Target build/packaging adapters when implemented | Profiles and asset variants only |
| Commodore 64 | Future VIC-II/SID/6510 lowering | Target build/packaging adapters when implemented | Profiles and asset variants only |

A Rust runtime cannot simply be compiled for hardware that does not execute Rust. Retro-console support therefore needs target-specific compiler lowerings; it must not pretend that SDL, Web or Horizon APIs exist on those machines.

##🌈 Atari 2600 constraints

Atari 2600 does not provide a conventional framebuffer or tilemap. A future backend must reason about TIA player/missile/ball/playfield objects, scanline timing, WSYNC, VBLANK/overscan, the 128-byte RAM budget, ROM layout, NTSC/PAL timing and palette constraints.

The authoring workflow should remain declarative: users create objects, sprites, animation and gameplay rules. They should not manually schedule each scanline or write TIA register sequences. A backend may use tested assembly kernels internally, but it must report impossible scenes and resource pressure instead of silently dropping objects or corrupting rendering.

The external pong2600_rust repository is a useful host-side Rust ROM-generator research reference, not a portable runtime and not a drop-in backend. Verify licensing and toolchain compatibility before considering reuse.

##🌈 Validation gates

Keep these evidence categories separate:

1. Project index and resource validation.
2. Event Sheet semantic validation and unsupported-node diagnostics.
3. Deterministic Rust source generation.
4. Generated consumer compilation against the public Foundation API.
5. Native/Web/3DS target entrypoint and final link.
6. Emulator execution and interactive gameplay.
7. Physical-device testing.
8. Final package validation.

Passing cargo check proves only that generated Rust source compiles against the selected Foundation revision. It does not prove that the game renders correctly, responds to input, plays audio or launches on a target.

##🌈 Non-goals

- No foundation-multipong crate.
- No game-specific gameplay implementation in Foundation.
- No project-name/game-ID dispatch in the compiler.
- No fake fixed-tick semantics.
- No claim that Atari preflight is a ROM build.
- No claim of full Construct compatibility from a partial Event Sheet compiler.
