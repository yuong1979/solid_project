extern crate anchor_lang;
use anchor_lang::declare_program;
use anchor_lang::solana_program::instruction::Instruction;
use anchor_lang::system_program;
use anchor_litesvm::{AnchorLiteSVM, AssertionHelpers, Signer, TestHelpers};

declare_program!(anchor_escrow);

use anchor_spl::associated_token::get_associated_token_address;

const PROGRAM_BYTES: &[u8] = include_bytes!("../../../target/deploy/anchor_escrow.so");

struct EscrowTestSetup {
    ctx: anchor_litesvm::AnchorContext,
    maker: anchor_litesvm::Keypair,
    taker: anchor_litesvm::Keypair,
    mint_a: anchor_litesvm::Keypair,
    mint_b: anchor_litesvm::Keypair,
    maker_ata_a: anchor_litesvm::Pubkey,
    taker_ata_b: anchor_litesvm::Pubkey,
    seed: u64,
    escrow_pda: anchor_litesvm::Pubkey,
    vault: anchor_litesvm::Pubkey,
}

fn setup() -> EscrowTestSetup {
    let mut ctx = AnchorLiteSVM::build_with_program(anchor_escrow::ID, PROGRAM_BYTES);

    let maker = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let taker = ctx.svm.create_funded_account(10_000_000_000).unwrap();

    let mint_a = ctx.svm.create_token_mint(&maker, 9).unwrap();
    let mint_b = ctx.svm.create_token_mint(&maker, 9).unwrap();

    let maker_ata_a = ctx
        .svm
        .create_associated_token_account(&mint_a.pubkey(), &maker)
        .unwrap();
    ctx.svm
        .mint_to(&mint_a.pubkey(), &maker_ata_a, &maker, 1_000_000_000)
        .unwrap();

    let taker_ata_b = ctx
        .svm
        .create_associated_token_account(&mint_b.pubkey(), &taker)
        .unwrap();
    ctx.svm
        .mint_to(&mint_b.pubkey(), &taker_ata_b, &maker, 500_000_000)
        .unwrap();

    let seed: u64 = 42;
    let escrow_pda = ctx.svm.get_pda(
        &[b"escrow", maker.pubkey().as_ref(), &seed.to_le_bytes()],
        &anchor_escrow::ID,
    );
    let vault = get_associated_token_address(&escrow_pda, &mint_a.pubkey());

    EscrowTestSetup {
        ctx,
        maker,
        taker,
        mint_a,
        mint_b,
        maker_ata_a,
        taker_ata_b,
        seed,
        escrow_pda,
        vault,
    }
}

fn build_make_ix(s: &EscrowTestSetup, amount: u64, receive: u64) -> Instruction {
    s.ctx
        .program()
        .accounts(anchor_escrow::client::accounts::Make {
            maker: s.maker.pubkey(),
            escrow: s.escrow_pda,
            mint_a: s.mint_a.pubkey(),
            mint_b: s.mint_b.pubkey(),
            maker_ata_a: s.maker_ata_a,
            vault: s.vault,
            associated_token_program: anchor_spl::associated_token::ID,
            token_program: anchor_spl::token::ID,
            system_program: system_program::ID,
        })
        .args(anchor_escrow::client::args::Make {
            seed: s.seed,
            receive,
            amount,
        })
        .instruction()
        .unwrap()
}

fn exec_make(s: &mut EscrowTestSetup, amount: u64, receive: u64) {
    let ix = build_make_ix(s, amount, receive);
    s.ctx
        .execute_instruction(ix, &[&s.maker])
        .unwrap()
        .assert_success();
}

fn exec_take(s: &mut EscrowTestSetup) {
    let taker_ata_a = get_associated_token_address(&s.taker.pubkey(), &s.mint_a.pubkey());
    let maker_ata_b = get_associated_token_address(&s.maker.pubkey(), &s.mint_b.pubkey());

    let ix = s
        .ctx
        .program()
        .accounts(anchor_escrow::client::accounts::Take {
            taker: s.taker.pubkey(),
            maker: s.maker.pubkey(),
            escrow: s.escrow_pda,
            mint_a: s.mint_a.pubkey(),
            mint_b: s.mint_b.pubkey(),
            vault: s.vault,
            taker_ata_a,
            taker_ata_b: s.taker_ata_b,
            maker_ata_b,
            associated_token_program: anchor_spl::associated_token::ID,
            token_program: anchor_spl::token::ID,
            system_program: system_program::ID,
        })
        .args(anchor_escrow::client::args::Take {})
        .instruction()
        .unwrap();

    s.ctx
        .execute_instruction(ix, &[&s.taker])
        .unwrap()
        .assert_success();
}

