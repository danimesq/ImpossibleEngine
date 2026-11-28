# 🌈 Nintendo 3DS project export and runtime plan

**Status:** documentation-only export proposal; no 3DS exporter/runtime is implemented by this document.  
**Date:** 2026-11-28

## 🌈 1. Decision: export projects, do not port the editor

Nintendo 3DS is a target for compiled ImpossibleEngine projects, not for the desktop authoring editor.

The current editor uses Python, GTK 3, PyGObject and GtkBuilder. Keep those authoring tools, the headless CLI, project model, JSON persistence and add-on catalogue on their existing supported host platforms. A 3DS build should contain only the selected project's compiled runtime, required data and target assets.

The intended pipeline:

```text
ImpossibleEngine project (layouts, objects, Event Sheets, resources)
                            |
                            v
              validation + typed, versioned IR
                            |
                            v
             compiled ImpossibleEngine runtime
                            |
                            v
                 Foundation neutral API
                            |
                            v
             Foundation Nintendo 3DS backend
                            |
                            v
                      homebrew .3dsx
```

ImpossibleEngine owns project semantics, compiler/IR, ACE execution, object state, scene composition and project-specific assets. RustMultiConsoleFoundation owns the reusable platform host, hardware adapters, capabilities, graphics/audio/input/storage services and target packaging. Foundation must not depend on ImpossibleEngine.

## 🌈 2. What is and is not on the console

The initial 3DS project package should not contain:
- CPython or GTK/PyGObject/GtkBuilder;
- the desktop editor ribbon, hierarchy, property inspector or Event Sheet authoring UI;
- the Python CLI or authoring operations;
- RustPython as a mandatory on-device interpreter;
- a dynamic loader for arbitrary third-party native Rust add-ons;
- direct ctru-rs/libctru/citro3d calls in project-generated code.

The editor remains the place to author and validate projects. RustPython migration is a separate host/editor runtime investigation; it is not necessary for a statically compiled Rust game package. A future Rust + Bevy editor remains a desktop frontend decision, not a handheld-editor requirement.

## 🌈 3. Compiler and executable runtime boundary

Preserve the project format and the planned generic compiler path:

```text
Project JSON + Event Sheets + add-on metadata
                   |
                   v
      validation and typed/versioned IR
                   |
                   v
       compiled project/runtime package
                   |
                   v
       Foundation host contract + backend
```

Event Sheets are authoring semantics, not a renderer DSL. Replacing a custom rendering DSL with Bevy or a Foundation renderer does not remove Event Sheets, project data, typed IR or compiler ordering semantics.

For a 3DS export:
- compile supported project/runtime code for `armv6k-nintendo-3ds`;
- link the Foundation 3DS host;
- lower only ACEs and project features that have actual runtime implementations;
- reject unsupported features or emit explicit build diagnostics; never silently omit them;
- preserve ordered events, triggers, waits, timers and asynchronous completion semantics;
- keep platform APIs out of generated project code;
- produce a reproducible homebrew `.3dsx` package first.

The current Flappy Madruga vertical slice is project-specific. It is not proof that the universal Event Sheet compiler, all catalogue ACEs or all add-ons execute. A 3DS export must report exactly which project/runtime features are supported.

## 🌈 4. Foundation contract and multi-display projects

Use Foundation as the sole hardware boundary. ImpossibleEngine should not implement a parallel 3DS host.

The target exposes two physical displays:

| Display | Native dimensions | Candidate project use |
|---|---:|---|
| Top | 400 × 240 | Main game scene, 2D/3D view and primary HUD |
| Bottom | 320 × 240 | Inventory, minimap, secondary status, touch controls, tool palette or alternate view |

The lower-screen pointer/touch input must retain its display identity and display-local coordinates. Optional top-screen stereoscopic views are not a second physical display. Capability detection must be performed by Foundation.

