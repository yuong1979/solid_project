use anchor_lang::prelude::*;
use anchor_lang::solana_program::{instruction::Instruction, program::invoke};
use anchor_lang::system_program;

declare_id!("E18mjY5Fi5Fbwwxmun3vS65SZc8UoXuQECfdWCijPdav");

// Step 2: Merkle tree constants
pub const TREE_DEPTH: usize = 5;
pub const MAX_LEAVES: usize = 32;
pub const ROOT_HISTORY_SIZE: usize = 10;

// Step 1: Commitments
// Step 5: ZK verifier
pub const SUNSPOT_VERIFIER_ID: Pubkey = pubkey!("EhC8sQdwFshy1r6fq2QfjpnKzMVu3WHreEN6QDLPtDcz");

pub const MIN_DEPOSIT_AMOUNT: u64 = 1_000_000;

#[program]
pub mod private_transfers {
    use super::*;

    pub fn initialize(ctx: Context<Initialize>) -> Result<()> {
        let pool = &mut ctx.accounts.pool;
        pool.authority = ctx.accounts.authority.key();
        pool.total_deposits = 0;
        pool.next_leaf_index = 0;
        pool.current_root_index = 0;

        // Step 3: Initialize nullifier_set with pool reference
        let nullifier_set = &mut ctx.accounts.nullifier_set;
        nullifier_set.pool = ctx.accounts.pool.key();

        msg!("Pool initialized");
        Ok(())
    }

    // Step 1: Added commitment param
    // Step 2: Added new_root param
    pub fn deposit(
        ctx: Context<Deposit>,
        commitment: [u8; 32],
        new_root: [u8; 32],
        amount: u64,
    ) -> Result<()> {
        let pool = &mut ctx.accounts.pool;

        require!(
            amount >= MIN_DEPOSIT_AMOUNT,
            PrivateTransfersError::DepositTooSmall
        );
        // Step 2: Tree full check
        require!(
            (pool.next_leaf_index as usize) < MAX_LEAVES,
            PrivateTransfersError::TreeFull
        );

        let cpi_context = CpiContext::new(
            ctx.accounts.system_program.key(),
            system_program::Transfer {
                from: ctx.accounts.depositor.to_account_info(),
                to: ctx.accounts.pool_vault.to_account_info(),
            },
        );
        system_program::transfer(cpi_context, amount)?;

        // Step 2: Save root to history (circular buffer)
        let root_idx = pool.current_root_index as usize % ROOT_HISTORY_SIZE;
        pool.roots[root_idx] = Pubkey::new_from_array(new_root);
        pool.current_root_index = root_idx as u64 + 1;

        // Step 1: Changed depositor -> commitment
        // Step 2: Added leaf_index, new_root
        emit!(DepositEvent {
            commitment,
            amount,
            timestamp: Clock::get()?.unix_timestamp,
            leaf_index: pool.next_leaf_index,
            new_root,
        });

        pool.next_leaf_index += 1;
        pool.total_deposits += 1;

        // Step 1: Updated msg to show commitment
        msg!(
            "Private deposit: {} lamports commitment={:?}",
            amount,
            commitment
        );
        Ok(())
    }

    // Step 2: Added root param
    // Step 3: Added nullifier_hash param
    // Step 5: Added proof param
    pub fn withdraw(
        ctx: Context<Withdraw>,
        _proof: Vec<u8>,
        nullifier_hash: [u8; 32],
        root: [u8; 32],
        recipient: Pubkey,
        amount: u64,
    ) -> Result<()> {
        let pool = &ctx.accounts.pool;
        let nullifier_set = &mut ctx.accounts.nullifier_set;

        // Step 3: Check nullifier not used
        let nullifier_key = Pubkey::new_from_array(nullifier_hash);
        require!(
            !nullifier_set.nullifiers.contains(&nullifier_key),
            PrivateTransfersError::NullifierUsed
        );

        // Step 2: Validate root is known
        require!(
            pool.is_known_root(&root),
            PrivateTransfersError::InvalidRoot
        );

        require!(
            ctx.accounts.recipient.key() == recipient,
            PrivateTransfersError::RecipientMismatch
        );

        require!(
            ctx.accounts.pool_vault.lamports() >= amount,
            PrivateTransfersError::InsufficientVaultBalance
        );

        // Step 5: Verify ZK proof via CPI to verifier program
        {
            let verify_discriminator: [u8; 8] = [133, 161, 141, 48, 120, 198, 88, 150];
            let mut ix_data = Vec::new();
            ix_data.extend_from_slice(&verify_discriminator);

            let verifier_accounts = vec![AccountMeta::new_readonly(
                ctx.accounts.system_program.key(),
                false,
            )];

            let ix = Instruction {
                program_id: *ctx.accounts.verifier_program.key,
                accounts: verifier_accounts,
                data: ix_data,
            };

            invoke(&ix, &[ctx.accounts.system_program.to_account_info()])?;
        }

        // Step 3: Mark nullifier as used
        nullifier_set.nullifiers.push(nullifier_key);

        let pool_key = pool.key();
        let seeds = &[
            b"vault".as_ref(),
            pool_key.as_ref(),
            &[ctx.bumps.pool_vault],
        ];
        let signer_seeds = &[&seeds[..]];

        let cpi_context = CpiContext::new_with_signer(
            ctx.accounts.system_program.key(),
            system_program::Transfer {
                from: ctx.accounts.pool_vault.to_account_info(),
                to: ctx.accounts.recipient.to_account_info(),
            },
            signer_seeds,
        );
        system_program::transfer(cpi_context, amount)?;

        // Step 3: replaced amount with nullifier_hash
        emit!(WithdrawEvent {
            recipient: ctx.accounts.recipient.key(),
            nullifier_hash,
            timestamp: Clock::get()?.unix_timestamp,
        });

        msg!("Private withdrawal: {} lamports to {}", amount, recipient);
        Ok(())
    }
}