#[test]
fn test_escrow_make_and_take() {
    let mut s = setup();
    exec_make(&mut s, 1_000_000_000, 500_000_000);

    s.ctx.svm.assert_account_exists(&s.escrow_pda);
    s.ctx.svm.assert_token_balance(&s.vault, 1_000_000_000);
    s.ctx.svm.assert_token_balance(&s.maker_ata_a, 0);

    exec_take(&mut s);

    s.ctx.svm.assert_account_closed(&s.escrow_pda);
    s.ctx.svm.assert_account_closed(&s.vault);

    let taker_ata_a = get_associated_token_address(&s.taker.pubkey(), &s.mint_a.pubkey());
    let maker_ata_b = get_associated_token_address(&s.maker.pubkey(), &s.mint_b.pubkey());

    s.ctx.svm.assert_token_balance(&taker_ata_a, 1_000_000_000);
    s.ctx.svm.assert_token_balance(&s.taker_ata_b, 0);
    s.ctx.svm.assert_token_balance(&maker_ata_b, 500_000_000);
}

#[test]
fn test_escrow_make_and_refund() {
    let mut s = setup();
    exec_make(&mut s, 1_000_000_000, 500_000_000);

    let maker_ata_a = get_associated_token_address(&s.maker.pubkey(), &s.mint_a.pubkey());

    let ix = s
        .ctx
        .program()
        .accounts(anchor_escrow::client::accounts::Refund {
            maker: s.maker.pubkey(),
            escrow: s.escrow_pda,
            mint_a: s.mint_a.pubkey(),
            vault: s.vault,
            maker_ata_a,
            associated_token_program: anchor_spl::associated_token::ID,
            token_program: anchor_spl::token::ID,
            system_program: system_program::ID,
        })
        .args(anchor_escrow::client::args::Refund {})
        .instruction()
        .unwrap();

    s.ctx
        .execute_instruction(ix, &[&s.maker])
        .unwrap()
        .assert_success();

    s.ctx.svm.assert_account_closed(&s.escrow_pda);
    s.ctx.svm.assert_account_closed(&s.vault);
    s.ctx
        .svm
        .assert_token_balance(&s.maker_ata_a, 1_000_000_000);
}

#[test]
fn test_escrow_refund_by_non_maker_fails() {
    let mut s = setup();
    exec_make(&mut s, 1_000_000_000, 500_000_000);

    let maker_ata_a = get_associated_token_address(&s.maker.pubkey(), &s.mint_a.pubkey());

    let ix = s
        .ctx
        .program()
        .accounts(anchor_escrow::client::accounts::Refund {
            maker: s.taker.pubkey(),
            escrow: s.escrow_pda,
            mint_a: s.mint_a.pubkey(),
            vault: s.vault,
            maker_ata_a,
            associated_token_program: anchor_spl::associated_token::ID,
            token_program: anchor_spl::token::ID,
            system_program: system_program::ID,
        })
        .args(anchor_escrow::client::args::Refund {})
        .instruction()
        .unwrap();

    let result = s.ctx.execute_instruction(ix, &[&s.taker]).unwrap();
    result.assert_failure();
}

#[test]
fn test_escrow_make_zero_amount_fails() {
    let mut s = setup();
    let ix = build_make_ix(&s, 0, 500_000_000);
    let result = s.ctx.execute_instruction(ix, &[&s.maker]).unwrap();
    result.assert_failure();
}

#[test]
fn test_escrow_make_zero_receive_fails() {
    let mut s = setup();
    let ix = build_make_ix(&s, 1_000_000_000, 0);
    let result = s.ctx.execute_instruction(ix, &[&s.maker]).unwrap();
    result.assert_failure();
}

#[test]
fn test_escrow_double_take_fails() {
    let mut s = setup();
    exec_make(&mut s, 1_000_000_000, 500_000_000);
    exec_take(&mut s);

    let taker_ata_a = get_associated_token_address(&s.taker.pubkey(), &s.mint_a.pubkey());
    let maker_ata_b = get_associated_token_address(&s.maker.pubkey(), &s.mint_b.pubkey());

    let ix = s
        .ctx
        .program()
        .accounts(anchor_escrow::client::accounts::Take {
            taker: s.taker.pubkey(),
            maker: s.maker.pubkey(),
            escrow: s.escrow_pda,
            mint_a: s.mint_a.pubkey(),
            mint_b: s.mint_b.pubkey(),
            vault: s.vault,
            taker_ata_a,
            taker_ata_b: s.taker_ata_b,
            maker_ata_b,
            associated_token_program: anchor_spl::associated_token::ID,
            token_program: anchor_spl::token::ID,
            system_program: system_program::ID,
        })
        .args(anchor_escrow::client::args::Take {})
        .instruction()
        .unwrap();

    let result = s.ctx.execute_instruction(ix, &[&s.taker]).unwrap();
    result.assert_failure();
}

#[test]
fn test_escrow_account_data() {
    let mut s = setup();
    exec_make(&mut s, 1_000_000_000, 500_000_000);

    let escrow: anchor_escrow::accounts::Escrow = s.ctx.get_account(&s.escrow_pda).unwrap();
    assert_eq!(escrow.seed, 42);
    assert_eq!(escrow.maker, s.maker.pubkey());
    assert_eq!(escrow.mint_a, s.mint_a.pubkey());
    assert_eq!(escrow.mint_b, s.mint_b.pubkey());
    assert_eq!(escrow.receive, 500_000_000);
}
