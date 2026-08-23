# The Anchor Validation Tree

```
                        [ YOUR STRUCT ]
                              │
         ┌────────────────────┴────────────────────────────────────────────────────────┐
         ▼                     ▼                        ▼                              ▼
   🛠️ ACCOUNT TYPES       📋 ACCOUNT              📦 ACCOUNT FIELDS            ⚙️ ACCOUNT METHODS
 (What kind of box?)     CONSTRAINTS             (What's inside the box?)   (What can you do with it?)
                         (What rules?)
         │                     │                        │                              │
         ├─ Native Security    ├─ Operational Actions   ├─ The Golden Rule            ├─ Box Transformers
         ├─ Standard Data Molds├─ Financial Settings    │  (.key())                   │  (.to_account_info())
         ├─ Token-Specific     ├─ Identity, Routing &  ├─ TokenAccount Fields        │  (.as_ref() / .to_le_bytes())
         │  Mints              │  Math                 ├─ Mint Fields                 └─ ID Grabbers
         └─ Program Workers    └─ Bouncer Custom       └─ Custom Struct Fields          ├─ ID Grabbers
            & Wildcards           Checks                                                   (System::id(),
                                                                                              Token::id())
                                                                                         └─ Data Writers
                                                                                             (set_inner())
```

## 🛠️ BRANCH 1: Account Types (The Hardware Molds)

**Technical Definition:** The Rust wrappers that define what kind of item you are bringing into the transaction.

**Layman Analogy:** Deciding whether you are picking up a smartphone, a filing folder, or an identity badge.

### 🛡️ Category 1A: Native Security Molds

These handle user identities and transaction permissions.

**`Signer<'info>`**

Layman: An authorized signature. It proves a real human clicked "approve" on their wallet screen and consented to this transaction.

**`SystemAccount<'info>`**

Layman: A plain, empty wallet address. It hasn't signed anything, but you need its address to look at it or send it standard SOL coins.

### 📂 Category 1B: Standard Data Molds

These handle the storage of custom information.

**`Account<'info, CustomStruct>`**

Layman: A rigid, custom filing folder. You use this to store your own uniquely designed data models, like your Escrow trade terms.

**`Box<Account<'info, T>>`**

Layman: The Flat-Pack Furniture Trick. Solana transactions have a very strict memory limit (called the stack). If you try to bring too many large accounts into a single function (like in an AddLiquidity struct), the system will crash out of memory. Wrapping an account in `Box<...>` tells the computer to store that massive folder in a larger, secondary memory room (the heap) instead.

Rule of Thumb: Use `Box` whenever your struct starts having more than 5 or 6 data accounts to prevent stack overflow crashes.

### 🪙 Category 1C: Token-Specific Mints & Ledgers

These handle the specialized data layouts required for crypto tokens.

**`InterfaceAccount<'info, TokenAccount>`**

Layman: A flexible bank ledger sheet. It tracks how many tokens a specific address owns, and it can adapt to both old and new token formats.

**`InterfaceAccount<'info, Mint>`**

Layman: A flexible currency certificate. It stores the rules for a specific coin, like its name, total supply, and decimal places.

**`Account<'info, Mint>`** & **`Account<'info, TokenAccount>`**

Layman: The Rigid Brand. Unlike `InterfaceAccount`, these only accept the original legacy SPL Token program. They will reject any Token Extensions (Token-2022). Use these when you want to lock your pool to classic tokens only.

### 🏭 Category 1D: Program Workers & Wildcards

These bring the executable code engines or global system variables into the room.

**`Program<'info, ProgramName>`**

Layman: A rigid automated power tool. A global system contract (like the Solana System Program) that only has one unchanging version.

**`Interface<'info, InterfaceName>`**

Layman: A universal adapter power tool. A code framework (like TokenInterface) that can run commands on multiple versions of a program seamlessly.

**`Sysvar<'info, Rent>`**

Layman: The Live Tax Rate Board. A Sysvar is a special, global window into Solana's current live state. The Rent sysvar is like a calculator that tells your program exactly how much standard SOL rent a new account must pay per byte to exist on the blockchain.

---

## 📋 BRANCH 2: Account Constraints (The Security Settings)

**Technical Definition:** The attributes written inside the `#[account(...)]` brackets that Anchor checks before running your code.

**Layman Analogy:** The specific background checks or rules you apply to an account (e.g., "Must be unlocked," "Must be paid for," "Must belong to Bob").

### ⚡ Category 2A: Operational Actions

These tell Solana to physically create or alter storage space on the blockchain.

**`init`**

Layman: The "Create File" command. Tells Solana that this box does not exist yet and needs to be manufactured right now.

**`mut`** (short for mutable)

Layman: The "Unlock File" command. By default, all accounts are read-only. `mut` unlocks the folder so your program is allowed to write new data into it.

### 💰 Category 2B: Financial & Space Settings

These handle the digital rent and physical sizing of your blockchain storage.

**`payer = <name>`**

