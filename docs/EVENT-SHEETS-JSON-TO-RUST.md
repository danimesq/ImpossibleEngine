#🌈 Event Sheets → IR → Rust

##🌈 Compiler ownership

ImpossibleEngine owns project parsing, schema/version validation, semantic analysis, the typed intermediate representation (IR), diagnostics and Rust code generation. It must not delegate Event Sheet interpretation to RustMultiConsoleFoundation.

The intended compiler pipeline is:

`project.ieproj + indexed resources → validated typed nodes → canonical compiler IR → Rust consumer crate`

The current PR implements the first executable compiler slice by validating the typed Event Sheet JSON and lowering its supported nodes to Rust. A separate, stable canonical IR layer is an explicit next compiler stage; this PR must not claim that the complete IR architecture or all project semantics are already implemented.

The generated Rust crate is a consumer-owned project artifact. It contains the project's compiled state transitions and game rules, and depends on Foundation only through the stable, game-agnostic `foundation-runtime` API.

Foundation owns input polling, time, presentation, audio dispatch, resources, platform hosts, capabilities, toolchains and packaging. It must not contain `foundation-multipong` or any other crate that implements a named consumer game.

##🌈 Current executable compiler slice

The first code generator currently lowers:

- `on_layout_start` and `every_tick` triggers for the supported `source_frame` execution contract;
- source-ordered events, declared action order and nested subevents;
- typed constant and state/input-path expressions;
- numeric add, subtract, multiply and divide expressions;
- equality and ordered comparisons, plus nested `all`, `any` and `not` conditions;
- generic state `set`, `add`, `set_x`, `approach` and `set_animation` actions;
- semantic beep requests through Foundation's `AudioRequest`.

Unknown expressions, conditions and actions fail with a compiler diagnostic. They are never converted into magic strings, silently ignored, or dispatched to a game-specific fallback. The `fixed` tick contract is part of the source schema but is deliberately rejected by this code generator until a deterministic fixed-step scheduler exists; it is not silently treated as a source-frame update.

The generated crate is the same for Native, Web and Nintendo 3DS at the semantic layer. The selected target is recorded in the export manifest and later determines the Foundation host, target lowering, linker and packaging pipeline.

##🌈 Explicitly incomplete

This slice is not the complete Construct-compatible compiler and does not yet produce a ready-to-run game binary. The following stages remain separate work:

1. A canonical reusable typed IR layer between parsed Event Sheet JSON and code generation.
2. Object/instance storage, layout rendering, draw-command generation and texture decoding.
3. The remaining built-in plugin/behavior/effect ACE semantics and third-party add-on compiler contracts.
4. Deterministic fixed-step scheduling and its input-edge semantics.
5. Target entrypoint templates that bind the generated consumer to Native SDL3, Web Canvas/WebAudio and Nintendo 3DS hosts.
6. Final target linking and Foundation packaging orchestration.
7. Retro-console lowering for Atari 2600 TIA, NES PPU/APU and Commodore 64 VIC-II/SID.

An export is therefore reported as `source-generated`, not `built`, until a target-specific executable or package is actually produced. Atari 2600 remains `preflight-only` until its TIA backend exists.

##🌈 Genericity requirements

- The compiler may not branch on project name, game ID, example path, or a hard-coded game package.
- A new game must be expressible as project data plus supported declarative operations; it must not require a new Foundation crate.
- Platform profiles affect asset/resource lowering and target constraints, not the meaning of gameplay events.
- Runtime behavior that cannot be represented in the implemented typed node subset must be reported as unsupported until a typed semantic contract and tests exist.
- The compiler must reject a declared execution mode whose scheduling semantics it does not implement.
- Code generation must be deterministic for a fixed project, compiler version and target profile.
