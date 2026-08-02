use anchor_lang::prelude::*;

declare_id!("EhC8sQdwFshy1r6fq2QfjpnKzMVu3WHreEN6QDLPtDcz");

#[program]
pub mod mock_verifier {
    use super::*;

    pub fn verify(_ctx: Context<Verify>) -> Result<()> {
        msg!("mock_verifier: verify instruction called (always succeeds)");
        Ok(())
    }
}

#[derive(Accounts)]
pub struct Verify<'info> {
    /// CHECK: mock verifier — accepts any account
    pub system_program: AccountInfo<'info>,
}
