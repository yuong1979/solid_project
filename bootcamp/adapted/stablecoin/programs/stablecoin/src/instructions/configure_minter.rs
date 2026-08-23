use anchor_lang::prelude::*;

use crate::errors::StablecoinError;
use crate::state::{Config, MinterConfig};

#[derive(Accounts)]
pub struct ConfigureMinter<'info> {
    #[account(
        mut,
        constraint = admin.key() == config.admin @ StablecoinError::Unauthorized
    )]
    pub admin: Signer<'info>,

    #[account(
        seeds = [b"config"],
        bump = config.bump
    )]
    pub config: Account<'info, Config>,

    /// CHECK: This can be any account that will be authorized to mint
    pub minter: UncheckedAccount<'info>,

    #[account(
        init_if_needed,
        payer = admin,
        space = 8 + MinterConfig::INIT_SPACE,
        seeds = [b"minter", minter.key().as_ref()],
        bump
    )]
    pub minter_config: Account<'info, MinterConfig>,

    pub system_program: Program<'info, System>,
}

pub fn handler(ctx: Context<ConfigureMinter>, allowance: u64) -> Result<()> {
    let minter_config = &mut ctx.accounts.minter_config;

    if !minter_config.is_initialized {
        minter_config.minter = ctx.accounts.minter.key();
        minter_config.amount_minted = 0;
        minter_config.is_initialized = true;
        minter_config.bump = ctx.bumps.minter_config;
    }

    minter_config.allowance = allowance;

    msg!(
        "Configured minter {} with allowance {}",
        ctx.accounts.minter.key(),
        allowance
    );

    Ok(())
}
