# Solana Bootcamp Environment Reference

**Purpose:** Bootcamp-aligned Solana/Anchor toolchain reference for WSL2 / Docker sandbox environment.

**Status:** Confirmed working — tested with `anchor init` + `anchor build` on 2026-07-29.

!!! WARNING TO AI AGENTS — READ THIS FIRST !!!
Do NOT guess or substitute versions, flags, URLs, or git tags. Copy the exact command from this file. If unsure, ask the user. The user has fired agents for improvising before.

---

## Version Variables

| Variable | Value | Source |
|----------|-------|--------|
| Solana CLI | 4.1.1 | `https://release.anza.xyz/v4.1.1/install` |
| Anchor CLI | 0.32.1 | `solana-foundation/anchor` tag `v0.32.1` (compiled from source) |
| Surfpool | latest | `https://run.surfpool.run/` (resolves to 1.5.0+) |
| Node.js | 24.10.0 | Binary install in `~/.local/lib/` |
| Yarn | latest | Via npm |
| Rust | stable | Via rustup |

**Note:** The official Solana bootcamp docs show Solana 3.0.10, but 4.1.1 is required on this system because Anchor 0.32.1's dependency tree (specifically `toml_parser v1.1.3+`) requires Rust edition2024 support, which the SBPF platform tools bundled with Solana 3.0.10 (Cargo 1.84.0) do not provide. Solana 4.1.1 ships with SBPF tools that include a newer Cargo.

## Full Workflow

A fresh setup follows this exact sequence:
```
1. Clean up old toolchain         (Run cleanup script)
2. Install Solana + Anchor + Node (Run install script — ~30-50 min for Anchor compile)
3. Enter Docker sandbox via oc    (oc — agentic terminal)
4. Verify versions                (single chained command)
5. Open second terminal via oc-bash (oc-bash — plain bash, same container)
6. Scaffold project               (anchor init <project_name>)
7. Build                          (anchor build)
8. Test                           (anchor test)
```

If `anchor build` panics with `toolchain.rs:357`, run `anchor build -- --force-tools-install` first, then `anchor build` again clean. This redownloads SBF platform-tools (~5 min) without reinstalling the full toolchain.

---

## Critical Env Vars

```bash
export CARGO_HOME="$HOME/.local/share/cargo"
export AVM_HOME="$HOME/.local/share/avm"
```

Must be set before any host install commands. Tools land in `~/.local/` which is the Docker volume mount point. Without these, binaries go to `~/.cargo/` and `~/.avm/` — invisible inside the container.

---

## Docker Image Env Vars & Symlinks

These are set at image build time and always active inside the container:

- `RUSTUP_HOME=/home/user/.local/share/rustup` — ensures rustup installs into the mounted `~/.local/` volume
- `CARGO_HOME=/home/user/.local/share/cargo` — ensures cargo installs into the mounted `~/.local/` volume
- `OPENCODE_IN_DOCKER=1` — signals to tools/scripts that they're running inside the sandbox

Symlinks:

- `~/.config/solana` -> `~/.local/share/solana/config` — Solana config redirect into persistent volume

---

## Entrypoint PATH

Set in `/entrypoint.sh`:

```
$HOME/.local/bin:/opt/venv/bin:$HOME/.local/share/cargo/bin:$HOME/.local/share/solana/install/active_release/bin:$PATH
```

Where `$HOME` is `/home/user` inside the container.

---

## oc Runner Behavior

### Container User

Inside Docker, the Dockerfile sets `USER user` (non-root, UID 1002, home `/home/user`), but the `oc` script overrides this at runtime with `--user $(id -u):$(id -g)` (UID 1000). This means the container effectively runs as the host user's UID, not the `user` user. Files baked into the image (like `~/.yarn`, `~/.npm`) must be owned by UID 1000 to be accessible. The host user is `yu` (home `/home/yu`). The `oc` runner maps `~/.local/` to `/home/user/.local/` inside the container. Any absolute path referencing `/home/yu/` will be invalid inside Docker — the `oc` script handles the `active_release` symlink fix automatically.

### Solana active_release Symlink Fix

