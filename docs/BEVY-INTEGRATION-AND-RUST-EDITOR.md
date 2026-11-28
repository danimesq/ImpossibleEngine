# Bevy integration and Rust editor options

**Status:** architectural proposal; documentation only  
**Date:** 2026-11-28  
**Scope:** evaluate two compatible, independently adoptable directions: (A) Bevy as an optional execution/scene/rendering engine for ImpossibleEngine projects and (B) a future Rust + Bevy implementation of the ImpossibleEngine editor UI.

This document records options, boundaries and decision gates. It does not add Bevy dependencies, change the project format, replace the current GTK editor, implement a runtime, or commit the project to either migration.

## 1. Executive summary

Bevy is not limited to a windowed game application. Its `App`, ECS, schedules and plugin architecture can run without registering windowing, UI or rendering plugins. Bevy's own documentation explicitly describes omitting `UiPlugin` and `RenderPlugin`, including headless-server use.

The project should investigate two separate tracks:

1. **Bevy-powered project runtime:** use Bevy ECS, plugin composition, scene facilities and optional 2D/3D rendering to execute projects. A headless profile remains available for CLI, automation, tests, servers and simulation.
2. **Rust/Bevy editor:** investigate replacing the current Python/GTK desktop shell with a Rust application whose editor interface is rendered by Bevy UI.

These tracks are complementary, not mutually exclusive. The editor may use Bevy UI while running the project in an embedded or separate Bevy App; alternatively it may remain a distinct frontend connected to a headless runtime.

## 2. Current baseline and constraints

The current desktop prototype uses GTK 3, PyGObject and GtkBuilder. The Python project model, JSON persistence, add-on registry and authoring operations are intentionally independent from GTK. A headless Python CLI already exposes project/add-on operations.

The runtime roadmap describes a Rust execution path and a Foundation-owned host boundary. The add-on catalogue is metadata/specification, not proof that all listed ACEs execute. The Flappy Madruga vertical slice is project-specific and must not be presented as a universal Event Sheet compiler.

Preserve these distinctions during any Bevy investigation:

- Event Sheets and ACE definitions are authoring semantics and project data, not a renderer-specific DSL.
- A renderer-specific drawing DSL or hand-maintained rendering backend may become unnecessary where Bevy's scene, sprite, mesh, material and render APIs provide the required capabilities.
- Do **not** conflate removing a custom rendering DSL with removing Event Sheets, the project format, or the need for a typed intermediate representation/compiler.
- Keep the project model, serialization, CLI, compiler contracts and add-on identity independent of the editor toolkit and rendering backend.
- Do not make Bevy a mandatory dependency of every headless or legacy-console build.

## 3. Track A: Bevy as an optional engine/runtime

### 3.1 What Bevy could provide

- **ECS:** entity/component storage, queries, change detection and systems for project objects and runtime state.
- **Plugin composition:** modular engine services and add-on runtime integration.
- **Scheduling:** ordered execution stages, fixed/update schedules and deterministic subsystem boundaries where configured.
- **2D/3D:** cameras, sprites, meshes, materials, lights, animation, scenes and the built-in renderer.
- **Assets and input:** reusable asset loading and normalized input integration for supported hosts.
- **UI:** optional runtime UI for games, distinct from the editor UI decision.

A possible mapping is:

| ImpossibleEngine concept | Candidate Bevy representation |
| --- | --- |
| Runtime object instance | Entity |
| Object instance data / properties | Components and reflected component data |
| Behavior instance | Components plus systems |
| Plugin runtime service | Bevy Plugin / Resource / systems |
| Event Sheet execution | Compiled systems, schedule sets and explicit trigger/event dispatch |
| Layout / scene | Bevy scene or Impossible-owned scene resource, subject to format mapping |
| Sprite / 2D object | Sprite, transform and asset components |
| 3D object | Mesh/material/transform and scene components |
| Visual effect | Material/shader/render-graph integration, after capability validation |

This is a mapping to investigate, not a claim that every C2/C3 behavior or ACE maps one-to-one onto a Bevy type.

### 3.2 Headless profile

A headless Bevy App can register only the required application, ECS, schedule, logging, asset or project-specific plugins. It must not register window, UI or renderer plugins unless a particular task requires them.

Potential profiles:

- `headless-core`: ECS, schedules, project runtime, deterministic tests; no window or renderer.
- `headless-assets`: headless core plus asset metadata/loading required by the task.
- `render-2d`: headless core plus Bevy 2D API and a selected renderer/host.
- `render-3d`: headless core plus Bevy 3D API and a selected renderer/host.
- `editor-ui`: Bevy windowing, input and UI; rendering is required for this profile.

Prefer Cargo feature separation and small internal crates over one always-on Bevy dependency. Validate the exact feature names against the Bevy version selected at implementation time.

### 3.3 Event Sheet and compiler boundary

Bevy should be considered an execution target, not the authoring language.

The generic compiler direction remains:

`Project JSON / Event Sheets → typed, versioned IR → runtime systems and dispatch → Bevy ECS`

The IR should express event ordering, trigger semantics, conditions, actions, object picking, waits, loops, async completions, layout transitions and deterministic timing without leaking Bevy types into the project file.

A compiled project can translate IR nodes into Bevy systems/components or into a compact runtime schedule. Avoid generating an unstructured forest of one system per ACE without profiling and clear ordering rules.

A custom renderer DSL can be retired only after parity is demonstrated for draw ordering, layers, camera transforms, blend modes, render targets, shader/effect chains, text, input picking and platform capability reporting. Event Sheet data and typed IR remain valuable even if rendering is delegated to Bevy.

### 3.4 Add-on integration

Keep stable add-on and ACE IDs in ImpossibleEngine's catalogue. Runtime packages should declare explicit Bevy-facing bindings, required components/resources, schedule sets, capabilities and version compatibility.

Do not execute third-party Rust code merely because an add-on manifest names an entrypoint. Native Rust plugins are compiled code and need a deliberate trust, distribution and compatibility model. Metadata-only packages remain non-executable.

### 3.5 Relationship with RustMultiConsoleFoundation

Foundation currently owns platform-neutral runtime contracts plus concrete SDL3 and browser Canvas 2D/WebAudio hosts. Bevy should initially be an **optional backend/integration**, not a replacement for the neutral consumer contract.

Two viable shapes deserve a prototype:

1. An ImpossibleEngine-owned Bevy runtime crate that consumes compiled project IR and uses Foundation adapters only where a target needs Foundation's platform services.
2. A Foundation-owned optional Bevy host/backend crate that exposes a Bevy App lifecycle while preserving Foundation's renderer-neutral input, capability, asset and packaging contracts.

Do not create a circular dependency. Foundation must not depend on ImpossibleEngine. A game consumer should be able to use Foundation without ImpossibleEngine, and an ImpossibleEngine project should not be forced to use Bevy on every target.

Bevy's built-in renderer and Foundation's SDL3/Canvas renderers are alternative presentation paths unless a carefully specified interop layer is built. Do not open two windows, create competing device/audio callbacks, or silently bypass Foundation's capability reporting.

### 3.6 Multi-console reality check

Bevy's ECS and much of its application logic may be reusable across targets, but the built-in renderer/windowing stack is not a promise of support for every classic console or legacy platform. Console SDKs, certification, graphics APIs, memory budgets, threading and toolchains remain target-specific.

The architecture must allow:
- Bevy ECS/runtime without Bevy rendering;
- Foundation-native or custom target renderers;
- target-specific adapters and capability degradation;
- separate build profiles where Bevy dependencies cannot be compiled.

Never advertise console compatibility solely because a Bevy-based desktop build works.

## 4. Track B: replace the Python editor UI with Rust + Bevy UI

### 4.1 What this means

The current editor shell could eventually become a Rust desktop application. Bevy UI would render the editor's ribbon, panels, hierarchy, property inspector, event-sheet workspace, tabs, dialogs and other custom surfaces.

This is a distinct decision from using Bevy to execute games. A Rust editor could use Bevy UI while project execution uses another backend; a Bevy-powered runtime could also coexist with the existing GTK editor.

### 4.2 Potential advantages

- One Rust language/toolchain for editor shell, compiler and runtime integration.
- Direct access to Bevy ECS, reflection, assets and rendering for visual authoring tools.
- Custom, skinnable editor surfaces without a Python/GTK boundary.
- Potential reuse of editor visualizations and runtime scene data.
- Easier in-process integration if the editor and preview share a Bevy App/world under explicit ownership rules.