The generic project format must not assume all targets have two displays. Add optional, versioned presentation metadata only after the display contract is defined. Candidate metadata:
- logical display role IDs such as `primary`, `secondary`;
- preferred content/layout per role;
- touch-interaction regions with semantic action IDs;
- per-display logical coordinate spaces and scaling rules;
- fallback composition for one-display platforms;
- optional stereo/motion/camera feature requests.

Projects remain valid on single-display systems. The runtime chooses a supported layout using Foundation capabilities and the project's declared fallback. Do not put hardware framebuffers, ctru types or model-specific button IDs in the portable project file.

## 🌈 5. 3DS-specific project opportunities

Possible future project features, all capability-gated:

- **Dual-screen layouts:** gameplay on top, inventory/map/status/secondary tool panel below.
- **Touchscreen:** direct manipulation, palette selection, inventory and menus; no essential action may be touch-only when the same project targets physical-button-only devices.
- **Stereoscopic top display:** optional depth presentation; never require 3D for gameplay or place critical text at uncomfortable depth.
- **Motion sensors:** optional tilt/gesture interactions, not a default replacement for analog controls.
- **Camera/AR:** opt-in capture-based project experiences; no implicit image upload or persistence.
- **Microphone:** optional audio-reactive interactions; do not assume robust speech recognition.
- **Local wireless:** optional local multiplayer/data exchange if Foundation implements it.
- **StreetPass-inspired records:** a later local exchange experiment, never a cloud/online dependency.

Nintendo discontinued internet-dependent online features for 3DS software on 2024-04-08. Nintendo's support page says StreetPass local communication remains available while SpotPass features relying on online communication no longer do. Do not design a 3DS export around official online leaderboards, matchmaking, cloud saves or SpotPass delivery.

