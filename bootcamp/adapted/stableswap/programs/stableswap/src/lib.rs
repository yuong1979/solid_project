pub mod constants;
pub mod dynamic_fees;
pub mod errors;
pub mod instructions;
pub mod math;
pub mod oracle;
pub mod state;

use instructions::*;

use anchor_lang::prelude::*;

declare_id!("GTQnbrEHGdfvbqnTjZoZW2rdMBLHkVyjypShm7XemHwu");

#[program]
pub mod stableswap {
    use super::*;

    pub fn initialize_pool(
        ctx: Context<InitializePool>,
        amplification: u64,
        base_fee_bps: u16,
        max_dynamic_fee_bps: u16,
        depeg_threshold_bps: u16,
        max_price_age_sec: u64,
    ) -> Result<()> {
        instructions::initialize_pool::initialize_pool_handler(
            ctx,
            amplification,
            base_fee_bps,
            max_dynamic_fee_bps,
            depeg_threshold_bps,
            max_price_age_sec,
        )
    }

    pub fn add_liquidity(
        ctx: Context<AddLiquidity>,
        amount_a: u64,
        amount_b: u64,
        min_lp_out: u64,
    ) -> Result<()> {
        instructions::modify_liquidity::add_liquidity_handler(ctx, amount_a, amount_b, min_lp_out)
    }

    pub fn remove_liquidity(
        ctx: Context<RemoveLiquidity>,
        lp_amount: u64,
        min_a: u64,
        min_b: u64,
    ) -> Result<()> {
        instructions::modify_liquidity::remove_liquidity_handler(ctx, lp_amount, min_a, min_b)
    }

    pub fn check_depeg(ctx: Context<CheckDepeg>) -> Result<()> {
        instructions::check_depeg::check_depeg_handler(ctx)
    }

    pub fn swap<'info>(
        ctx: Context<'info, Swap<'info>>,
        amount_in: u64,
        min_amount_out: u64,
        input_index: u8,
        output_index: u8,
    ) -> Result<()> {
        instructions::swap::swap_handler(ctx, amount_in, min_amount_out, input_index, output_index)
    }
}
