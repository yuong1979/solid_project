use crate::constants::{BASIS_POINTS_DIVISOR, MAX_ITERATIONS};
use crate::dynamic_fees::calculate_dynamic_fee_bps;
use crate::errors::StableSwapError;
use anchor_lang::prelude::*;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct SwapQuote {
    pub amount_out: u128,
    pub fee_amount: u128,
    pub dynamic_fee_bps: u16,
}

pub fn compute_d(reserve_a: u128, reserve_b: u128, amp: u128) -> Result<u128> {
    require!(reserve_a > 0 && reserve_b > 0, StableSwapError::EmptyPool);

    let s = reserve_a
        .checked_add(reserve_b)
        .ok_or(StableSwapError::MathOverflow)?;

    let ann = amp.checked_mul(4).ok_or(StableSwapError::MathOverflow)?;

    let mut d = s;

    for _ in 0..MAX_ITERATIONS {
        let d_prev = d;

        let dp = d
            .checked_mul(d)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_div(
                reserve_a
                    .checked_mul(2)
                    .ok_or(StableSwapError::MathOverflow)?,
            )
            .ok_or(StableSwapError::MathOverflow)?
            .checked_mul(d)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_div(
                reserve_b
                    .checked_mul(2)
                    .ok_or(StableSwapError::MathOverflow)?,
            )
            .ok_or(StableSwapError::MathOverflow)?;

        let numerator = ann
            .checked_mul(s)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_add(dp.checked_mul(2).ok_or(StableSwapError::MathOverflow)?)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_mul(d)
            .ok_or(StableSwapError::MathOverflow)?;

        let denominator = ann
            .checked_sub(1)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_mul(d)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_add(dp.checked_mul(3).ok_or(StableSwapError::MathOverflow)?)
            .ok_or(StableSwapError::MathOverflow)?;

        d = numerator
            .checked_div(denominator)
            .ok_or(StableSwapError::MathOverflow)?;

        if d.abs_diff(d_prev) <= 1 {
            return Ok(d);
        }
    }

    Err(StableSwapError::ConvergenceFailed.into())
}

pub fn compute_y(reserve_other: u128, d: u128, amp: u128) -> Result<u128> {
    require!(reserve_other > 0, StableSwapError::EmptyPool);

    let ann = amp.checked_mul(4).ok_or(StableSwapError::MathOverflow)?;

    let b = reserve_other
        .checked_add(d.checked_div(ann).ok_or(StableSwapError::MathOverflow)?)
        .ok_or(StableSwapError::MathOverflow)?;

    let c = d
        .checked_mul(d)
        .ok_or(StableSwapError::MathOverflow)?
        .checked_mul(d)
        .ok_or(StableSwapError::MathOverflow)?
        .checked_div(
            reserve_other
                .checked_mul(4)
                .ok_or(StableSwapError::MathOverflow)?
                .checked_mul(ann)
                .ok_or(StableSwapError::MathOverflow)?,
        )
        .ok_or(StableSwapError::MathOverflow)?;

    let mut y = d;

    for _ in 0..MAX_ITERATIONS {
        let y_prev = y;

        let numerator = y
            .checked_mul(y)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_add(c)
            .ok_or(StableSwapError::MathOverflow)?;

        let denominator = y
            .checked_mul(2)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_add(b)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_sub(d)
            .ok_or(StableSwapError::MathOverflow)?;

        y = numerator
            .checked_div(denominator)
            .ok_or(StableSwapError::MathOverflow)?;

        if y.abs_diff(y_prev) <= 1 {
            return Ok(y);
        }
    }

    Err(StableSwapError::ConvergenceFailed.into())
}

pub fn calculate_swap_output(
    reserve_in: u128,
    reserve_out: u128,
    amount_in: u128,
    amp: u128,
    base_fee_bps: u16,
    max_dynamic_fee_bps: u16,
    oracle_price_in: u128,
    oracle_price_out: u128,
    depeg_threshold_bps: u16,
) -> Result<SwapQuote> {
    require!(amount_in > 0, StableSwapError::ZeroAmount);

    let d = compute_d(reserve_in, reserve_out, amp)?;

    let new_reserve_in = reserve_in
        .checked_add(amount_in)
        .ok_or(StableSwapError::MathOverflow)?;

    let new_reserve_out = compute_y(new_reserve_in, d, amp)?;

    let amount_out_before_fee = reserve_out
        .checked_sub(new_reserve_out)
        .ok_or(StableSwapError::MathOverflow)?;

    let dynamic_fee_bps = calculate_dynamic_fee_bps(
        base_fee_bps,
        max_dynamic_fee_bps,
        new_reserve_in,
        new_reserve_out,
        oracle_price_in,
        oracle_price_out,
        depeg_threshold_bps,
    )?;

    let fee_amount = amount_out_before_fee
        .checked_mul(dynamic_fee_bps as u128)
        .ok_or(StableSwapError::MathOverflow)?
        .checked_div(BASIS_POINTS_DIVISOR)
        .ok_or(StableSwapError::MathOverflow)?;

    let amount_out = amount_out_before_fee
        .checked_sub(fee_amount)
        .ok_or(StableSwapError::MathOverflow)?;

    Ok(SwapQuote {
        amount_out,
        fee_amount,
        dynamic_fee_bps,
    })
}

