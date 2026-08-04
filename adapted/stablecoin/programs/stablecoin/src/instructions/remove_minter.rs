use anchor_lang::prelude::*;

use crate::errors::StablecoinError;
use crate::state::{Config, MinterConfig};

#[derive(Accounts)]
pub struct RemoveMinter<'info> {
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

    /// CHECK: This is the minter whose config is being closed
    pub minter: UncheckedAccount<'info>,

    #[account(
        mut,
        close = admin,
        seeds = [b"minter", minter.key().as_ref()],
        bump = minter_config.bump
    )]
    pub minter_config: Account<'info, MinterConfig>,
}

pub fn handler(_ctx: Context<RemoveMinter>) -> Result<()> {
    msg!("Minter removed");
    Ok(())
}
