#🌈 Built-in Pong: shared game contract and Atari 2600 export

Status: architecture and implementation plan, 29 November 2026. This document does not claim that the Atari 2600 compiler, a Pong ROM, or a game-level 3DS/Web/native build has already been implemented or validated.

##🌈 Objective

Make the ImpossibleEngine Pong reference project a single authored game that can be built through RustMultiConsoleFoundation for the existing modern paths and for the Atari 2600:

- Native desktop.
- WebAssembly / browser.
- Nintendo 3DS through the Foundation's 3DS platform and packaging path.
- Atari 2600 as a generated cartridge ROM.

The author should describe gameplay, sprites, animation, input, audio intent and target-friendly asset variants. She should not write TIA register sequences, hand-time each scanline, or manually emit 6502 opcodes. Foundation target compilers own those details.

NES and Commodore 64 are also in the intended console scope. They are separate target backends, not aliases for the Atari implementation.

##🌈 Repository-state audit

The checked ImpossibleEngine main branch currently contains the project model, add-on catalogue and architecture/export plans, but no tracked runnable Pong project or dedicated Pong source. Its README explicitly describes the built-in add-on catalogue as specifications rather than executable runtime support. The Foundation's multiPong reference document records a decision and implementation plan, and explicitly says the game has not yet been implemented or validated.

This distinction matters: the work below defines the convergence and implementation contract. It must not be described as a completed port merely because the plans or target profiles exist. When a runnable Pong project is added or located in a later revision, that exact project should be the editor-facing source of truth rather than creating a parallel game with subtly different rules.

##🌈 One game, several target lowerings

Keep one stable, target-neutral game definition:

1. **Authoring project:** scenes, logical objects, properties, animations, Event Sheets, asset IDs and sparse target overrides stay in the ImpossibleEngine project.
2. **Semantic game IR:** normalize the Pong rules into deterministic game state, input actions, state transitions, collision intent, scoring and audio events. Keep this layer independent from GTK, SDL, browser APIs, 3DS SDKs and TIA registers.
3. **Resource/render IR:** describe logical render objects, source images, frame timing, dimensions, pivots, collision geometry, palette intent and optional target-specific variants. The IR expresses what is to be drawn, not a console's hardware register writes.
4. **Target analysis:** Foundation checks the chosen profile, resource budgets and backend feature coverage before code generation.
5. **Target lowering:** Foundation converts the semantic and resource IR into the implementation appropriate for the selected target.
6. **Build manifest and diagnostics:** record toolchain identity, asset transformations, resource budgets, generated artifacts, warnings, unsupported features and validation level.

The Foundation's built-in multiPong should become the conformance consumer for the same rules and fixtures. The ImpossibleEngine Pong project is the visual/editor-authored representation. Shared deterministic test vectors should prove that scoring, paddle movement, collision outcomes, resets and match-state transitions agree; do not maintain two unrelated games that merely share the name Pong.

##🌈 Preserve the existing Foundation paths

The Atari port must be additive. Do not replace the native, Web or 3DS route with the 6502 path, and do not make desktop or browser gameplay depend on Atari-specific constraints.

| Target | Intended execution/build path | Required preservation or validation |
|---|---|---|
| Native desktop | Platform-neutral game core plus Foundation native host | Keep existing native presentation and input behavior; add deterministic game-core tests |
| Web | Same game core plus Foundation WebAssembly/browser build path | Keep browser lifecycle, canvas sizing, input and audio policy inside the Web adapter |
| Nintendo 3DS | Same game core lowered to the Foundation 3DS platform adapter and existing packaging stages | Validate both display/input behavior and final .3dsx; CCI/CIA packaging remains a separate packaging step |
| Atari 2600 | New Foundation ROM-generation backend | Emit a validated NTSC ROM profile first; test in Stella and then on a compatible flash cartridge / physical console |
| NES | Future, independent NES backend | Own PPU/APU, mapper, memory, tile/sprite and cartridge decisions |
| Commodore 64 | Future, independent C64 backend | Own 6510 memory banking, VIC-II graphics, SID audio, CIA input and PRG/cartridge packaging decisions |