The Solana installer creates an absolute symlink. The `oc` script rewrites it to a relative path before launching so it resolves correctly inside Docker (where the user is `user`, not `yu`).

### Home Directory Mapping

The `oc` script passes `-e HOME=/home/user` when starting the container. The host's `~/.local/` is mounted to `/home/user/.local/`. Everything under `~/.local/` is visible at the same relative path inside Docker (`~/.local/` resolves to `/home/user/.local/`). This is separate from the runtime UID — the process runs as UID 1000 but its HOME is `/home/user`.

### Volume Mounts (Solana/Anchor-relevant)

| Host path | Container path | Mode |
|-----------|---------------|------|
| `~/.local` | `/home/user/.local` | rw |
| `~/.cache` | `/home/user/.cache` | rw |

### Yarn/NPM Permissions Fix

The Dockerfile bakes `~/.yarn`, `~/.npm`, and `~/.yarnrc` into the image at build time, owned by UID 1000 (the container runtime user). This is necessary because `oc-bash` uses `docker exec` which does not run the entrypoint — these directories must exist in the image layer for yarn and npm to work without EACCES errors.

---

## Persistence Model

### What persists

| Path | Persists? | Why |
|------|-----------|-----|
| `~/.local/share/solana/` | Yes | Mounted rw into container |
| `~/.local/share/cargo/` | Yes | Mounted rw (cargo registry, binaries) |
| `~/.local/share/avm/` | Yes | Mounted rw |
| `~/.local/lib/` | Yes | Mounted rw (Node.js binary) |
| `~/.local/bin/` | Yes | Mounted rw (Node.js, surfpool binaries) |
| `~/.cache/` | Yes | Mounted rw (Solana platform tools cache) |
| `~/.npm/` | No | Inside container filesystem — recreate on fresh container |
| `~/.yarn/` | No | Inside container filesystem — recreate on fresh container |

### What does NOT persist

| Path | Persists? | Why |
|------|-----------|-----|
| `~/.nvm/` | No | Not mounted |
| `~/.avm/` | No | Not mounted — only `~/.local/share/avm` is visible |
| `~/.cargo/` | No | Not mounted — only `~/.local/share/cargo` is visible |
| `~/.rustup/` | No | Not mounted — only `~/.local/share/rustup` is visible |

---

## Install Procedure

### 1. Clean

Kill any running Docker sandboxes and remove all toolchain files from the host:

```bash
docker ps --filter name=oc-sandbox --format "{{.Names}}" 2>/dev/null | while read name; do
  docker kill "$name" 2>/dev/null || true
  docker rm "$name" 2>/dev/null || true
done
rm -rf "$HOME/.local/share/solana" "$HOME/.local/share/avm" "$HOME/.cache/solana"
rm -rf "$HOME/.local/share/cargo/bin/avm" "$HOME/.local/share/cargo/bin/anchor"
rm -rf "$HOME/.local/share/cargo/git/checkouts/anchor-*"
rm -f "$HOME/.local/bin/surfpool"
rm -rf "$HOME/.local/lib/node-v24.10.0-linux-x64"
rm -f "$HOME/.local/bin/node" "$HOME/.local/bin/npm" "$HOME/.local/bin/npx" "$HOME/.local/bin/yarn"
sed -i '/CARGO_HOME/d' "$HOME/.bashrc" 2>/dev/null || true
sed -i '/AVM_HOME/d' "$HOME/.bashrc" 2>/dev/null || true
sed -i '/active_release\/bin/d' "$HOME/.bashrc" 2>/dev/null || true
sed -i '/surfpool/d' "$HOME/.bashrc" 2>/dev/null || true
```

### 2. Rust

```bash
rustup update
```

### 3. Solana CLI 4.1.1

```bash
curl -sSfL https://release.anza.xyz/v4.1.1/install | sh
cd "$HOME/.local/share/solana/install"
RELEASE_DIR=$(ls -d release-* 2>/dev/null | head -1)
if [ -n "$RELEASE_DIR" ]; then
  ln -sfn "$RELEASE_DIR" active_release
fi
cd "$OLDPWD"
```