Layman: The "Bill Payer" setting. Tells Solana whose wallet should be charged the tiny SOL fee required to create a new `init` account.

**`space = <number>`**

Layman: The "Drive Space Allocation." Reserves the exact number of bytes this filing folder is allowed to occupy on the blockchain disk.

### 🎯 Category 2C: Identity, Routing & Math

These guarantee that you are working with the correct token systems, owners, and addresses.

**`mint::token_program = <name>`**

Layman: The "Checkbook Validator." Tells a Mint account exactly which Token Program Worker it must look at to verify its rules.

**`associated_token::mint = <name>`**

Layman: The "Coin Type Lock." Tells a token wallet pocket that it is only allowed to hold one specific type of token (e.g., strictly USDC).

**`associated_token::authority = <name>`**

Layman: The "Keyholder Designation." Locks the token pocket so only one specific account or contract has the right to spend from it.

**`seeds = [b"pool", lp_mint.key().as_ref()]`**

Layman: The Unhackable Safe Combo. Instead of giving the pool a random address, you are giving it a mathematically calculated address based on a word ("pool") and the identity of the LP token mint. Because it is calculated by a strict formula, nobody can steal or fake the location of this pool.

**`bump`**

Layman: The Secret Key-Turn. When generating an unhackable address (PDA) using seeds, Solana needs a tiny number (a "bump") to make the math work out perfectly so it doesn't conflict with a real user's wallet. Writing just `bump` tells Anchor to automatically calculate that number for you when creating the account.

**`bump = pool.bump`**

Layman: The Saved Combo. When loading an existing pool (like in AddLiquidity), you don't want Solana to waste energy recalculating the secret number. This tells the guard: "Use the exact secret bump number we already saved inside the pool data folder earlier."

### 🔒 Category 2D: Bouncer Custom Checks

When standard settings like `associated_token::mint` aren't specific enough, you write your own security rules.

**`constraint = <expression> @ <ErrorName>`**

Layman: The Bouncer's Custom ID Check. You write your own security rule using `==` (must equal). The `@ ErrorName` part tells the guard: "If this rule is broken, immediately stop the transaction and print this exact error message on the user's screen."

**`constraint = vault_a.mint == token_mint_a.key() @ StableSwapError::InvalidVault`**

Layman: "Hey vault_a, show me your ID. If the coins inside you do not match token_mint_a, get out! (Throw InvalidVault error)."

**`constraint = vault_a.owner == pool.key() @ StableSwapError::InvalidVault`**

Layman: "Hey vault_a, who owns you? If you don't belong strictly to this pool account, you're a fake! Get out!"

**`constraint = lp_mint.key() == pool.lp_mint @ StableSwapError::InvalidMint`**

Layman: "Hey user, you brought an LP Mint to print pool tokens. If this mint address doesn't match the official LP mint address written inside our pool folder, you are trying to print counterfeit money! Get out!"

---

## 📦 BRANCH 3: Account Fields (What's Inside the Box?)

**Technical Definition:** The fields and methods you can access on a Solana account once it's been deserialized inside your program.

**Layman Analogy:** Opening the box and seeing what labels and drawers are inside — some come pre-printed by the factory, others are custom-labeled by the developer.

> **🔥 Golden Rule:** `.key()` works on absolutely everything. If you want the blockchain address of any account — Signer, TokenAccount, Mint, custom struct, program, anything — append `.key()` to get it.

### 💳 Category 3A: TokenAccount Fields (Bank Ledger)

A `TokenAccount` (or `InterfaceAccount<'info, TokenAccount>`) has these built-in labels:

**`.mint`**

Layman: The coin label. Tells you what kind of token is inside this wallet pocket — e.g., "this pocket holds USDC."

**`.owner`**

Layman: The keyholder name. Tells you who has the authority to spend or transfer tokens out of this account.

**`.amount`**

Layman: The balance. Tells you exactly how many tokens are sitting in this account right now.

### 🏭 Category 3B: Mint Fields (Currency Certificate)

A `Mint` (or `InterfaceAccount<'info, Mint>`) has these built-in labels:

**`.decimals`**

Layman: The slice guide. Tells you how many decimal places this coin supports — 6 means you can have 0.000001 as the smallest unit, 9 means 0.000000001.

**`.supply`**

Layman: The total circulation. Tells you how many of this coin exist in the entire world right now.

### 🧩 Category 3C: Custom Struct Fields (Your Own Blueprints)

A custom struct like `Pool` or `Escrow` has **no built-in labels**. The developer writes every field from scratch.

Layman: A blank filing cabinet. The factory didn't print any labels — you have to look at the `pub struct Pool { ... }` definition to see what the developer named everything (e.g., `.lp_mint`, `.bump`, `.token_a`).

There is no shortcut rule. Open the struct definition and read the field names.

---

## ⚙️ BRANCH 4: Account Methods (What Can You Do With It?)

**Technical Definition:** The methods you call on account variables or program types to transform or identify them within your program logic.

**Layman Analogy:** The tools and adapters you use to make a box fit into a different machine or look up a building's registration number.

