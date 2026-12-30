# AGENTS.md

This file provides guidance to coding agents when working with code in this repository.

## Project

RDAccess (Remote Desktop Accessibility): NVDA add-on bridging speech and braille between NVDA on a remote-desktop server and NVDA on the client. Supports Microsoft Remote Desktop / AVD / Cloud PC, Citrix Workspace, Parallels RAS, VMware Horizon. Min NVDA 2026.3. Runs on Python 3.13 (NVDA 2026.x) and Python 3.15 (NVDA 2027.1 and later).

Sibling source repos (paths relative to this repo):

* `..\nvda` — NVDA source. Look here for any NVDA-side API used by this add-on (`hwIo.ioThread`, `braille`, `synthDriverHandler`, `extensionPoints`, `winBindings.kernel32`, etc.). The add-on imports many internal NVDA modules; check there before guessing signatures.
* `..\rd_pipe-rs` — `rd_pipe.dll` source (Rust). Implements the Windows RDS Dynamic Virtual Channel COM server and bridges each DVC to a named pipe `\\.\pipe\RdPipe\<session>\<channel>`. The DLL is shipped pre-built under `addon/dll/{x86,x64,arm64}/rd_pipe.dll` and registered as in-proc COM server (CLSID `{D1F74DC7-9FDE-45BE-9251-FA72D4064DA3}`) on the **client** side. Channels: `NVDA-SPEECH`, `NVDA-BRAILLE`. The `arm64` folder holds the upstream **ARM64X** build (a hybrid image containing both ARM64 and ARM64EC code), because on ARM64 Windows the single registered path under the 64-bit registry view is loaded by both native ARM64 and x64-emulated client processes. `.github/workflows/update_rd_pipe_dlls.yml` therefore sources that folder from the upstream zip's `arm64x/`, not `arm64/`.

## Build / Lint

Toolchain: `uv` + SCons. Run from repo root.

| Task | Command |
|---|---|
| Install dev deps | `uv sync` |
| Build add-on (`.nvda-addon`) | `uv run scons` |
| Translation template | `uv run scons pot` |
| Merge POT | `uv run scons mergePot` |
| Dev (timestamped) build | `uv run scons dev=1` |
| Lint + format + type check | `uv run prek run --all-files` (ruff + ty, configured in `prek.toml` / `pyproject.toml`) |
| Type check only | `uv run ty check` |
| Clean | `uv run scons -c` |

Git hooks run via **prek** (Rust pre-commit alternative; config in `prek.toml`). Run `uv run prek install -f` once to wire the git hooks.

Unit tests live in `tests/` (stdlib unittest): `uv run python -m unittest discover -s tests -t .`. They run without NVDA by stubbing NVDA runtime modules in `sys.modules` (`tests/_stubs.py`) and reusing the real `baseObject`/`extensionPoints` from the sibling `..\nvda\source` checkout, which must therefore be present. Tests cover `addon/lib/protocol`; integration behavior (pipes, drivers, NVDA core) is still validated manually against NVDA on a real RDP/Citrix session. The suite also runs as a prek hook and in the dedicated `unitTests.yml` CI workflow.

Type checking uses **ty** (`[tool.ty]` in `pyproject.toml`), scoped to `addon/` + `buildVars.py`. NVDA internals are resolved against a sibling `..\nvda\source` checkout, so type checking requires the NVDA source repo alongside this one (CI clones it). `wx` / `serial.win32` resolve from the `wxPython` / `pyserial` dev deps.

Development uses Python 3.15 (`.python-version`), like NVDA 2027.1. `requires-python` also allows 3.13 for NVDA 2026.x, so code must stay valid on 3.13. ruff targets 3.13 from that lower bound and flags newer syntax, such as an unparenthesized `except A, B:`. ty checks against `python-version = "3.13"`, and the build workflow also runs `ty check --python-version 3.15`. `unitTests.yml` runs the suite twice: Python 3.15 against NVDA master, and Python 3.13 against `release-2026.3.2`, the last NVDA release on 3.13. Locally, the sibling NVDA checkout must import on the venv's Python; NVDA's 3.15 source does not import on 3.13. Use the regular Python 3.15 build: wxPython has no wheel for free-threaded 3.15, so `uv sync` on one tries to build it from source.

Indentation is **tabs** (ruff `indent-style=tab`, `W191` ignored). Line length 110. `from __future__ import annotations` is enforced (`future-annotations = true`).

## Architecture

### Two operating modes (a single NVDA instance can run both)

Configured in `addon/lib/configuration.py` as `OperatingMode` flags. `globalPlugins/rdAccess/__init__.RDGlobalPlugin` chooses what to initialize based on the bitmask.