Reference: [Nintendo support announcement (Portuguese)](https://pt-americas-support.nintendo.com/app/answers/detail/a_id/63230/p/605/c/950).

## 🌈 6. Export profile and build diagnostics

A future export profile could be represented as an ImpossibleEngine build target, for example `nintendo-3ds-homebrew`, with:
- selected project/runtime feature set;
- Foundation target/backend version requirement;
- supported/required capability list;
- display layout and fallback declarations;
- asset conversion profile and manifest;
- selected native package format (`.3dsx` initially);
- compiler/toolchain version and reproducible build metadata.

At build time:
1. Validate project schema and resource references.
2. Resolve add-ons and ensure every used ACE has an available compiled/runtime implementation.
3. Check target capabilities and reject unmet hard requirements.
4. Produce an explicit warning for optional features that will be disabled.
5. Compile project logic and link Foundation.
6. Convert/stage target assets and versioned manifests.
7. Package the homebrew executable.
8. Emit a machine-readable report with included, disabled and unsupported features, source revision, tool versions and artifact hashes.

Do not silently downgrade project semantics. A project requiring an unavailable touch display or a specific ACE should fail validation unless it declares a valid fallback.

## 🌈 7. Bevy and RustPython boundaries

Bevy remains an optional execution/runtime integration, not a required 3DS renderer. A headless Bevy ECS/runtime profile may be evaluated independently, but the 3DS presentation host initially uses Foundation's native PICA200 renderer. Do not assume wgpu, desktop windowing or Bevy UI support on 3DS.

RustPython remains a possible host/editor runtime migration. The 3DS export should compile project logic to native Rust and must not require CPython, RustPython or Python bytecode at runtime.

## 🌈 8. Implementation sequence

1. Complete and validate Foundation's minimal 3DS executable and dual-display backend.
2. Add a small ImpossibleEngine project-export fixture with only verified runtime features.
3. Add 3DS target and capability validation to the exporter.
4. Compile the fixture to `.3dsx` using Foundation's build/package integration.
5. Render distinct content on top and bottom displays; route touchscreen input.
6. Test the same project's single-display fallback on an existing desktop/browser host.
7. Expand ACEs, assets and optional 3DS capabilities one validated vertical slice at a time.

## 🌈 9. Acceptance criteria

A 3DS export is **experimental** when a minimal compiled project boots and renders on both displays through Foundation.

It may be called **implemented** only when:
- the build is reproducible from pinned tools;
- project validation reports unsupported ACEs/capabilities explicitly;
- Foundation provides display discovery, per-display drawing and touch input;
- a representative project uses both displays;
- a single-display fallback is tested;
- audio/resources/save behavior pass the target-specific acceptance tests;
- no desktop editor/Python dependency is pulled into the console binary;
- supported project features, known limitations and artifact provenance are documented.

## 🌈 10. Related architecture documents

- [Foundation Nintendo 3DS backend plan](https://github.com/danimesq/RustMultiConsoleFoundation/blob/main/docs/nintendo-3ds-backend.md)
- [ImpossibleEngine Bevy integration and Rust editor options](BEVY-INTEGRATION-AND-RUST-EDITOR.md)
- [Runtime implementation roadmap](RUNTIME-IMPLEMENTATION-ROADMAP.md)


## 🌈 5A. Optional networked projects: Iroh, Pretendo and local wireless

The 3DS export may eventually support online or nearby multiplayer, but the platform host and project semantics must remain separate.

### Foundation owns transport

ImpossibleEngine-generated code must consume Foundation's transport-neutral networking contract. It must not import `iroh`, Tokio, ctru-rs, libctru, UDS or socket types directly.

A project runtime may request:
- an authenticated peer session;
- reliable messages for handshake and match/control state;
- bounded datagrams for time-sensitive updates, if the backend supports them;
- local discovery or explicit invitations;
- local-wireless capability where available;
- network diagnostics and offline fallback.

The compiled project still owns application-level identity, match admission, authority, message schema and gameplay rules. A relay is not a game server and must not be treated as an authority for project state.

### Iroh is the preferred P2P candidate, not a 3DS compatibility promise

Iroh provides encrypted QUIC connectivity, peer identities, direct-path establishment and relay fallback. Foundation will evaluate whether the selected Iroh release can compile and run on the 3DS target using its SOC socket stack. This requires separate proof of Tokio/task behavior, UDP, TLS, entropy, DNS, relay access and memory budgets.

If direct Iroh is not viable, a Foundation gateway may bridge a 3DS-supported transport to an Iroh endpoint or authoritative service. Such a gateway is an explicit extra hop and trust boundary; it must not be presented as direct Iroh connectivity.

### Pretendo is not a generic game-hosting API

[Pretendo Network](https://pretendo.network/) recreates Nintendo Network services for supported games. Its developer documentation covers NEX, PRUDP and RMC. A new ImpossibleEngine title does not automatically receive matchmaking, accounts, rankings or friend services merely because a console uses Pretendo.

Possible future work:
- study the documented protocol stack;
- coordinate with Pretendo maintainers if a compatible homebrew-title integration is desired;
- keep a project-owned server and Iroh option independent;
- never require a PNID, NNID, Nimbus or Nintendo service patch for a project's own independent backend.

Nintendo's 2024-04-08 online-service shutdown did not disable ordinary homebrew Internet connectivity. Official Nintendo Network game services and third-party homebrew networking are distinct.

### Local wireless and offline fallback

Foundation may expose UDS local wireless separately from Internet sockets. An ImpossibleEngine project can declare optional local-multiplayer requirements, but it must provide a fallback when the target has no compatible local-wireless service.

A project remains runnable offline unless its author explicitly declares a required remote service. Validation must report the exact unavailable capability rather than silently dropping network-dependent events.

References:
- [Iroh documentation](https://docs.rs/iroh/latest/iroh/)
- [Pretendo developer documentation](https://developer.pretendo.network/)
- [ctru-rs SOC and UDS services](https://rust3ds.github.io/ctru-rs/)
- [Nintendo online-service discontinuation](https://pt-americas-support.nintendo.com/app/answers/detail/a_id/63230/p/605/c/950)
