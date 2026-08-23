use std::mem::size_of;

use anchor_lang::prelude::*;
use bytemuck::{try_from_bytes, Pod, Zeroable};

use crate::constants::{
    BASIS_POINTS_DIVISOR, ORACLE_PRICE_SCALE, ORACLE_TARGET_EXPONENT, TARGET_STABLE_PRICE,
};
use crate::errors::StableSwapError;

const PYTH_MAGIC: u32 = 0xa1b2c3d4;
const PYTH_VERSION_2: u32 = 2;
const PYTH_ACCOUNT_TYPE_PRICE: u32 = 3;
const PYTH_STATUS_TRADING: u8 = 1;
const PYTH_NUM_COMPONENTS: usize = 32;

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, Pod, Zeroable)]
struct PythPriceInfo {
    price: i64,
    conf: u64,
    status: u8,
    corp_act: u8,
    padding: [u8; 6],
    pub_slot: u64,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, Pod, Zeroable)]
struct PythRational {
    val: i64,
    numer: i64,
    denom: i64,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, Pod, Zeroable)]
struct PythPriceComp {
    publisher: Pubkey,
    agg: PythPriceInfo,
    latest: PythPriceInfo,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Pod, Zeroable)]
struct PythPriceAccount {
    magic: u32,
    ver: u32,
    atype: u32,
    size: u32,
    ptype: u32,
    expo: i32,
    num: u32,
    num_qt: u32,
    last_slot: u64,
    valid_slot: u64,
    ema_price: PythRational,
    ema_conf: PythRational,
    timestamp: i64,
    min_pub: u8,
    drv2: u8,
    drv3: u16,
    drv4: u32,
    prod: Pubkey,
    next: Pubkey,
    prev_slot: u64,
    prev_price: i64,
    prev_conf: u64,
    prev_timestamp: i64,
    agg: PythPriceInfo,
    comp: [PythPriceComp; PYTH_NUM_COMPONENTS],
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct OracleStatus {
    pub price_a: u128,
    pub price_b: u128,
    pub peg_delta_a_bps: u128,
    pub peg_delta_b_bps: u128,
    pub should_pause: bool,
}

pub fn load_pair_status(
    expected_price_feed_a: &Pubkey,
    expected_price_feed_b: &Pubkey,
    price_feed_a: &AccountInfo,
    price_feed_b: &AccountInfo,
    max_price_age_sec: u64,
    depeg_threshold_bps: u16,
) -> Result<OracleStatus> {
    require_keys_eq!(
        *price_feed_a.key,
        *expected_price_feed_a,
        StableSwapError::InvalidOracleAccount
    );
    require_keys_eq!(
        *price_feed_b.key,
        *expected_price_feed_b,
        StableSwapError::InvalidOracleAccount
    );

    let price_a = load_scaled_price(price_feed_a, max_price_age_sec)?;
    let price_b = load_scaled_price(price_feed_b, max_price_age_sec)?;

    let peg_delta_a_bps = calculate_peg_delta_bps(price_a)?;
    let peg_delta_b_bps = calculate_peg_delta_bps(price_b)?;
    let should_pause = check_depeg(price_a, price_b, depeg_threshold_bps);

    Ok(OracleStatus {
        price_a,
        price_b,
        peg_delta_a_bps,
        peg_delta_b_bps,
        should_pause,
    })
}

fn load_scaled_price(price_account_info: &AccountInfo, max_price_age_sec: u64) -> Result<u128> {
    let clock = Clock::get()?;
    let price_account = load_price_account(price_account_info)?;
    let price = select_recent_price(&price_account, clock.unix_timestamp, max_price_age_sec)?;

    scale_price(price.price, price_account.expo)
}

fn load_price_account(price_account_info: &AccountInfo) -> Result<PythPriceAccount> {
    let data = price_account_info
        .try_borrow_data()
        .map_err(|_| error!(StableSwapError::InvalidOracleAccount))?;
    let bytes = data
        .get(..size_of::<PythPriceAccount>())
        .ok_or_else(|| error!(StableSwapError::InvalidOracleAccount))?;
    let price_account = *try_from_bytes::<PythPriceAccount>(bytes)
        .map_err(|_| error!(StableSwapError::InvalidOracleAccount))?;

    require!(
        price_account.magic == PYTH_MAGIC,
        StableSwapError::InvalidOracleAccount
    );
    require!(
        price_account.ver == PYTH_VERSION_2,
        StableSwapError::InvalidOracleAccount
    );
    require!(
        price_account.atype == PYTH_ACCOUNT_TYPE_PRICE,
        StableSwapError::InvalidOracleAccount
    );

    Ok(price_account)
}

fn select_recent_price(
    price_account: &PythPriceAccount,
    current_time: i64,
    max_price_age_sec: u64,
) -> Result<PythPrice> {
    let aggregate_price = if price_account.agg.status == PYTH_STATUS_TRADING {
        PythPrice {
            price: price_account.agg.price,
            publish_time: price_account.timestamp,
        }
    } else {
        PythPrice {
            price: price_account.prev_price,
            publish_time: price_account.prev_timestamp,
        }
    };

    let age = aggregate_price.publish_time.abs_diff(current_time);
    require!(age <= max_price_age_sec, StableSwapError::StaleOraclePrice);
    require!(
        aggregate_price.price > 0,
        StableSwapError::InvalidOraclePrice
    );

    Ok(aggregate_price)
}

fn scale_price(price: i64, exponent: i32) -> Result<u128> {
    require!(price > 0, StableSwapError::InvalidOraclePrice);

    let mut normalized = price as u128;

    if exponent > ORACLE_TARGET_EXPONENT {
        let scale = pow10((exponent - ORACLE_TARGET_EXPONENT) as u32)?;
        normalized = normalized
            .checked_mul(scale)
            .ok_or(StableSwapError::MathOverflow)?;
    } else if exponent < ORACLE_TARGET_EXPONENT {
        let scale = pow10((ORACLE_TARGET_EXPONENT - exponent) as u32)?;
        normalized = normalized
            .checked_div(scale)
            .ok_or(StableSwapError::InvalidOraclePrice)?;
    }

    Ok(normalized)
}

pub fn calculate_peg_delta_bps(price: u128) -> Result<u128> {
    Ok(price
        .abs_diff(TARGET_STABLE_PRICE)
        .checked_mul(BASIS_POINTS_DIVISOR)
        .ok_or(StableSwapError::MathOverflow)?
        .checked_div(ORACLE_PRICE_SCALE)
        .ok_or(StableSwapError::MathOverflow)?)
}

pub fn check_depeg(
    price_a_normalized: u128,
    price_b_normalized: u128,
    max_deviation_bps: u16,
) -> bool {
    const ONE_DOLLAR: u128 = TARGET_STABLE_PRICE;
    const BPS_DENOMINATOR: u128 = BASIS_POINTS_DIVISOR;

    let max_deviation = ONE_DOLLAR
        .saturating_mul(max_deviation_bps as u128)
        .saturating_div(BPS_DENOMINATOR);

    let lower_bound = ONE_DOLLAR.saturating_sub(max_deviation);
    let upper_bound = ONE_DOLLAR.saturating_add(max_deviation);

    let a_depegged = price_a_normalized < lower_bound || price_a_normalized > upper_bound;
    let b_depegged = price_b_normalized < lower_bound || price_b_normalized > upper_bound;

    a_depegged || b_depegged
}

fn pow10(exponent: u32) -> Result<u128> {
    let mut value = 1u128;
    for _ in 0..exponent {
        value = value.checked_mul(10).ok_or(StableSwapError::MathOverflow)?;
    }
    Ok(value)
}

#[derive(Debug, Clone, Copy)]
struct PythPrice {
    price: i64,
    publish_time: i64,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_calculate_peg_delta_bps() {
        assert_eq!(calculate_peg_delta_bps(1_000_000_000).unwrap(), 0);
        assert_eq!(calculate_peg_delta_bps(980_000_000).unwrap(), 200);
    }

    #[test]
    fn test_check_depeg() {
        assert!(!check_depeg(1_000_000_000, 999_000_000, 200));
        assert!(check_depeg(970_000_000, 1_000_000_000, 200));
        assert!(check_depeg(1_000_000_000, 1_030_000_000, 200));
    }

    #[test]
    fn test_scale_price_handles_positive_and_negative_exponents() {
        assert_eq!(scale_price(1_000_000, -6).unwrap(), 1_000_000_000);
        assert_eq!(scale_price(1_000_000_000, -9).unwrap(), 1_000_000_000);
    }
}