* **CLIENT** (local NVDA, RDP/Citrix viewer process): registers `rd_pipe.dll` under HKCU so the RDP/Citrix client loads it as a DVC plugin. Watches `\\.\pipe\` for `RdPipe_NVDA-{SPEECH,BRAILLE}*` pipes appearing (created when the server end opens the DVC), and for each pipe spawns a `RemoteSpeechHandler` or `RemoteBrailleHandler`. Output (speech/braille) read from the pipe is rendered on the local synth/display.
* **SERVER** (NVDA inside the remote session): exposes a synth driver (`addon/synthDrivers/remote.py`) and a braille display driver (`addon/brailleDisplayDrivers/remote.py`) that open the DVC end and forward NVDA's speech/braille over it. Server-side speech driver auto-detection runs via `globalPlugins/rdAccess/synthDetect.py` when `recoverRemoteSpeech` is on.

Client-side detection of new pipes uses `directoryChanges.DirectoryWatcher` (ReadDirectoryChangesW) on `\\.\pipe\` with glob `RdPipe_NVDA-*` (`addon/lib/namedPipe.py`).

### Protocol (`addon/lib/protocol/`)

RDAccess 3.0 sends only JSON Lines (protocol v2). It reads the legacy frames an RDAccess 2.x peer opens a connection with, without decoding their values. RDAccess 1.x peers are not supported.

**Protocol v2 (JSON Lines)** — modeled on NVDA core's `_remoteClient` protocol: one UTF-8 JSON object per `\n`-terminated line with a mandatory `"type"` field. Message types are `RdMessageType(StrEnum)` in `messages.py`; names/values mirror `RemoteMessageType` where semantics match (`speak`, `cancel`, `pause_speech`, `tone`, `wave`, `index`, `display`, `braille_input`, `protocol_version`, `ping`), plus RDAccess-specific `attribute_request`/`attribute_value`. `serializer.py` (`RdJSONSerializer`) encodes speech sequences byte-for-byte identically to `_remoteClient.serializer` (`[ClassName, __dict__]` pairs); RDAccess-specific values (DriverSetting family, VoiceInfo, GlobalGestureMap via `export()`/`update()`, `supportedCommands` class-name lists) extend the same convention with explicit per-attribute decode allowlists. Conformance tests (`tests/test_serializerConformance.py`) load `..\nvda\source\_remoteClient\{serializer,protocol}.py` by file path and fail when NVDA core drifts.

**Legacy frames (v1)** — `[driverType:1][command:1][payloadLen:2 LE][payload...]`; `driverType` ∈ `{S, B}`. A 2.x peer sends legacy frames until it receives its first JSON line. `legacy.py` parses frame headers and attribute names only (`parseFrame`, `parseAttributePayload`). `_handleLegacyFrame` handles them:

* An attribute request is answered in JSON.
* A `protocolVersion` push identifies the peer.
* A push of an attribute with a receiver is marked pending and requested again in JSON.
* Any other frame from a peer that has not identified itself marks it as RDAccess 1.x (`_legacyOnlyPeer`). `_handleLegacyOnlyPeer` logs an error, and all later legacy frames from that peer are dropped.
* Other frames are dropped.

**Handshake**: the client calls `pushProtocolVersion` on pipe connect. The server calls it from `_handlePeerIdentified`, when the client's first message arrives. It sends a `protocol_version` message with a `channel` field, validated against the pipe's channel. The receive side sniffs the first byte per message (`{` = JSON line, driverType byte = legacy frame; `_onReceive`). A JSON line or a legacy `protocolVersion` push calls `_handlePeerIdentified` once and then sets `_peerIdentified`. The server driver waits for `_peerIdentified` before it accepts a port, so an RDAccess 1.x client fails the wait after `timeout * 3`. A failed wait closes `_dev` before the next port.

**XON and XOFF**: RDAccess 2.x servers connect only after a channel message that is exactly the byte XON (`0x11`). rd_pipe 2.0 and later writes no bytes of its own and creates a message pipe, so the client writes XON itself when `NamedPipeClient.isMessagePipe` is true. rd_pipe 1.x creates a byte pipe and writes XON and XOFF (`0x13`). The server driver ignores XON and handles XOFF as a disconnect. With rd_pipe 2.0 and later a client disconnect closes the channel, and server reads fail with `ERROR_PIPE_NOT_CONNECTED`.

`RemoteProtocolHandler` (in `protocol/__init__.py`) is the abstract base, used by both driver classes (server side) and handler classes (client side). All dispatch funnels through `_handleMessage(messageType, kwargs)` → `_commandHandlerStore`; the built-in message types (`attribute_request`/`attribute_value`/`protocol_version`/`ping`) are ordinary `@commandHandler` methods on the base, so subclasses can override any message type through the same registry. Sends go through `sendMessage(messageType, **payload)`. Three decorator-driven registries are populated at `__new__` time by introspecting the class:

* `@commandHandler(RdMessageType.X)` → `CommandHandlerStore` — dispatch incoming messages; handlers receive decoded kwargs.
* `@attributeSender(attr)` → `AttributeSenderStore` — return the Python value when peer requests `attr`.
* `@attributeReceiver(attr, defaultValue=…)` → `AttributeValueProcessor` — accept the decoded value when peer pushes `attr`; `.defaultValueGetter` and `.updateCallback` are settable via the returned descriptor. When the decoded value needs no transformation, assign a bare `AttributeReceiver(attr, defaultValue=…)` as a class attribute instead of decorating an identity method.

Attributes are `str`; wildcards are allowed (`*` matched via `fnmatch`) — `_incoming_setting` is the catch-all for `setting_*` attributes used to forward driver settings (voice, pitch, dot-firmness, etc.) bidirectionally.

Incoming messages, attribute receivers and update callbacks all run inline on the device's IO thread, in arrival order. Handlers must therefore never block: anything touching NVDA core state hops via `_queueFunctionOnMainThread` (queues onto `queueHandler.eventQueue`), and calling `getRemoteAttribute`/`_safeWait` on the IO thread raises `RuntimeError` (the reply could never be processed there).

### Handlers (client side, `addon/globalPlugins/rdAccess/handlers/`)

* `_remoteHandler.RemoteHandler` — base, holds an `IoThread`-backed `NamedPipe` IO object, owns a local NVDA `_driver` (synth or braille display) onto which incoming attributes/commands are projected.
* `RemoteSpeechHandler`, `RemoteBrailleHandler` — driverType-specific subclasses. `RemoteBrailleHandler` keeps the local braille handler's display in sync via `extensionPoints` (`pre_writeCells`, `post_setDisplay`, etc.).

### Drivers (server side)

* `addon/synthDrivers/remote.py` — `synthDriverHandler.SynthDriver` subclass that opens the DVC, reflects the remote synth's `supportedSettings`/`availableVoices`/etc. as its own.
* `addon/brailleDisplayDrivers/remote.py` — `braille.BrailleDisplayDriver` subclass; supports auto-detect via the standard NVDA mechanism.

### `rd_pipe.dll` integration (`addon/lib/rdPipe.py`)

`dllInstall(install, comServer, rdp, citrix, architecture=…)` runs `regsvr32 /s [/u] /i:"<flags> NVDA-SPEECH NVDA-BRAILLE" rd_pipe.dll`. Flags follow the rd_pipe-rs `DllInstall` contract:

* `c` COM in-proc server, `r` RDP/MSTS, `x` Citrix (x86 only), `m` HKLM (omit for HKCU).

Citrix support is x86-only (Citrix Workspace is 32-bit), so on AMD64/ARM64 hosts `_updateRegistryForRdPipe` issues two calls: native arch for `r`, x86 DLL for `x`. `isCitrixSupported()` requires both `HKLM\…\CitrixOnlinePluginPackWeb` and a writable `HKCU\…\ICA Client\Engine\Configuration\Advanced\Modules` (the latter only exists after the user has launched a Citrix session at least once).

Persistent vs. transient registration: when `persistentRegistration` is off (default), `atexit` unregisters on NVDA exit — required for portable NVDA copies and unprivileged installs.

### Lifecycle gotchas

* `RDGlobalPlugin.__init__` short-circuits on secure desktop (`isRunningOnSecureDesktop()`); v1.7 dropped secure-desktop support entirely.
* `_handlePostConfigProfileSwitch` diffs old vs. new config to surgically (de)initialize client/server halves and re-register the DLL when the RDP/Citrix flags change. Don't bypass this when adding new config keys.
* `terminate()` on a `RemoteProtocolHandler` sleeps `timeout/10` before closing the pipe — otherwise the remote end can be left in an unrecoverable state. Preserve this when refactoring.

## buildVars / manifest

`buildVars.py` is the single source of truth for add-on metadata (name, version, NVDA min/lastTested, included files). `manifest.ini.tpl` and `manifest-translated.ini.tpl` are rendered by SCons via `site_scons/site_tools/NVDATool`. Bump `addon_version` and `addon_lastTestedNVDAVersion` here, not in the manifest.

## Translations

User-facing strings via `_()` / `pgettext()` / `ngettext()` / `npgettext()` with a preceding `# Translators:` comment. `scons pot` regenerates `addon/locale/<addon>.pot`. Translations are managed via Crowdin (deps `crowdin-api-client` etc. in `pyproject.toml`).
