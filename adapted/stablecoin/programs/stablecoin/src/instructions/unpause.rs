use anchor_lang::prelude::*;

use crate::errors::StablecoinError;
use crate::state::Config;

#[derive(Accounts)]
pub struct Unpause<'info> {
    #[account(
        constraint = admin.key() == config.admin @ StablecoinError::Unauthorized
    )]
    pub admin: Signer<'info>,

    #[account(
        mut,
        seeds = [b"config"],
        bump = config.bump
    )]
    pub config: Account<'info, Config>,
}

pub fn handler(ctx: Context<Unpause>) -> Result<()> {
    ctx.accounts.config.paused = false;
    msg!("Stablecoin unpaused");
    Ok(())
}
