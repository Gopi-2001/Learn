# FAQ: Rust, WASM, WASI and Omni Gateway custom policies

Companion to the slide deck "Rust, WASM & WASI for MuleSoft Omni Custom Policies".
Answers are written for someone new to these tools. Where a detail depends on your PDK version, it says so. Your project's `Makefile`, `Cargo.toml` and the MuleSoft PDK docs are the source of truth.

**Contents**
- [A. Concepts](#a-concepts): ABI, Layer 7, proxy, Envoy
- [B. Rust project structure](#b-rust-project-structure): no `main.rs`, `lib.rs`, `gcl.yaml`
- [C. Rust tooling](#c-rust-tooling): rustup, rustc, Cargo, components, clippy, fmt
- [D. WASM and WASI](#d-wasm-and-wasi)
- [E. Day-to-day questions](#e-day-to-day-questions)
- [Glossary](#glossary)

---

## A. Concepts

### 1. What is an ABI?

**ABI = Application Binary Interface.** It is the agreement between two *compiled* pieces of software about how they talk to each other: which functions exist, what their names are, what types of arguments they take, and how data sits in memory.

Compare it with an API:

| | API | ABI |
|---|---|---|
| Level | Source code | Compiled binary |
| Agreement | "Call `get_header(name)`" | "Export a function named `x` taking two 32-bit integers" |
| Breaks when | Code no longer compiles | Compiled modules no longer connect |

**The proxy-wasm ABI** is the agreement between Envoy (the host) and your `.wasm` policy (the guest):
- The host *exposes* functions the policy may call, such as "give me the request headers", "set a header", "send a response now", "write a log line".
- The policy *exports* functions the host calls on events, such as "request headers arrived" or "the filter was configured".

Because both sides follow the same ABI, your policy does not depend on Envoy's internals, and the host does not need to know it was written in Rust.

#### "But Envoy is already a proxy. So what is proxy-wasm?"

**proxy-wasm is not a second proxy. It is a rulebook.** Read the name as "WASM for proxies": a standard way to write WASM plugins that run *inside* a proxy.

- **Envoy** = the proxy (the program that handles traffic).
- **Your policy** = the plugin (a `.wasm` file).
- **proxy-wasm** = the rulebook describing how the two talk to each other.

Everyday analogies:

| Thing | Plays the role of |
|---|---|
| A wall power socket standard | proxy-wasm |
| The wall (the device that supplies power) | Envoy |
| Your appliance plug | Your policy `.wasm` |

Or: a browser extension API. Chrome is the browser, an extension is the plugin, and the extension API is the rulebook. Nobody calls the extension API "a browser".

Why a separate named standard exists: it is not specific to Envoy. Several proxies can implement the same rulebook (Envoy is the best known; others such as NGINX and Apache Traffic Server have support as well). A plugin written to the rulebook is therefore not tied to one proxy's internals. The rulebook has SDKs for several languages, including Rust, which is what Omni policies use.

One sentence to tell a teammate:

> "Envoy is the proxy. proxy-wasm is the standard interface that lets a WASM plugin, like our Rust policy, run inside a proxy like Envoy."

### 2. What is a Layer 7 proxy?

Network traffic is often described in layers (the OSI model). Two matter here:

- **Layer 4 (transport):** TCP/UDP. A proxy at this layer sees connections and bytes. It can forward them but does not understand what they mean.
- **Layer 7 (application):** HTTP, gRPC and similar. A proxy at this layer understands the *content*: method, path, headers, status codes, sometimes the body.

An L7 proxy can therefore do things like "route `/orders` to service A", "reject a request without an `Authorization` header" or "add a header to every response". Those decisions are exactly what API policies do, which is why Omni Gateway is built on an L7 proxy.

### 3. What does "proxy" mean for Envoy?

A proxy is a middleman. Envoy acts as a **reverse proxy**: clients connect to Envoy as if it were the service, and Envoy connects to the real backend on their behalf.

```
Client  ->  Envoy (inspects, changes, may reject)  ->  Backend API
```

Why put a middleman there? Everything you want applied to *all* APIs (authentication, rate limiting, header rules, logging) can live in one place instead of being rebuilt in every backend. Your custom policy is a small program running inside that middleman.

(A *forward* proxy is the opposite case, where a client goes through a proxy to reach the internet. That is not what Envoy does here.)

### 4. What is Envoy, actually?

Envoy is an open-source, high-performance network proxy written in C++. It was created at Lyft and is now a graduated project of the Cloud Native Computing Foundation. Many gateways and service meshes use it as their engine.

Its main building blocks:

| Concept | Meaning |
|---|---|
| **Listener** | A port Envoy listens on |
| **Filter chain** | An ordered list of filters each request passes through |
| **Route** | A rule that maps a request (host, path, headers) to a destination |
| **Cluster** | A named group of backend endpoints |
| **Filter extension** | Pluggable code in the chain. Built-in filters are C++. **WASM filters** are loaded from `.wasm` files |

Envoy is configured with files or, in dynamic setups, with APIs that push config to it while it runs.

**In Omni Gateway:** MuleSoft's gateway uses Envoy as the traffic engine. When you apply a policy to an API, the gateway configures Envoy so that your policy's `.wasm` runs as a filter in the chain, with the policy settings handed to it as JSON.

---

## B. Rust project structure

### 5. Why is there no `main.rs` in an Omni policy?

Because a policy is **not a program**. It is a plugin.

- A program (`main.rs`, binary crate) is started by the operating system, runs `main()`, and exits.
- A plugin (`lib.rs`, library crate) is never started on its own. A host loads it and calls functions it exports **when events happen**.

Nobody "runs" your policy. Envoy loads the `.wasm`, then calls into it: "you were configured", "here are request headers", "here are response headers". The code you write is a set of handlers for those events, so there is nothing for a `main()` to do.

That is also why `Cargo.toml` contains:

```toml
[lib]
crate-type = ["cdylib"]
```

`cdylib` tells the compiler "produce a loadable module with exported functions". For the WASM target, the output is a `.wasm` file.

### 6. If there is no `main`, how does Rust read `lib.rs`?

Cargo and the compiler follow **conventions**:

1. Cargo reads `Cargo.toml`.
2. If a `[lib]` section exists (or a `src/lib.rs` file does), Cargo treats `src/lib.rs` as the **crate root** of a library. If `src/main.rs` exists, that is the root of a binary.
3. The compiler starts at the crate root and follows `mod` declarations to find other files. A line `mod config;` pulls in `src/config.rs`.
4. Everything marked as exported or entrypoint becomes a function the host can call.

Important: **Envoy never reads `lib.rs`.** `lib.rs` is source code, used only at build time. Envoy only ever sees the compiled `.wasm`.

In a PDK project, the entry function in `lib.rs` is marked with a PDK attribute (an "entrypoint" macro). PDK expands it into the low-level exported functions the proxy-wasm ABI needs, so you write friendly Rust functions rather than raw ABI glue. Check your generated `src/lib.rs` to see the exact form in your PDK version.

### 7. How does Rust "read" `gcl.yaml`?

It does not read it while the policy runs. There are two separate moments:

**At build time (`make build`)**
- `gcl.yaml` is the *policy definition*: it lists the settings users can fill in (names, types, defaults).
- `make build` first runs the asset-generation step (`make build-asset-files`), which produces the asset files for Exchange **and updates the Rust config code (`config.rs`)** so it matches the definition. In effect, your settings become a Rust struct.
- This is why, after editing `gcl.yaml`, you must rebuild before the Rust side knows about the change.

**At run time (inside the gateway)**
- A user applies the policy in API Manager and fills in the settings.
- The gateway serializes the values to **JSON** and gives them to your filter when it starts (the "configure" event).
- The generated code turns that JSON into the Rust struct (using a library called `serde`), and your logic reads fields from it.

```
gcl.yaml --(make build)--> generated Rust config struct
User settings --(JSON at startup)--> struct filled in --> your code uses it
```

---

## C. Rust tooling

### 8. Why do we need both `rustup` and `rustc`? Why not just one?

They do different jobs:

| Tool | Job |
|---|---|
| `rustc` | **The compiler.** Turns Rust source into a binary or `.wasm` |
| `rustup` | **The installer and version manager.** Installs compilers, switches between them, adds targets and extra tools |
| `cargo` | **The project manager.** Calls `rustc` with the right flags for every crate |

Why not merge them? Real projects need to:
- use **different compiler versions** for different projects,
- compile for **different targets** (your laptop and WebAssembly),
- add **optional tools** (linter, formatter),
- update safely without breaking an older project.

That is a lot of "managing", which is a different problem from "compiling". Analogy from other ecosystems: `nvm` is to `node` what `rustup` is to `rustc`.

How they connect: the `rustc` and `cargo` commands on your PATH are small launchers owned by `rustup`. When you run them, `rustup` picks the right toolchain (default, or the one the project pins in a `rust-toolchain.toml` file) and forwards the call. You normally run `cargo build` and never call `rustc` directly. Cargo does it for you.

### 9. What does `rustup component add` do?

A **toolchain** is a compiler version plus its standard parts. **Components** are optional extras you can add to a toolchain.

```bash
rustup component list              # what exists and what is installed
rustup component add clippy        # add the linter
rustup component add rustfmt       # add the formatter
rustup component add rust-src      # standard library source (some tools need it)
rustup component remove clippy     # remove one
```

Do not confuse components and targets:

| | What it is | Example |
|---|---|---|
| **Component** | An extra *tool* for your toolchain | `clippy`, `rustfmt` |
| **Target** | A *platform you compile for* | `wasm32-wasip1` |

```bash
rustup target add wasm32-wasip1    # target: lets rustc output WASM
rustup component add clippy        # component: adds a tool
```

### 10. What are `cargo clippy` and `cargo fmt`?

Both are optional quality tools. You can build without them, but teams use them to keep code consistent and catch mistakes early.

**`cargo fmt` (rustfmt): the formatter.** It rewrites your files to the standard Rust layout (indentation, spacing, line breaks). No more arguments about style.

```bash
cargo fmt              # reformat all files
cargo fmt --check      # only report differences (good for CI)
```

**`cargo clippy`: the linter.** It reads your code and flags things that compile but are probably wrong, wasteful or non-idiomatic.

```bash
cargo clippy                      # show warnings and suggestions
cargo clippy -- -D warnings       # treat warnings as errors (good for CI)
```

Example: clippy might say "you wrote `if x == true`, just write `if x`", or "this clone is unnecessary".

Both come from `rustup component add clippy rustfmt`. A habit worth forming: `cargo fmt`, then `cargo clippy`, then `make test` before you commit.

### 11. Why do we need Cargo *and* make?

- **Cargo** knows Rust. It builds crates, downloads dependencies and runs Rust tests.
- **make** knows nothing about Rust. It runs named recipes you write.

In a PDK project, one policy build needs more than compiling: generate asset files from `gcl.yaml`, regenerate `config.rs`, compile to WASM, copy outputs, publish to Exchange. The generated `Makefile` bundles those into short commands (`make build`, `make test`, `make publish`) so every teammate and every CI job runs exactly the same steps. Under the hood, `make build` still calls Cargo to compile.

### 12. What is `Cargo.lock` and should I commit `target/`?

- `Cargo.toml` says "I need `serde` version 1.x". `Cargo.lock` records the **exact** versions that were actually chosen, so everyone builds identical code. Commit `Cargo.lock` for projects that produce a deliverable such as a policy.
- `target/` holds build output (large, regenerable, machine-specific). **Do not commit it.** PDK projects git-ignore it already.

### 13. What is the difference between `debug` and `release` builds?

- `cargo build` (debug): compiles fast, produces larger, slower output, has extra checks. Good while developing.
- `cargo build --release`: compiles slower, produces smaller and faster output. What you ship.

Output goes to `target/debug/` or `target/release/`, with a target-name folder in between when you cross-compile (for example `target/wasm32-wasip1/release/`). The `[profile.release]` section in `Cargo.toml` tunes that build (for instance `opt-level = "z"` optimizes for size).

---

## D. WASM and WASI

### 14. When do we need the WASI target, and what is different about other targets?

The **target** decides two things at compile time:
1. Which **version of Rust's standard library** is compiled in, and
2. Which **imports** the resulting module expects the host to provide.

Rust's standard library needs the operating system for things like time, randomness, environment variables, standard output, files and exiting. A bare WASM module has no operating system, so there are three situations:

| Target | System interface | Typical use |
|---|---|---|
| `wasm32-unknown-unknown` | **None.** Std features that need an OS (clock, files, env) are unsupported | Browsers, hosts that define everything themselves |
| `wasm32-wasip1` (formerly `wasm32-wasi`) | **WASI preview 1.** Std features map onto standard WASI calls | Server-side and proxy hosts, including PDK policies |
| `wasm32-wasip2` | Newer WASI with the component model | Different tooling, not the default for gateways |

**What kinds of calls go through WASI?** Basic system needs: reading the clock, getting random bytes, reading environment variables, writing to stdout/stderr, exiting, and file access only if the host grants it.

**What does *not* go through WASI?** The gateway-specific work: reading headers, reading the body, sending a response, reading config, logging to the gateway. Those use the **proxy-wasm ABI**, a separate contract with Envoy.

**Why it matters in practice:**
- If you compile for the wrong target, the module may fail to load or fail at runtime because the host does not provide what the module imports.
- You usually do not choose manually. The PDK `Makefile` selects the target. Your job is to have it installed (`rustup target add ...`, or let `make setup` do it).
- If the compiler says it cannot find the standard library for a target, the target is not installed.

### 15. What is a `.wasm` file, and what is `.wat`?

- `.wasm` is the compact **binary** format: this is what you ship and what Envoy loads.
- `.wat` is the same program in **human-readable text**. It is only for inspection and debugging. Tools such as `wasm-tools` can convert between them.

A `.wasm` is bytecode, not machine code for one CPU. The runtime inside the host compiles or interprets it, which is why one file runs on any operating system and CPU.

### 16. Is WASM only for browsers?

No. It started there, but the same sandbox and portability are valuable on servers. Envoy, edge platforms and standalone runtimes such as Wasmtime run WASM outside the browser. WASI exists mainly for those non-browser cases.

### 17. How is a WASM policy different from a Docker container or a JVM app?

| | WASM module | Container | JVM app |
|---|---|---|---|
| Starts as | Loaded into an existing process | Separate process with its own OS view | Separate process |
| Isolation | Sandbox with a narrow, host-defined door | OS-level isolation | Runtime-level |
| Size | Often kilobytes to a few megabytes | Tens to hundreds of megabytes | Large runtime plus app |
| Startup | Very fast | Slower | Slower |

For per-request logic in a shared proxy, the WASM model is lightweight and safe: a faulty policy cannot take down the proxy.

---

## E. Day-to-day questions

### 18. Why can't I use any Rust crate in a policy?

The policy runs in a sandbox. Crates that expect OS features such as threads, raw sockets, the real filesystem or a specific operating system will fail to compile for WASM or fail at runtime. Prefer crates that are pure Rust and advertise WASM support. For HTTP calls or other gateway services, use what the PDK provides rather than a general-purpose client.

### 19. What does the `!` in `println!` mean?

It marks a **macro**, code that expands into more code at compile time. `println!` can take a flexible number of arguments, which ordinary functions cannot. You will see macros like `println!`, `format!`, `vec!` and, in PDK, attribute macros like the entrypoint marker.

### 20. What is a crate?

A crate is one package of Rust code: either a program (binary crate) or a reusable library (library crate). `crates.io` is the public registry where libraries are published. Your policy is a library crate; the libraries it depends on (for example `serde`) are crates too.

### 21. What is `serde`?

The standard Rust library for converting data to and from formats such as JSON. A policy uses it to turn the JSON settings that the gateway provides into a Rust struct.

### 22. What is the PDK?

The **Policy Development Kit** is MuleSoft's toolkit for writing Omni Gateway custom policies in Rust. It gives you a project generator (`anypoint-cli-v4 pdk policy-project create ...`), a ready-made `Makefile`, Rust libraries that wrap the low-level proxy-wasm events into friendlier functions, a local playground (`make run`), a testing framework (`make test`) and publishing (`make publish`).

### 23. How do I see what is going on while debugging?

1. Build problems: read the **first** compiler error only, and use `cargo check` for a fast loop.
2. Missing tool: `rustup show` to see what is installed, `rustup target list --installed` for targets.
3. Unsure what commands exist: `make help`.
4. Behavior problems: run `make run` to try the policy in the local playground, add log lines in the policy, and read the gateway logs.
5. Settings seem ignored: rebuild with `make build` so generated config matches `gcl.yaml`.

---

## Glossary

| Term | Meaning |
|---|---|
| **ABI** | Binary-level contract between compiled modules and their host |
| **API** | Source-level contract |
| **Cargo** | Rust's build tool and package manager |
| **cdylib** | Library crate type that produces a loadable module (a `.wasm` on the WASM target) |
| **Clippy** | Rust linter |
| **Cluster (Envoy)** | A named group of backend endpoints |
| **Component (rustup)** | Optional tool added to a toolchain |
| **Crate** | One package of Rust code |
| **Envoy** | Open-source L7 proxy used by Omni Gateway |
| **Filter (Envoy)** | A step in the request path; may be built in or a WASM module |
| **gcl.yaml** | PDK policy definition: the settings users can configure |
| **Guest / Host** | The WASM module / the program (Envoy) that runs it |
| **L4 / L7** | Transport layer (TCP/UDP) / application layer (HTTP) |
| **Makefile** | File of named recipes run by the `make` command |
| **PDK** | MuleSoft Policy Development Kit |
| **proxy-wasm** | A standard rulebook (ABI) for WASM plugins that run inside a proxy. Not a proxy itself: Envoy is the proxy, proxy-wasm is how it talks to the plugin |
| **rustc** | The Rust compiler |
| **rustfmt** | Rust code formatter (`cargo fmt`) |
| **rustup** | Installer and version manager for Rust |
| **Sandbox** | Isolated area with its own memory and a limited, host-controlled interface |
| **serde** | Library for converting data to and from JSON and other formats |
| **Target** | The platform you compile for, such as `wasm32-wasip1` |
| **Toolchain** | A compiler version with its standard parts |
| **WASI** | WebAssembly System Interface: standard system calls for WASM |
| **WASM** | WebAssembly: portable, sandboxed binary format |
