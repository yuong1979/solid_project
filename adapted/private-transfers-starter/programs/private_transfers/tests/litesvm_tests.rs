extern crate anchor_lang;
use anchor_lang::declare_program;
use anchor_lang::system_program;
use anchor_litesvm::{AnchorLiteSVM, Pubkey, Signer, TestHelpers};

declare_program!(private_transfers);

use self::private_transfers::client::{accounts, args};

const PROGRAM_BYTES: &[u8] = include_bytes!("../../../target/deploy/private_transfers.so");
const MIN_DEPOSIT: u64 = 1_000_000;

fn find_pool_pda() -> Pubkey {
    Pubkey::find_program_address(&[b"pool"], &self::private_transfers::ID).0
}

fn find_vault_pda(pool: &Pubkey) -> Pubkey {
    Pubkey::find_program_address(&[b"vault", pool.as_ref()], &self::private_transfers::ID).0
}

fn setup() -> anchor_litesvm::AnchorContext {
    AnchorLiteSVM::build_with_program(self::private_transfers::ID, PROGRAM_BYTES)
}

#[test]
fn test_initialize_pool() {
    let mut ctx = setup();
    let authority = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let pool_pda = find_pool_pda();
    let vault_pda = find_vault_pda(&pool_pda);

    let ix = ctx
        .program()
        .accounts(accounts::Initialize {
            pool: pool_pda,
            pool_vault: vault_pda,
            authority: authority.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Initialize {})
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(ix, &[&authority]).unwrap();
    result.assert_success();

    let pool_account = ctx.svm.get_account(&pool_pda).unwrap();
    assert!(pool_account.data.len() > 8, "Pool account should have data");
}

#[test]
fn test_deposit() {
    let mut ctx = setup();
    let authority = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let pool_pda = find_pool_pda();
    let vault_pda = find_vault_pda(&pool_pda);

    let init_ix = ctx
        .program()
        .accounts(accounts::Initialize {
            pool: pool_pda,
            pool_vault: vault_pda,
            authority: authority.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Initialize {})
        .instruction()
        .unwrap();
    ctx.execute_instruction(init_ix, &[&authority]).unwrap();

    let deposit_amount = 5_000_000_000u64;
    let depositor = ctx.svm.create_funded_account(10_000_000_000).unwrap();

    let deposit_ix = ctx
        .program()
        .accounts(accounts::Deposit {
            pool: pool_pda,
            pool_vault: vault_pda,
            depositor: depositor.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Deposit {
            amount: deposit_amount,
        })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(deposit_ix, &[&depositor]).unwrap();
    result.assert_success();

    let vault = ctx.svm.get_account(&vault_pda).unwrap();
    assert!(
        vault.lamports >= deposit_amount,
        "Vault should hold deposited lamports"
    );
}

#[test]
fn test_reject_small_deposit() {
    let mut ctx = setup();
    let authority = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let pool_pda = find_pool_pda();
    let vault_pda = find_vault_pda(&pool_pda);

    let init_ix = ctx
        .program()
        .accounts(accounts::Initialize {
            pool: pool_pda,
            pool_vault: vault_pda,
            authority: authority.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Initialize {})
        .instruction()
        .unwrap();
    ctx.execute_instruction(init_ix, &[&authority]).unwrap();

    let depositor = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let below_min = MIN_DEPOSIT - 1;

    let deposit_ix = ctx
        .program()
        .accounts(accounts::Deposit {
            pool: pool_pda,
            pool_vault: vault_pda,
            depositor: depositor.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Deposit { amount: below_min })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(deposit_ix, &[&depositor]).unwrap();
    result.assert_failure();
}

#[test]
fn test_withdraw() {
    let mut ctx = setup();
    let authority = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let pool_pda = find_pool_pda();
    let vault_pda = find_vault_pda(&pool_pda);

    let init_ix = ctx
        .program()
        .accounts(accounts::Initialize {
            pool: pool_pda,
            pool_vault: vault_pda,
            authority: authority.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Initialize {})
        .instruction()
        .unwrap();
    ctx.execute_instruction(init_ix, &[&authority]).unwrap();

    let deposit_amount = 5_000_000_000u64;
    let depositor = ctx.svm.create_funded_account(10_000_000_000).unwrap();

    let deposit_ix = ctx
        .program()
        .accounts(accounts::Deposit {
            pool: pool_pda,
            pool_vault: vault_pda,
            depositor: depositor.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Deposit {
            amount: deposit_amount,
        })
        .instruction()
        .unwrap();
    ctx.execute_instruction(deposit_ix, &[&depositor]).unwrap();

    let recipient = ctx.svm.create_funded_account(1_000_000_000).unwrap();
    let balance_before = ctx.svm.get_account(&recipient.pubkey()).unwrap().lamports;

    let withdraw_ix = ctx
        .program()
        .accounts(accounts::Withdraw {
            pool: pool_pda,
            pool_vault: vault_pda,
            recipient: recipient.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Withdraw {
            recipient: recipient.pubkey(),
            amount: 1_000_000_000,
        })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(withdraw_ix, &[&authority]).unwrap();
    result.assert_success();

    let balance_after = ctx.svm.get_account(&recipient.pubkey()).unwrap().lamports;
    assert!(
        balance_after > balance_before,
        "Recipient should receive funds"
    );
}

#[test]
fn test_withdraw_insufficient_balance() {
    let mut ctx = setup();
    let authority = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let pool_pda = find_pool_pda();
    let vault_pda = find_vault_pda(&pool_pda);

    let init_ix = ctx
        .program()
        .accounts(accounts::Initialize {
            pool: pool_pda,
            pool_vault: vault_pda,
            authority: authority.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Initialize {})
        .instruction()
        .unwrap();
    ctx.execute_instruction(init_ix, &[&authority]).unwrap();

    let recipient = ctx.svm.create_funded_account(1_000_000_000).unwrap();

    let withdraw_ix = ctx
        .program()
        .accounts(accounts::Withdraw {
            pool: pool_pda,
            pool_vault: vault_pda,
            recipient: recipient.pubkey(),
            system_program: system_program::ID,
        })
        .args(args::Withdraw {
            recipient: recipient.pubkey(),
            amount: 1_000_000_000,
        })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(withdraw_ix, &[&authority]).unwrap();
    result.assert_failure();
}