The Foundation already has platform code and packaging work for several paths, but that is not evidence that this particular Pong game has passed end-to-end tests on each target. Record game-level status separately from platform-adapter status.

##🌈 Atari 2600: author sprites, let the compiler schedule the beam

The Atari 2600 target cannot be treated as a small tilemap console. The TIA exposes a small set of player, missile, ball and playfield objects; there is no conventional framebuffer or general-purpose tilemap. A generic source sprite sheet therefore cannot simply be copied into VRAM.

The intended authoring workflow remains high-level:

- Import sprite frames and animation metadata normally.
- Mark logical objects as player, ball, playfield decoration or ordinary renderable object where that classification is useful.
- Supply optional Atari-specific image/palette variants when the source art cannot be represented acceptably.
- Declare conservative limits for simultaneously visible objects and desired visual priority.
- Let the Foundation asset compiler convert bitmaps and the render compiler map render intent onto TIA objects.

The Atari backend is responsible for:

- Converting source frames into TIA-compatible bit patterns and playfield data.
- Selecting P0/P1/ball/playfield representations and using missile objects only where valid.
- Scheduling object reuse or vertical multiplexing when the scene and timing budget permit it.
- Generating a pre-verified scanline kernel/template and the per-frame data tables it needs.
- Accounting for WSYNC, positioning, visible-line timing, VBLANK/overscan work, RAM allocation and ROM layout.
- Emitting actionable diagnostics when a requested scene cannot be represented within the selected profile.

A creator must not be asked to write one instruction sequence per scanline. The generated ROM still has to obey scanline timing, but the backend owns that responsibility through tested kernels, scheduling and code generation. It may use hand-tuned Assembly internally; that is an implementation detail, not an authoring requirement.

Automatic multiplexing is not a promise that arbitrary scenes fit. When scheduling cannot preserve the requested scene, the compiler must identify the affected objects/scanlines and offer specific choices: move objects, reduce simultaneous objects, simplify animation, select an Atari-specific variant, or use a different target profile. No silent dropping or visual corruption.

A conventional tile-count warning is inappropriate for Atari 2600. The profile should instead report TIA object pressure, playfield usage, color constraints, available RAM, ROM size, scanline scheduling feasibility and any multiplexing/flicker trade-off. Tile budgets remain relevant to other targets such as NES and C64 modes, but each backend defines its own resource model.

##🌈 Rust Atari Pong reference: reuse the lesson, not an unverified dependency

