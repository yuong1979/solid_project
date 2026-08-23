# Solana Bootcamp Notes

Bootcamp notes, wallet addresses, deployment targets, developer templates, and
tutorial scratchpad. Not part of the install/setup procedure — see
`BOOTCAMP-ENV.md` for that.

---

## Keypair Divergence (Host vs Docker)

The `~/.config/solana` symlink inside the Docker container
(`~/.config/solana` -> `~/.local/share/solana/config`) means the host and
Docker Solana CLIs use **different keypair files**:

| Environment | Keypair location |
|---|---|
| Host | `~/.config/solana/id.json` |
| Docker (container) | `~/.config/solana/id.json` (resolves to `~/.local/share/solana/config/id.json`) |
| Docker (host filesystem) | `/home/yu/.local/share/solana/config/id.json` |

After a fresh toolchain install, the Docker keypair does not exist. Run
`solana-keygen new` inside the container to create one.

**To use your existing host keypair inside Docker:**

```bash
cp ~/.config/solana/id.json ~/.local/share/solana/config/id.json
```

Having separate keypairs is fine — just keep track of which address you've
used for deployments, testnet airdrops, etc.

---

## Scratchpad

Use this space for other Docker-specific Solana notes, wallet addresses,
deployment targets, or workflow tips you discover along the way.

### Tutorials Repo

https://github.com/solana-foundation/solana-bootcamp-2026

### Docker Keypair

Generated on 2026-07-30:
- **Address:** `6Dr5mKB4ZD2kAR9PRDAnYybJGEFX1rHbrG5z4idGmpm3`
- **Keypair file:** `/home/user/.config/solana/id.json` (resolves to `~/.local/share/solana/config/id.json`)
- **Seed phrase:** rough shine assault offer civil select horn crash above next opera dizzy

### DevNet Airdrop

- **URL:** https://faucet.solana.com/
- Paste your address above to request DevNet SOL.
- Current balance: 5 SOL (checked 2026-07-30)

### Developer Templates

- **URL:** https://solana.com/developers/templates
- Pre-built starters for real dApps (frontend + Anchor program together).
- Most relevant for your stack: `nextjs-anchor` (Next.js + Tailwind + Anchor vault program).
- Use these when you're ready to build a real app with a UI and deploy.
- **CLI equivalent:** `npx create-solana-dapp` — scaffolds a new project interactively (CLI frontend for the templates above).

### AI & Dev Skills

- **Awesome Solana AI:** https://github.com/solana-foundation/awesome-solana-ai
  Curated list of AI tools, agents, and resources for Solana development —
  LLM prompts, code generators, audit helpers, and more.

- **Solana Dev Skill:** https://github.com/solana-foundation/solana-dev-skill
  A portable skill/recipe for AI coding assistants (Claude, Cursor, etc.)
  that teaches them Solana patterns — Anchor 1.x idioms, PDAs, CPI, etc.
  Mentioned in the bootcamp as a way to make your AI agent Solana-aware.