### 4.3 Risks and missing desktop-editor capabilities

Bevy UI is a game-oriented, custom-rendered UI system, not a drop-in replacement for a mature native desktop widget toolkit. Before committing, prototype:

- rich text editing and code/event expression editors;
- text selection, clipboard, IME and international input;
- accessibility and keyboard navigation;
- dockable/resizable panels, splitters and multi-document tabs;
- native file dialogs, drag-and-drop and OS integration;
- large virtualized trees, property grids and searchable pickers;
- undo/redo, focus management and command routing;
- high-DPI, multiple monitors, window management and platform packaging;
- automated UI tests and stable editor automation.

If these capabilities require extensive custom widgets, the migration may cost more than it saves. A hybrid Rust architecture with a mature desktop GUI toolkit remains a valid alternative, but this proposal specifically evaluates Bevy UI rather than silently assuming it is equivalent to GTK/Qt.

### 4.4 Preserve the editor's toolkit-independent core

The following should remain independent of Bevy UI:

- project schema and migrations;
- project model and persistence;
- add-on catalogue and package validation;
- authoring operations and command model;
- CLI and machine-readable output;
- compiler and typed IR;
- undo/redo transaction semantics;
- import/export and validation services.

The GUI should be a frontend over these APIs, not the owner of project semantics. This preserves the current headless CLI and makes future alternative frontends possible.

## 5. Two-track architecture

The options can coexist:

```text
                  ImpossibleEngine project
                            |
                Project model + typed IR
                     /            \
          Headless CLI/API       Editor frontend
                 |                 |
          Runtime orchestration   Bevy UI (optional)
                 |                 |
          Bevy ECS runtime <-------+
                 |
       Optional Bevy render profile
                 |
       Bevy renderer OR Foundation host
                 |
       Native / Web / custom targets
```

The diagram is conceptual. The editor must not be required to run a project, and the runtime must not require editor UI plugins.

## 6. Decision gates and prototype sequence

1. **Architecture spike, no migration:** create a tiny headless Bevy App that loads a minimal project fixture, registers one object component and one behavior system, and runs deterministic tests without window/render features.
2. **2D/3D spike:** render a minimal 2D scene and a minimal 3D scene; record compile time, binary size, startup time, frame time, asset pipeline and shader/effect limitations.
3. **IR spike:** compile a small, documented Event Sheet subset into typed runtime operations and compare observable behavior with the existing reference fixture.
4. **Foundation integration spike:** prove one Bevy host can coexist with the current Foundation API without circular dependencies or competing ownership of windows, input, audio and assets.
5. **Editor UI spike:** build a separate throwaway Rust/Bevy UI prototype containing a ribbon, dockable panels, tree, property grid, event editor text input, dialogs and keyboard navigation.
6. **Platform and packaging review:** test desktop and browser targets, then separately assess each console/legacy target. Do not infer target support.
7. **Decision record:** compare maintenance cost, UX completeness, portability, performance, build complexity and feature parity before selecting any production path.

Each spike should be independently discardable. Do not rewrite the Python editor or replace existing renderers until the relevant gates pass.

## 7. Non-goals

- No immediate GTK removal.
- No immediate Python-to-Rust rewrite.
- No mandatory Bevy dependency for the CLI or every target.
- No claim that Bevy automatically supplies a Construct-compatible Event Sheet runtime.
- No deletion of Event Sheets or typed IR in the name of removing a rendering DSL.
- No claim of universal console support from Bevy's desktop renderer.
- No executable third-party plugin loading without a separate security and ABI design.

## 8. References

- [Bevy: Plugins and modularity](https://bevy.org/learn/quick-start/getting-started/plugins/)
- [Bevy API and Cargo feature profiles](https://docs.rs/bevy/latest/bevy/)
- [Bevy 0.17: decoupling rendering APIs from the built-in renderer](https://bevy.org/news/bevy-0-17/)
- [ImpossibleEngine runtime implementation roadmap](RUNTIME-IMPLEMENTATION-ROADMAP.md)
- [ImpossibleEngine add-on system](ADDON-SYSTEM.md)
- [RustMultiConsoleFoundation](https://github.com/danimesq/RustMultiConsoleFoundation)