pub fn calculate_lp_mint_amount(
    reserve_a_before: u128,
    reserve_b_before: u128,
    reserve_a_after: u128,
    reserve_b_after: u128,
    lp_supply: u128,
    amp: u128,
    minimum_liquidity: u64,
) -> Result<u64> {
    if lp_supply == 0 {
        let d = compute_d(reserve_a_after, reserve_b_after, amp)?;
        require!(
            d > minimum_liquidity as u128,
            StableSwapError::InsufficientInitialLiquidity
        );
        let lp_to_mint = (d - minimum_liquidity as u128).min(u64::MAX as u128) as u64;
        return Ok(lp_to_mint);
    }

    let d_before = compute_d(reserve_a_before, reserve_b_before, amp)?;
    let d_after = compute_d(reserve_a_after, reserve_b_after, amp)?;

    require!(d_after >= d_before, StableSwapError::InsufficientLiquidity);

    let d_diff = d_after
        .checked_sub(d_before)
        .ok_or(StableSwapError::MathOverflow)?;

    let lp_to_mint = lp_supply
        .checked_mul(d_diff)
        .ok_or(StableSwapError::MathOverflow)?
        .checked_div(d_before)
        .ok_or(StableSwapError::MathOverflow)?
        .min(u64::MAX as u128) as u64;

    Ok(lp_to_mint)
}

pub fn calculate_withdraw_amounts(
    reserves: &[u128],
    lp_amount: u128,
    adjusted_supply: u128,
) -> Result<Vec<u64>> {
    require!(reserves.len() == 2, StableSwapError::InvalidVault);
    require!(lp_amount > 0, StableSwapError::ZeroAmount);
    require!(adjusted_supply > 0, StableSwapError::EmptyPool);
    require!(
        reserves.iter().all(|reserve| *reserve > 0),
        StableSwapError::EmptyPool
    );

    let mut withdraw_amounts = Vec::with_capacity(reserves.len());
    for reserve in reserves {
        let amount = reserve
            .checked_mul(lp_amount)
            .ok_or(StableSwapError::MathOverflow)?
            .checked_div(adjusted_supply)
            .ok_or(StableSwapError::MathOverflow)?;
        withdraw_amounts.push(amount.min(u64::MAX as u128) as u64);
    }

    require!(
        withdraw_amounts.iter().all(|amount| *amount > 0),
        StableSwapError::SingleSidedWithdrawalNotAllowed
    );

    Ok(withdraw_amounts)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_compute_d_balanced() {
        let reserve = 1_000_000_000u128;
        let d = compute_d(reserve, reserve, 100).unwrap();
        assert!(d > 1_900_000_000u128);
        assert!(d < 2_100_000_000u128);
    }

    #[test]
    fn test_swap_low_slippage() {
        let reserve = 1_000_000_000_000u128;
        let amount_in = 1_000_000u128;
        let quote = calculate_swap_output(
            reserve,
            reserve,
            amount_in,
            100,
            4,
            100,
            1_000_000_000,
            1_000_000_000,
            500,
        )
        .unwrap();
        assert!(quote.amount_out > 990_000u128);
        assert!(quote.amount_out <= amount_in);
        assert_eq!(quote.dynamic_fee_bps, 4);
    }

    #[test]
    fn test_swap_large_amount_low_slippage() {
        let reserve = 1_000_000_000_000u128;
        let amount_in = 100_000_000_000u128;
        let quote = calculate_swap_output(
            reserve,
            reserve,
            amount_in,
            100,
            4,
            100,
            1_000_000_000,
            1_000_000_000,
            500,
        )
        .unwrap();
        let ratio = quote.amount_out * 100 / amount_in;
        assert!(ratio >= 98, "Expected >=98% output, got {}%", ratio);
        assert!(quote.dynamic_fee_bps > 4);
    }

    #[test]
    fn test_lp_mint_first_deposit() {
        let amount = 1_000_000_000u128;
        let lp = calculate_lp_mint_amount(0, 0, amount, amount, 0, 100, 1_000).unwrap();
        assert!(lp > 1_999_000_000u64);
    }

    #[test]
    fn test_lp_mint_subsequent_deposit() {
        let reserve = 1_000_000_000u128;
        let lp_supply = 2_000_000_000u128;
        let lp = calculate_lp_mint_amount(
            reserve,
            reserve,
            reserve * 2,
            reserve * 2,
            lp_supply,
            100,
            1_000,
        )
        .unwrap();
        assert!(lp > 1_900_000_000u64);
        assert!(lp < 2_100_000_000u64);
    }

    #[test]
    fn test_calculate_withdraw_amounts_proportional() {
        let withdraw_amounts =
            calculate_withdraw_amounts(&[1_000_000u128, 1_000_000u128], 100_000, 1_000_000)
                .unwrap();

        assert_eq!(withdraw_amounts, vec![100_000u64, 100_000u64]);
    }

    #[test]
    fn test_calculate_withdraw_amounts_rejects_single_sided_rounding() {
        let err = calculate_withdraw_amounts(&[1u128, 1_000_000u128], 1, 1_000_000).unwrap_err();

        assert!(err
            .to_string()
            .contains("Single-sided withdrawals are not supported"));
    }
}