### 4. AVM + Anchor CLI 0.32.1

Compiled from source (~30-50 min). Ubuntu 22.04's GLIBC 2.35 is incompatible with pre-built Anchor binaries (which require GLIBC 2.39+).

```bash
export CARGO_HOME="$HOME/.local/share/cargo"
export AVM_HOME="$HOME/.local/share/avm"
mkdir -p "$CARGO_HOME/bin"
export PATH="$CARGO_HOME/bin:$PATH"
cargo install --git https://github.com/solana-foundation/anchor --tag v0.32.1 avm --force
cargo install --git https://github.com/solana-foundation/anchor --tag v0.32.1 anchor-cli --force
```

### 5. Surfpool

```bash
curl -sL https://run.surfpool.run/ | bash
```

### 6. Node.js 24.10.0

Binary install to `~/.local/lib/` with relative symlinks (survives Docker restart):

```bash
mkdir -p "$HOME/.local/lib" "$HOME/.local/bin"
curl -sS https://nodejs.org/dist/v24.10.0/node-v24.10.0-linux-x64.tar.xz | tar -xJ -C "$HOME/.local/lib/"
ln -sfn "../lib/node-v24.10.0-linux-x64/bin/node" "$HOME/.local/bin/node"
ln -sfn "../lib/node-v24.10.0-linux-x64/bin/npm" "$HOME/.local/bin/npm"
ln -sfn "../lib/node-v24.10.0-linux-x64/bin/npx" "$HOME/.local/bin/npx"
"$HOME/.local/bin/npm" install --global yarn
```

### 7. Persist env vars

```bash
grep -q "CARGO_HOME" "$HOME/.bashrc" 2>/dev/null || echo 'export CARGO_HOME="$HOME/.local/share/cargo"' >> "$HOME/.bashrc"
grep -q "AVM_HOME" "$HOME/.bashrc" 2>/dev/null || echo 'export AVM_HOME="$HOME/.local/share/avm"' >> "$HOME/.bashrc"
grep -q "active_release/bin" "$HOME/.bashrc" 2>/dev/null || echo 'export PATH="$HOME/.local/share/solana/install/active_release/bin:$HOME/.local/share/cargo/bin:$HOME/.local/share/avm/bin:$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
```

---

## Verify Inside Docker

After install, enter the Docker sandbox (`oc` or `oc-bash`) and verify:

```bash
rustc --version && solana --version && anchor --version && surfpool --version && node --version && yarn --version
# Expected: rustc 1.9x+, solana-cli 4.1.1, anchor-cli 0.32.1, surfpool 1.5.0+, node v24.10.0, yarn 1.22.x
```

---

## Node.js Binary Install

Node.js is installed as a static binary into `~/.local/lib/` with relative symlinks in `~/.local/bin/`. Relative symlinks (e.g. `../lib/node-v24.10.0-linux-x64/bin/node`) resolve correctly both on host (`/home/yu/`) and inside Docker (`/home/user/`) because `~/.local/bin/../lib/` is the same directory on both sides of the mount.

### Upgrade

```bash
curl -sS https://nodejs.org/dist/v26.0.0/node-v26.0.0-linux-x64.tar.xz | tar -xJ -C "$HOME/.local/lib/"
ln -sfn "../lib/node-v26.0.0-linux-x64/bin/node" "$HOME/.local/bin/node"
ln -sfn "../lib/node-v26.0.0-linux-x64/bin/npm" "$HOME/.local/bin/npm"
ln -sfn "../lib/node-v26.0.0-linux-x64/bin/npx" "$HOME/.local/bin/npx"
rm -rf "$HOME/.local/lib/node-v24.10.0-linux-x64"
```

---

## Scaffold, Build & Test

Inside Docker (via oc-bash — second terminal, same container):

```bash
anchor init <project_name> && cd <project_name> && yarn add @coral-xyz/anchor @solana/web3.js && anchor build && cd ..
```

First `anchor build` downloads SBF platform tools (~2-5 min). Subsequent builds use cache (~30s).

---

## Clean Reset

