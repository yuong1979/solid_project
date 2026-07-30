use anchor_lang::prelude::*;

declare_id!("3odFNiNL8J9oqr2KbzEH5RRdPk6ZsPSjhsnLC6rce44i");

#[program]
pub mod testbed {
    use super::*;

    pub fn initialize(ctx: Context<Initialize>) -> Result<()> {
        msg!("Greetings from: {:?}", ctx.program_id);
        Ok(())
    }
}

#[derive(Accounts)]
pub struct Initialize {}
