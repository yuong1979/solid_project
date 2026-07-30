# Bootcamp Vault — Implementation Plan

## Goal

One active Anchor scaffold (`testbed/`). All tutorials stored cold in a vault
(`vault/`). A `/switch-tutorial` command replaces the active project's source
files with the requested tutorial's files. No multi-project confusion, no
duplicate node_modules.

## Design

### Vault structure

```
/workspace/vault/
  project-1-favorites/
    Anchor.toml
    programs/favorites/src/lib.rs
    tests/favorites.ts
    app/                     (if the tutorial has a frontend)
  project-2-voting/
    ...
  project-3-escrow/
    ...
  ...
```

Each vault entry is self-contained. It has everything needed to build & test
that project inside a clean `anchor init` scaffold.

### Active scaffold

`/workspace/testbed/` — the existing `anchor init` project. It holds:
- `programs/testbed/` → replaced on switch
- `tests/` → replaced on switch
- `app/` → replaced on switch
- `Anchor.toml` → replaced on switch (carries the correct program name & ID)

### Switch script

Location: `/workspace/scripts/switch.sh`

What it does:
1. Clear `testbed/programs/*`, `testbed/tests/*`, `testbed/app/*`
2. Copy `vault/<project-name>/programs` → `testbed/programs`
3. Copy `vault/<project-name>/tests` → `testbed/tests`
4. Copy `vault/<project-name>/app` → `testbed/app` (if exists)
5. Copy `vault/<project-name>/Anchor.toml` → `testbed/Anchor.toml`
6. Run `yarn install` in `testbed/` (frontend deps may differ)
7. Print success + next steps

No git stash, no save-back, no diff. Discard old changes, load new project.

### OpenCode command

File: `~/.config/opencode/commands/switch-tutorial.md`

Lets the agent (or user) run `/switch-tutorial project-1-favorites` from
inside a session. The command delegates to the bash script.

## Implementation Steps

### Step 1: Clone bootcamp repo & populate vault

```
git clone https://github.com/solana-foundation/solana-bootcamp-2026 \
  /tmp/bootcamp-2026
```

For each project directory in the cloned repo, copy the relevant files into
`/workspace/vault/<project-name>/`:
- `programs/` directory
- `tests/` directory
- `app/` directory (if exists)
- `Anchor.toml` (if exists, otherwise generate one from the project's
  declare_id)

### Step 2: Write switch script

`/workspace/scripts/switch.sh <project-name>`

Bash script, ~40 lines. Uses `cp -r` for copy, `rm -rf` for cleanup. Validates
the vault entry exists before proceeding.

### Step 3: Create OpenCode command

`~/.config/opencode/commands/switch-tutorial.md`

Frontmatter + instructions telling the agent to run the script when the user
invokes `/switch-tutorial`.

### Step 4: Test

- Switch to a project: `bash /workspace/scripts/switch.sh project-1-favorites`
- Run `anchor build` in testbed — verify it compiles
- Switch to another project: `bash /workspace/scripts/switch.sh project-2-voting`
- Run `anchor build` again — verify it compiles
- Run `anchor test` — verify tests pass
- Restart the Docker container, run the script again — verify the script
  survives the restart

## Edge Cases

- **Vault entry doesn't exist** → script prints error + lists available projects
- **No `app/` directory** → skip the copy, no error
- **No `Anchor.toml` in vault entry** → script errors out (essential for build)
- **Partial switch failure** → script exits on first error (`set -e`)

## Verification

After implementation, the user should be able to:
1. Run `/switch-tutorial project-1-favorites` in-session
2. Run `anchor build` — green
3. Run `anchor test` — green
4. Switch to any other project, repeat 2-3
5. Close the container, reopen, repeat — still works