Run the cleanup script (see below) to remove all toolchain files from the host. This does NOT touch project directory files (AGENTS.md, README.md, TODO.md, etc.).

---

## Critical Rules

1. **Anchor 0.32.1 uses `@coral-xyz/anchor`** npm package. Do NOT use `@anchor-lang/core` — that is for Anchor 1.x only.
2. **Do NOT add `solana-program` as a direct dependency** in Cargo.toml. Anchor 0.32.1 exports needed Solana types through its own crates.
3. **Anchor CLI must be compiled from source** on Ubuntu 22.04. Pre-built binaries require GLIBC 2.39+, but Ubuntu 22.04 ships with GLIBC 2.35. Compiling from source avoids this.
4. **Always check actual versions first** with `rustc --version`, `solana --version`, `anchor --version` before debugging build errors.
5. **Do NOT run `cargo install` inside the agent** — use a host terminal. The agent will crash the WSL terminal.
6. **Use the two-terminal workflow:** one `oc` terminal for OpenCode (agentic), one `oc-bash` terminal for resource-intensive commands like `anchor build`.
7. **If `anchor build` panics with `toolchain.rs:357`** or reports "toolchain corrupted", run `anchor build -- --force-tools-install` first, then `anchor build` again clean. This redownloads SBF platform-tools without reinstalling the full toolchain.

---

## Install Script

Write this to `/tmp/claude-ops.sh` and run `bash /tmp/claude-ops.sh` from a host terminal:

```bash
#!/bin/bash
set -e

export CARGO_HOME="$HOME/.local/share/cargo"
export AVM_HOME="$HOME/.local/share/avm"

echo "=== 1. Clean ==="
docker ps --filter name=oc-sandbox --format "{{.Names}}" 2>/dev/null | while read name; do
  docker kill "$name" 2>/dev/null || true
  docker rm "$name" 2>/dev/null || true
done
rm -rf "$HOME/.local/share/solana" "$HOME/.local/share/avm" "$HOME/.cache/solana"
rm -rf "$HOME/.local/share/cargo/bin/avm" "$HOME/.local/share/cargo/bin/anchor"
rm -rf "$HOME/.local/share/cargo/git/checkouts/anchor-*"
rm -f "$HOME/.local/bin/surfpool"
rm -rf "$HOME/.local/lib/node-v24.10.0-linux-x64"
rm -f "$HOME/.local/bin/node" "$HOME/.local/bin/npm" "$HOME/.local/bin/npx" "$HOME/.local/bin/yarn"
sed -i '/CARGO_HOME/d' "$HOME/.bashrc" 2>/dev/null || true
sed -i '/AVM_HOME/d' "$HOME/.bashrc" 2>/dev/null || true
sed -i '/active_release\/bin/d' "$HOME/.bashrc" 2>/dev/null || true
sed -i '/surfpool/d' "$HOME/.bashrc" 2>/dev/null || true

echo "=== 2. Rust ==="
rustup update

echo "=== 3. Solana CLI 4.1.1 ==="
curl -sSfL https://release.anza.xyz/v4.1.1/install | sh
cd "$HOME/.local/share/solana/install"
RELEASE_DIR=$(ls -d release-* 2>/dev/null | head -1)
if [ -n "$RELEASE_DIR" ]; then
  ln -sfn "$RELEASE_DIR" active_release
fi
cd "$OLDPWD"

echo "=== 4. AVM + Anchor CLI 0.32.1 compiled from source (30-50 min) ==="
mkdir -p "$CARGO_HOME/bin"
export PATH="$CARGO_HOME/bin:$PATH"
cargo install --git https://github.com/solana-foundation/anchor --tag v0.32.1 avm --force
cargo install --git https://github.com/solana-foundation/anchor --tag v0.32.1 anchor-cli --force

echo "=== 5. Surfpool ==="
curl -sL https://run.surfpool.run/ | bash

echo "=== 6. Node.js 24.10.0 ==="
mkdir -p "$HOME/.local/lib" "$HOME/.local/bin"
curl -sS https://nodejs.org/dist/v24.10.0/node-v24.10.0-linux-x64.tar.xz | tar -xJ -C "$HOME/.local/lib/"
ln -sfn "../lib/node-v24.10.0-linux-x64/bin/node" "$HOME/.local/bin/node"
ln -sfn "../lib/node-v24.10.0-linux-x64/bin/npm" "$HOME/.local/bin/npm"
ln -sfn "../lib/node-v24.10.0-linux-x64/bin/npx" "$HOME/.local/bin/npx"
"$HOME/.local/bin/npm" install --global yarn

echo "=== 7. Persist env vars ==="
grep -q "CARGO_HOME" "$HOME/.bashrc" 2>/dev/null || echo 'export CARGO_HOME="$HOME/.local/share/cargo"' >> "$HOME/.bashrc"
grep -q "AVM_HOME" "$HOME/.bashrc" 2>/dev/null || echo 'export AVM_HOME="$HOME/.local/share/avm"' >> "$HOME/.bashrc"
grep -q "active_release/bin" "$HOME/.bashrc" 2>/dev/null || echo 'export PATH="$HOME/.local/share/solana/install/active_release/bin:$HOME/.local/share/cargo/bin:$HOME/.local/share/avm/bin:$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"

echo ""
echo "=== Install complete! ==="
echo "Run: source ~/.bashrc"
echo "Then verify: rustc --version && solana --version && anchor --version && surfpool --version && node --version && yarn --version"
```