### 📦 Category 4A: Box Transformers (Methods on Storage Boxes)

These are methods called on individual account variables (like `ctx.accounts.vault`) to change their data format.

**`.to_account_info()`**

Layman: The Universal Photocopy. Anchor gives you high-tech tools like `InterfaceAccount` and `Signer`. But raw Solana and external contracts don't know what Anchor is — they only understand a raw type called `AccountInfo`. `.to_account_info()` strips off the Anchor label and converts it into a raw, universal Solana data packet that any program can accept.

Most Common Use Case: Every Cross-Program Invocation (CPI) — when your contract calls another contract, like telling the Token Program to execute a transfer.

**`.as_ref()`**

Layman: The Raw Byte Reader. Solana's unhackable safe-combo generator (`seeds`) is extremely picky — it only accepts lists of raw bytes. `.as_ref()` takes a public key address and reads it as a raw list of bytes.

Example: `seeds = [b"pool", lp_mint.key().as_ref()]`

**`.to_le_bytes()`**

Layman: The Number Chopper. Takes a normal number (like a `u64` trade seed) and chops it up into raw computer bytes that Solana's seed generator can read.

### 🔍 Category 4B: ID Grabbers (Static Program Calls)

These are static function calls on the Program Worker class itself (notice the `::` double colon — no dot, no instance variable).

**`System::id()`**

Layman: "Give me the official master address of the Solana Operating System." Instead of memorizing `11111111111111111111111111111111`, you call this shortcut.

**`Token::id()`**

Layman: "Give me the official master address of the original Token Program."

**`AssociatedToken::id()`**

Layman: "Give me the official master address of the Associated Token Account program."

### ✍️ Category 4C: Data Writers (Methods on Account Data)

These are methods called on account variables to write new data *into* the box — unlike Box Transformers, which only change the format.

**`.set_inner(data)`**

Layman: The Total Rewrite. When you `init` a new account, it starts as a blank, zeroed-out slate. `set_inner` fills it with your struct's data all at once — like stamping the entire blueprint onto a fresh sheet of paper.

Most Common Use Case: Immediately after `init` in a `create_pool` / `initialize` instruction — you build the full `Pool` struct, then call `pool.set_inner(Pool { ... })` to write it all to the new account.

Example: `ctx.accounts.pool.set_inner(Pool { lp_mint: lp_mint.key(), bump: ctx.bumps.pool })`

---

## How to use this tree when reading your code

When you look at a line like `pub vault: InterfaceAccount<'info, TokenAccount>`, you can use this reference to instantly translate it:

1. **Branch 1 (Account Types)** → `InterfaceAccount<'info, TokenAccount>` = a *flexible bank ledger sheet*.
2. **Branch 2 (Account Constraints)** → Has `init`, `payer`, and `associated_token` settings = an **operational action** creating a brand-new sub-pocket paid for by the maker.
3. **Branch 3 (Account Fields)** → Once inside the function, you can read `vault.mint` (what coin), `vault.owner` (who controls it), and `vault.amount` (how many).
4. **Branch 4 (Box Transformers)** → When doing a CPI transfer, you'll need `vault.to_account_info()` to convert it into a raw packet the Token Program can read.

**Another example:** `pub pool: Box<Account<'info, Pool>>` with `seeds = [b"pool", ...], bump, constraint = ...`

1. **Branch 1** → `Box<Account<'info, Pool>>` = a *flat-pack filing cabinet* (heap-allocated to avoid stack overflow).
2. **Branch 2, seeds** → This pool's address is a *mathematically calculated safe combo* derived from the seed phrase.
3. **Branch 2, bump** → The *secret key-turn* that makes the PDA math work.
4. **Branch 2, constraint** → A *bouncer check* that runs before the function executes to verify identities.
5. **Branch 3** → No built-in fields — look at `pub struct Pool` to see custom labels like `pool.lp_mint` and `pool.bump`.
6. **Branch 4, seeds** → The `lp_mint.key().as_ref()` inside the seeds is a *Box Transformer* — reading the key as raw bytes for the safe combo generator.
7. **Branch 4, Data Writers** → After `init`, `pool.set_inner(Pool { ... })` does a *total rewrite* to fill the blank slate with the initial pool data.

**One more:** `Signer` or `SystemAccount`:

1. **Branch 1** → *An authorized signature* or *a plain wallet address*.
2. **Branch 3, Golden Rule** → Use `.key()` to get their blockchain address for comparisons or transfers.

**Yet another:** `pub token_program: Program<'info, Token>`:

1. **Branch 1** → *A rigid automated power tool* — the Token Program Worker.
2. **Branch 2** → Often referenced as `token_program` in the `#[account(...)]` brackets to tell the Token Program which worker to use.
3. **Branch 4, ID Grabbers** → Use `Token::id()` to fetch its official master address — no need to memorize the long 32-byte string.
4. **Branch 4, Box Transformers** → When doing a CPI to the token program, you'll pass `token_program.to_account_info()` as the raw program reference.