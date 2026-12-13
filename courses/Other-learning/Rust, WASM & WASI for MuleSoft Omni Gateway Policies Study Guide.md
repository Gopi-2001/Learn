# Rust, WASM & WASI for MuleSoft Omni Gateway Policies: Study Guide

Dec 8, 2026 · @Gopikant Kumar

## The big picture

A client request reaches Omni Gateway, which is built on Envoy; Envoy runs your policy before the request reaches the backend. You write Rust, you ship a `.wasm` file, and Envoy runs it.

&#91;embedded content: request path · client, gateway, policy, backend\]

The session has three parts: the Rust toolbox (rustup, Cargo, make), WebAssembly and WASI, and Envoy with Omni Gateway, followed by a hands-on section.

## Part 1: Rust toolbox

Every Omni Gateway policy is a Rust project, and three tools build it: rustup installs the tools, Cargo builds the code, and make runs the whole recipe.

### How a Rust program works

Rust is compiled ahead of time. You write `.rs` source files, the compiler `rustc` checks types and memory safety, and it produces a ready-to-run artifact. There is no interpreter and no garbage collector. For a policy the artifact is a `.wasm` file instead of a native binary, but the flow is the same.

```rust
fn main() {
    let name = "Omni";
    println!("Hello, {}!", name);
}
```

`fn` declares a function, `let` binds a variable, and the `!` in `println!` marks a macro.

### Crates: the unit Rust builds

A crate is one package of Rust code. `crates.io` is the public registry where reusable crates live. Omni Gateway policies are library crates that Envoy loads, not programs you run.

| Crate type | Entry file | What it does |
| --- | --- | --- |
| Binary crate | `src/main.rs` | Has a `main()` function and builds an executable you can run |
| Library crate | `src/lib.rs` | Exposes functions for other code to call |
| cdylib library | `crate-type = ["cdylib"]` | A library built as a loadable module; on the WASM target, that is your `.wasm` file |

### rustup: versions and targets

`rustup` installs and switches Rust versions, compile targets and helper tools.

| Command | Purpose |
| --- | --- |
| `rustup show` | What is installed and active right now |
| `rustup update` | Move to the newest stable toolchain |
| `rustup default stable` | Choose the toolchain used by default |
| `rustup toolchain install <version>` | Install an exact version a project needs |
| `rustup target add wasm32-wasip1` | Teach rustc to emit WASM for WASI |
| `rustup target list --installed` | Confirm your WASM target is present |
| `rustup component add clippy rustfmt` | Add the linter and the code formatter |

The exact WASM target name depends on your PDK version, so check the project's Makefile; `make setup` normally takes care of it.

### Cargo: why every project uses it

Cargo is a build tool, a package manager and a test runner in one. Without it you run `rustc` by hand on each file, fetch and link libraries yourself, remember every compiler flag, and rebuild everything every time. With it, one command builds the project, dependencies are listed once in `Cargo.toml`, flags live in build profiles, and only changed code recompiles.

### Cargo.toml: the project's manifest

```toml
[package]
name = "my_policy"
version = "0.1.0"

[lib]
crate-type = ["cdylib"]

[dependencies]
serde = "1"

[profile.release]
opt-level = "z"
lto = true
```

| Section | Meaning |
| --- | --- |
| `[package]` | Name and version of this crate |
| `[lib]` | `cdylib` builds a loadable module: the `.wasm` |
| `[dependencies]` | Other crates, fetched from crates.io |
| `[profile.release]` | Tune for size: smaller `.wasm`, faster load |

This is a simplified example; a real PDK project has a few extra keys.

### Cargo commands worth memorizing

| Command | Purpose |
| --- | --- |
| `cargo new my_policy --lib` | Create a new library project |
| `cargo check` | Fast compile check, no output files |
| `cargo build --release` | Optimized build into `target/release` |
| `cargo build --target wasm32-wasip1` | Build for WebAssembly (WASI) |
| `cargo test` | Run unit and integration tests |
| `cargo add serde` | Add a dependency to `Cargo.toml` |
| `cargo clippy` · `cargo fmt` | Lint and auto-format your code |
| `cargo clean` | Delete `target/` when a build acts strange |

### What happens during cargo build

1. Cargo reads `Cargo.toml`, your recipe: name, dependencies, profile.
2. It resolves and downloads crates; `Cargo.lock` pins the exact versions.
3. `rustc` compiles each crate in order.
4. Outputs land in `target/`, which you never commit.

```text
target/debug/                                   # cargo build
target/release/                                 # cargo build --release
target/wasm32-wasip1/release/my_policy.wasm     # your policy
```

### make: a menu of shortcuts

`make` does not know Rust. It reads a `Makefile` and launches the commands you wrote down.

```make
# Makefile (simplified)
build:
	cargo build --release
test:
	cargo test
publish: build
	./upload.sh
```

| Term | Meaning |
| --- | --- |
| Target | A named task you run: `make build` |
| Recipe | The shell commands under the target |
| Dependency | Targets that must run first |

### Who does what: rustup, Cargo, make

| Tool | Job | Example |
| --- | --- | --- |
| `rustup` | Installs the tools | `rustup target add wasm32-wasip1` |
| Cargo | Builds the code | `cargo build --release` |
| `make` | Runs the whole recipe | `make build` |

In a PDK project, `make build` calls Cargo, and Cargo uses the toolchain rustup installed.

## Part 2: WASM and WASI

A policy ships as a `.wasm` file: a portable binary that runs inside a sandbox in the host, and WASI is the standard that lets such a module reach basic system features.

### WebAssembly: one binary, many hosts

WebAssembly is a compact binary format that runs in a sandboxed virtual machine at near-native speed. Rust, C/C++ and Go can all compile to it. Hosts that can run it include browsers, Envoy and standalone runtimes such as Wasmtime. `.wasm` is the binary; `.wat` is its human-readable text form.