The external [sl4ureano/pong2600_rust](https://github.com/sl4ureano/pong2600_rust) repository is a useful technical case study. Its README describes a host-side Rust ROM generator: a small assembler emits 6502 opcodes, resolves labels/fixups, and writes a 4 KiB Atari 2600 NTSC ROM. Its source separates the assembler, TIA constants, scanline/game kernel, physics, audio, AI and lookup tables.

This demonstrates a viable compiler-tool shape: Rust can run on the development machine and generate a console-native ROM without requiring the Atari 2600 to execute the Foundation's modern runtime. The existing kernel is nevertheless explicitly TIA- and scanline-specific. It is not a portable game core or a drop-in renderer for Native, Web, 3DS, NES or C64.

Do not vendor or depend on that repository yet. Its README says MIT, but the inspected root tree has no LICENSE file and GitHub repository metadata reports no detected license. Its Cargo manifest also declares Rust edition 2026; the current official Rust editions reference lists 2015, 2018, 2021 and 2024. Confirm the author's actual licensing intent and make the source build with a supported, pinned toolchain before considering code reuse. Until then, use it as an architectural reference and implement the Foundation backend independently.

Reference implementation observations:

- The host-side assembler and label-fixup model are useful candidates for study.
- The TIA-specific kernel is the most important target boundary and must remain isolated from portable simulation.
- The game logic currently lives in emitted 6502 routines, so it should not be mistaken for a reusable Rust gameplay library.
- A successful source build, generated ROM and emulator/hardware run must be separately evidenced before calling the reference validated.

##🌈 Shared compiler responsibilities

Foundation should expose one build request and target capability report, while each backend implements its own lowering:

- Asset compiler: inspect source frames, deduplicate equivalent data where appropriate, quantize/remap palettes, encode target formats and preserve source provenance.
- Capability analyzer: compare scene needs with hardware limits and backend implementation status.
- Resource allocator: allocate target-specific RAM, ROM banks, VRAM, tile indices, sprite slots, palettes and audio channels.
- Render compiler: convert render intent into target-native commands, schedules, tables, kernels or draw lists.
- Game compiler/runtime adapter: preserve the portable game rules where feasible, and use a documented target implementation when the target cannot run the same runtime.
- Packaging stage: emit the target's real artifact format and a manifest describing the build.

For Atari 2600, an initial narrow vertical slice should target a documented NTSC 4 KiB profile and a deliberately modest Pong scene: two paddles, one ball, a playfield/court, a score display and minimal TIA audio. Additional cartridge sizes, bankswitching schemes, PAL timing and more complex asset profiles should be separate, tested increments.

##🌈 NES and Commodore 64 are not Atari variants

The fact that these systems share 6502-family ancestry does not make their video, audio, memory, cartridge or timing models interchangeable.

- **NES:** a dedicated 2A03/2A07 CPU/APU path plus PPU, OAM, palettes, nametables and mapper/cartridge behavior. A MOS-family Rust compiler is only one component of the solution.
- **Commodore 64:** a 6510-compatible CPU path plus VIC-II graphics, SID audio, CIA I/O and banked memory mapping. It needs its own screen/character/sprite and audio pipelines.
- **Atari 2600:** the 6507/TIA/RIOT model and scanline-driven rendering require a distinct resource scheduler and kernel generator.

Share semantic IR and appropriate assembler/toolchain infrastructure where technically justified. Do not share target register maps, graphics schedulers, sound drivers or packaging assumptions merely because the CPU families are related.

##🌈 Implementation sequence and acceptance gates

1. Locate or add the actual ImpossibleEngine Pong project fixture and document its current Native/Web/3DS execution routes. If no runnable source exists in the selected branch, create the minimal reference project before claiming a port.
2. Define the portable Pong core and deterministic golden tests for input, physics, collisions, scoring, reset and match-state transitions.
3. Make Foundation multiPong consume that core or the same generated semantic contract and tests.
4. Add the Atari 2600 target profile and capability/resource schema without marking it implemented.
5. Implement the Atari asset lowering and a small set of verified TIA kernel templates. The authoring project must not contain hand-authored per-scanline code.
6. Add the Atari ROM emitter/assembler behind the Foundation target interface. Keep any 6507-specific code out of Native/Web/3DS modules.
7. Build the reference Pong ROM, validate size/header/vector layout, run it in Stella, and record input, rendering, audio and timing results. Then validate on physical hardware where available.
8. Keep NES and C64 as independent follow-up backends with their own hardware profiles and conformance gates.
9. Run regression builds for Native, Web and 3DS whenever shared simulation, asset IR or build orchestration changes.

A target may be marked separately as planned, compiling, emulator-tested, hardware-tested or fully validated. A ROM file existing on disk is not proof of gameplay correctness.

##🌈 Related work

- [ImpossibleEngine retro-console targets and shared game IR](RETRO-CONSOLE-TARGETS-AND-SHARED-IR.md)
- [RustMultiConsoleFoundation multiPong reference and research](https://github.com/danimesq/RustMultiConsoleFoundation/blob/main/docs/builtin-multipong-reference.md)
- [Rust Atari 2600 Pong ROM generator reference](https://github.com/sl4ureano/pong2600_rust)
- [Rust MOS / LLVM-MOS](https://www.llvm-mos.org/wiki/Rust)
- [NES 2A03 reference](https://www.nesdev.org/wiki/2A03)
- [Commodore 64 memory map reference](https://github.com/bdgscotland/c64-kb/blob/main/docs/hardware/c64-memory-map.md)