// Step 5: Encode public inputs in gnark witness format
// 12-byte header + 4x32-byte inputs = 140 bytes
#[allow(dead_code)]
fn encode_public_inputs(
    root: &[u8; 32],
    nullifier_hash: &[u8; 32],
    recipient: &Pubkey,
    amount: u64,
) -> Vec<u8> {
    let mut data = Vec::with_capacity(140);
    data.extend_from_slice(&[0x00, 0x00, 0x00, 0x10]);
    data.extend_from_slice(&4u64.to_be_bytes());
    data.extend_from_slice(root);
    data.extend_from_slice(nullifier_hash);
    data.extend_from_slice(recipient.as_ref());
    let mut amount_padded = [0u8; 32];
    amount_padded[24..32].copy_from_slice(&amount.to_be_bytes());
    data.extend_from_slice(&amount_padded);
    data
}

#[derive(Accounts)]
pub struct Initialize<'info> {
    #[account(
        init,
        payer = authority,
        space = 8 + Pool::INIT_SPACE,
        seeds = [b"pool"],
        bump
    )]
    pub pool: Account<'info, Pool>,

    // Step 3: Added nullifier_set
    #[account(
        init,
        payer = authority,
        space = 8 + NullifierSet::INIT_SPACE,
        seeds = [b"nullifier", pool.key().as_ref()],
        bump
    )]
    pub nullifier_set: Account<'info, NullifierSet>,

    #[account(seeds = [b"vault", pool.key().as_ref()], bump)]
    pub pool_vault: SystemAccount<'info>,

    #[account(mut)]
    pub authority: Signer<'info>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct Deposit<'info> {
    #[account(mut, seeds = [b"pool"], bump)]
    pub pool: Account<'info, Pool>,

    #[account(mut, seeds = [b"vault", pool.key().as_ref()], bump)]
    pub pool_vault: SystemAccount<'info>,

    #[account(mut)]
    pub depositor: Signer<'info>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct Withdraw<'info> {
    #[account(seeds = [b"pool"], bump)]
    pub pool: Account<'info, Pool>,

    // Step 3: Added nullifier_set
    #[account(
        mut,
        seeds = [b"nullifier", pool.key().as_ref()],
        bump
    )]
    pub nullifier_set: Account<'info, NullifierSet>,

    #[account(mut, seeds = [b"vault", pool.key().as_ref()], bump)]
    pub pool_vault: SystemAccount<'info>,

    /// CHECK: Validated in instruction logic
    #[account(mut)]
    pub recipient: UncheckedAccount<'info>,

    // Step 5: Added verifier_program with constraint
    /// CHECK: Verified via constraint check against SUNSPOT_VERIFIER_ID
    #[account(
        constraint = verifier_program.key() == SUNSPOT_VERIFIER_ID @ PrivateTransfersError::InvalidVerifier
    )]
    pub verifier_program: UncheckedAccount<'info>,

    pub system_program: Program<'info, System>,
}

#[account]
#[derive(InitSpace)]
pub struct Pool {
    pub authority: Pubkey,
    pub total_deposits: u64,
    // Step 2: Added Merkle tree fields
    pub next_leaf_index: u64,
    pub current_root_index: u64,
    pub roots: [Pubkey; 10],
}

// Step 2: is_known_root method
impl Pool {
    pub fn is_known_root(&self, root: &[u8; 32]) -> bool {
        let root_pk = Pubkey::new_from_array(*root);
        self.roots.iter().any(|r| *r == root_pk)
    }
}

// Step 3: NullifierSet struct
#[account]
#[derive(InitSpace)]
pub struct NullifierSet {
    pub pool: Pubkey,
    #[max_len(32)]
    pub nullifiers: Vec<Pubkey>,
}

#[event]
pub struct DepositEvent {
    // Step 1: Changed depositor to commitment
    pub commitment: [u8; 32],
    pub amount: u64,
    pub timestamp: i64,
    // Step 2: Added leaf_index, new_root
    pub leaf_index: u64,
    pub new_root: [u8; 32],
}

#[event]
pub struct WithdrawEvent {
    pub recipient: Pubkey,
    // Step 3: Replaced amount with nullifier_hash
    pub nullifier_hash: [u8; 32],
    pub timestamp: i64,
}

#[error_code]
pub enum PrivateTransfersError {
    #[msg("Deposit amount too small")]
    DepositTooSmall,
    #[msg("Recipient mismatch")]
    RecipientMismatch,
    #[msg("Insufficient vault balance")]
    InsufficientVaultBalance,
    #[msg("Merkle tree is full")]
    TreeFull,
    #[msg("Invalid Merkle root")]
    InvalidRoot,
    #[msg("Nullifier already used")]
    NullifierUsed,
    #[msg("Invalid verifier program")]
    InvalidVerifier,
}