### Why gateways choose WASM

| Benefit | What it means |
| --- | --- |
| Safe | A buggy or hostile policy stays inside its sandbox, not inside the proxy |
| Portable | Build once, run on any host that has a WASM runtime |
| Fast | Compact binaries load quickly and run near native speed |
| Pluggable | Ship a new policy without rebuilding or replacing the gateway |

### The sandbox: own memory, narrow door

The host, Envoy, owns sockets, files and the network. The WASM module sees only its own linear memory. The two talk through the proxy-wasm ABI.

- The policy cannot touch host files or sockets directly.
- It asks the host for headers, bodies, config and logging.
- If the policy traps, Envoy keeps serving traffic.

### WASI: how WASM talks to the system

Plain WASM only computes. WASI adds standard system calls (clock, random, environment, files) that the host chooses to grant.

| Target | What it is |
| --- | --- |
| `wasm32-unknown-unknown` | No system interface at all; used for browsers and custom hosts |
| `wasm32-wasip1` | WASI preview 1, formerly named `wasm32-wasi`; check your Makefile for the target your PDK uses |
| `wasm32-wasip2` | Newer WASI with the component model; different tooling |

Policy-specific calls (headers, body, config) go through the proxy-wasm ABI. WASI covers basic system needs.

## Part 3: Envoy and Omni Gateway

Omni Gateway runs on Envoy, and your policy is a WASM filter in Envoy's request path.

### Envoy: the proxy under the gateway

Envoy is a high-performance Layer 7 proxy: it understands HTTP, so each filter can inspect, change or stop a request. A request passes through four stages.

1. **Listener** accepts connections on a port.
2. **Filter chain** runs ordered HTTP filters over the request.
3. **Router** picks the destination cluster.
4. **Upstream** is your backend service.

### Where your WASM policy plugs in

Envoy embeds a WASM runtime and loads your `.wasm` as an HTTP filter, placed in the chain between built-in filters and the router.

| Aspect | How it works |
| --- | --- |
| Loaded | Envoy loads the `.wasm` as an HTTP filter |
| Contract | The proxy-wasm ABI covers headers, body, config and logging |
| Order | Policies run in chain order, and any one can stop the request |

### Omni Gateway = Envoy + your policy

A custom policy is two assets, published to Exchange and applied from API Manager.

| Asset | Source | Role |
| --- | --- | --- |
| Definition | `gcl.yaml` | Which settings exist: the form users fill in |
| Implementation | the `.wasm` | What the policy does: the code that reads those settings |

When a policy is applied in API Manager, its settings reach the filter as JSON. PDK generates the assets, and `make publish` sends them to Exchange.

### Life of a request inside a policy

1. **Configure.** Once at start, parse the JSON settings.
2. **Request.** Headers arrive first, then the body.
3. **Backend.** The upstream service answers.
4. **Response.** Headers arrive first, then the body.

At each event the policy either continues, passing the message to the next filter, or stops and answers directly, for example with a 401 so the backend never sees the request. PDK wraps these events in friendlier Rust functions, so you rarely touch the raw hooks.

### Anatomy of a PDK policy project

| Path | Purpose |
| --- | --- |
| `Cargo.toml` | Crate metadata and dependencies |
| `Makefile` | `setup`, `build`, `run`, `test` and `publish` targets |
| `src/lib.rs` | Your policy logic, written in Rust |
| `gcl.yaml` | Policy definition: the settings users fill in |
| `.project.yaml` | Project manifest used by PDK |
| `tests/` | Integration tests that `make test` runs |
| `target/` | Build output and generated assets, git-ignored |

## Hands-on: build, debug and practice

The daily loop is create once, then edit, build, test and run, and publish when it behaves.

### From idea to running policy

1. **Create:** `anypoint-cli-v4 pdk policy-project create --name my-policy`
2. **Set up:** `make setup`
3. **Edit:** settings in `gcl.yaml`, logic in `src/lib.rs`
4. **Build:** `make build`
5. **Test and run:** `make test`, then `make run`
6. **Publish:** `make publish`

### Debugging playbook

| Symptom | First move |
| --- | --- |
| "can't find crate for std" | Missing target: `rustup target add wasm32-wasip1` |
| `make`: no rule for target | Run `make help`, then `make setup` |
| Settings changes have no effect | Rebuild: `make build` regenerates assets from `gcl.yaml` |
| Wall of compiler errors | Fix the first one only; use `cargo check` for quick loops |
| Crate won't compile to WASM | It may need threads or sockets; choose a WASM-friendly one |
| Wrong behavior at runtime | `make run` for the playground, then read the logs |

### Commands at a glance

| rustup | cargo | make (PDK) |
| --- | --- | --- |
| `rustup show` | `cargo new --lib` | `make help` |
| `rustup update` | `cargo check` | `make setup` |
| `rustup target add` | `cargo build --release` | `make build` |
| `rustup default stable` | `cargo test` | `make test` |
| `rustup component add` | `cargo clippy` | `make run` |
|  | `cargo fmt` | `make publish` |

When stuck, start with `make help` and `cargo check`.

### Practice lab

- [ ] `rustup show`: confirm your toolchain and installed targets
- [ ] `cargo new --lib hello`: create a crate and read its `Cargo.toml`
- [ ] `cargo build --release`: find the output under `target/release`
- [ ] `cargo build --target wasm32-wasip1`: set `cdylib` in `Cargo.toml` and locate the `.wasm`
- [ ] `make help`: in a PDK project, list every available target

Next, follow the PDK "Create a project" guide on docs.mulesoft.com and run `make test`.

Summary in four lines: Rust writes it. Cargo builds it. WASM ships it. Envoy runs it.