---

## Cleanup Script

Write this to `/tmp/cleanup-solana.sh` and run `bash /tmp/cleanup-solana.sh` from a host terminal:

```bash
#!/bin/bash
set -e

echo "=== Killing any running oc-sandbox Docker containers ==="
docker ps --filter name=oc-sandbox --format "{{.Names}}" 2>/dev/null | while read name; do
  docker kill "$name" 2>/dev/null || true
  docker rm "$name" 2>/dev/null || true
done

echo "=== Removing Solana toolchain ==="
rm -rf "$HOME/.local/share/solana"
rm -rf "$HOME/.cache/solana"

echo "=== Removing Anchor / AVM ==="
rm -rf "$HOME/.local/share/avm"

echo "=== Removing cargo build cache (Anchor-related) ==="
rm -rf "$HOME/.local/share/cargo/git/checkouts/anchor-*"
rm -rf "$HOME/.local/share/cargo/bin/avm"
rm -rf "$HOME/.local/share/cargo/bin/anchor"

echo "=== Removing Surfpool ==="
rm -f "$HOME/.local/bin/surfpool"

echo "=== Removing Node.js 24.10.0 binary install ==="
rm -rf "$HOME/.local/lib/node-v24.10.0-linux-x64"
rm -f "$HOME/.local/bin/node" "$HOME/.local/bin/npm" "$HOME/.local/bin/npx" "$HOME/.local/bin/yarn"

echo "=== Removing env vars from ~/.bashrc ==="
sed -i '/CARGO_HOME/d' "$HOME/.bashrc"
sed -i '/AVM_HOME/d' "$HOME/.bashrc"
sed -i '/active_release\/bin/d' "$HOME/.bashrc"
sed -i '/surfpool/d' "$HOME/.bashrc"

echo ""
echo "=== Cleanup complete ==="
echo "All global toolchain files removed. Project files untouched."
echo "Next: bash /tmp/claude-ops.sh"
```

---

## Bootcamp Workshop Workflow

**Location:** `~/solana_proj/bootcamp/new_bootcamp/developer-bootcamp-2024/`

Contains 13 Solana bootcamp projects (`project-1-favorites` through `project-13-getting-to-production`), each with working program code and tests.

### Single-Scaffold Hot-Swap Workflow

Use one scaffold to build, run, and test all projects without `anchor init` each time.

**Setup (once):**
```bash
anchor init testbed
cd testbed
```

**Per-project cycle:**
1. Swap working files into the `testbed` scaffold
2. Build: `anchor build`
3. Start local validator: `solana-test-validator`
4. Deploy & test: `anchor test`

### Learning Progression

Start with `project-1-favorites` and work forward. Each project teaches different concepts (PDAs, CPIs, token operations, lending, security).

---