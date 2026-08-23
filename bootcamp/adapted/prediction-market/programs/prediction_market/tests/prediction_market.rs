extern crate anchor_lang;
use anchor_lang::declare_program;
use anchor_litesvm::{AnchorLiteSVM, Keypair, Pubkey, Signer, TestHelpers};
use solana_clock::Clock;

declare_program!(prediction_market);

use self::prediction_market::client::{accounts, args};

const PROGRAM_BYTES: &[u8] = include_bytes!("../../../target/deploy/prediction_market.so");

fn get_market_pda(creator: &Pubkey, market_id: u64) -> Pubkey {
    Pubkey::find_program_address(
        &[b"market", creator.as_ref(), &market_id.to_le_bytes()],
        &self::prediction_market::ID,
    )
    .0
}

fn get_position_pda(market: &Pubkey, user: &Pubkey) -> Pubkey {
    Pubkey::find_program_address(
        &[b"position", market.as_ref(), user.as_ref()],
        &self::prediction_market::ID,
    )
    .0
}

fn setup() -> anchor_litesvm::AnchorContext {
    AnchorLiteSVM::build_with_program(self::prediction_market::ID, PROGRAM_BYTES)
}

fn create_market(
    ctx: &mut anchor_litesvm::AnchorContext,
    creator: &Keypair,
    market_id: u64,
    question: String,
    resolution_time: i64,
) {
    let market_pda = get_market_pda(&creator.pubkey(), market_id);

    let ix = ctx
        .program()
        .accounts(accounts::CreateMarket {
            creator: creator.pubkey(),
            market: market_pda,
            system_program: anchor_lang::system_program::ID,
        })
        .args(args::CreateMarket {
            market_id,
            question,
            resolution_time,
        })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(ix, &[creator]).unwrap();
    result.assert_success();
}

fn advance_time(ctx: &mut anchor_litesvm::AnchorContext, to_timestamp: i64) {
    let mut clock: Clock = ctx.svm.get_sysvar();
    clock.unix_timestamp = to_timestamp;
    ctx.svm.set_sysvar(&clock);
}

#[test]
fn test_create_market() {
    let mut ctx = setup();
    let creator = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let market_id: u64 = 1;
    let market_pda = get_market_pda(&creator.pubkey(), market_id);

    create_market(
        &mut ctx,
        &creator,
        market_id,
        "Will it rain tomorrow?".to_string(),
        999_999_999,
    );

    let market_account = ctx.svm.get_account(&market_pda).unwrap();
    assert!(market_account.lamports > 0);
}

#[test]
fn test_place_bet_yes() {
    let mut ctx = setup();
    let creator = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let market_id: u64 = 1;
    let market_pda = get_market_pda(&creator.pubkey(), market_id);

    create_market(
        &mut ctx,
        &creator,
        market_id,
        "Test market".to_string(),
        999_999_999,
    );

    let bettor = ctx.svm.create_funded_account(5_000_000_000).unwrap();
    let position_pda = get_position_pda(&market_pda, &bettor.pubkey());

    let ix = ctx
        .program()
        .accounts(accounts::PlaceBet {
            user: bettor.pubkey(),
            market: market_pda,
            user_position: position_pda,
            system_program: anchor_lang::system_program::ID,
        })
        .args(args::PlaceBet {
            amount: 1_000_000_000,
            bet_yes: true,
        })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(ix, &[&bettor]).unwrap();
    result.assert_success();

    let position_account = ctx.svm.get_account(&position_pda).unwrap();
    assert!(position_account.lamports > 0);
}

#[test]
fn test_cannot_bet_after_deadline() {
    let mut ctx = setup();
    let creator = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let market_id: u64 = 1;
    let market_pda = get_market_pda(&creator.pubkey(), market_id);

    let resolution_time = 100;
    create_market(
        &mut ctx,
        &creator,
        market_id,
        "Test market".to_string(),
        resolution_time,
    );

    // Advance clock past the resolution deadline
    advance_time(&mut ctx, 200);

    let bettor = ctx.svm.create_funded_account(5_000_000_000).unwrap();
    let position_pda = get_position_pda(&market_pda, &bettor.pubkey());

    let ix = ctx
        .program()
        .accounts(accounts::PlaceBet {
            user: bettor.pubkey(),
            market: market_pda,
            user_position: position_pda,
            system_program: anchor_lang::system_program::ID,
        })
        .args(args::PlaceBet {
            amount: 1_000_000_000,
            bet_yes: true,
        })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(ix, &[&bettor]).unwrap();
    result.assert_failure();
}

#[test]
fn test_resolve_market() {
    let mut ctx = setup();
    let creator = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let market_id: u64 = 1;
    let market_pda = get_market_pda(&creator.pubkey(), market_id);

    let resolution_time = 100;
    create_market(
        &mut ctx,
        &creator,
        market_id,
        "Test market".to_string(),
        resolution_time,
    );

    advance_time(&mut ctx, 200);

    let ix = ctx
        .program()
        .accounts(accounts::ResolveMarket {
            creator: creator.pubkey(),
            market: market_pda,
        })
        .args(args::ResolveMarket { outcome: true })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(ix, &[&creator]).unwrap();
    result.assert_success();
}

#[test]
fn test_cannot_resolve_before_deadline() {
    let mut ctx = setup();
    let creator = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let market_id: u64 = 1;
    let market_pda = get_market_pda(&creator.pubkey(), market_id);

    let resolution_time = 200;
    create_market(
        &mut ctx,
        &creator,
        market_id,
        "Test market".to_string(),
        resolution_time,
    );

    // Clock is still at genesis (0), which is before resolution_time (200)
    let ix = ctx
        .program()
        .accounts(accounts::ResolveMarket {
            creator: creator.pubkey(),
            market: market_pda,
        })
        .args(args::ResolveMarket { outcome: true })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(ix, &[&creator]).unwrap();
    result.assert_failure();
}

#[test]
fn test_only_creator_can_resolve() {
    let mut ctx = setup();
    let creator = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let market_id: u64 = 1;
    let market_pda = get_market_pda(&creator.pubkey(), market_id);

    create_market(
        &mut ctx,
        &creator,
        market_id,
        "Test market".to_string(),
        100,
    );

    advance_time(&mut ctx, 200);

    let attacker = ctx.svm.create_funded_account(1_000_000_000).unwrap();

    let ix = ctx
        .program()
        .accounts(accounts::ResolveMarket {
            creator: attacker.pubkey(),
            market: market_pda,
        })
        .args(args::ResolveMarket { outcome: true })
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(ix, &[&attacker]).unwrap();
    result.assert_failure();
}

#[test]
fn test_full_flow_with_payout() {
    let mut ctx = setup();
    let creator = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let market_id: u64 = 1;
    let market_pda = get_market_pda(&creator.pubkey(), market_id);

    create_market(
        &mut ctx,
        &creator,
        market_id,
        "Test market".to_string(),
        999_999_999,
    );

    // Bettor 1 bets YES (1 SOL)
    let bettor1 = ctx.svm.create_funded_account(5_000_000_000).unwrap();
    let position1_pda = get_position_pda(&market_pda, &bettor1.pubkey());

    let ix = ctx
        .program()
        .accounts(accounts::PlaceBet {
            user: bettor1.pubkey(),
            market: market_pda,
            user_position: position1_pda,
            system_program: anchor_lang::system_program::ID,
        })
        .args(args::PlaceBet {
            amount: 1_000_000_000,
            bet_yes: true,
        })
        .instruction()
        .unwrap();

    ctx.execute_instruction(ix, &[&bettor1]).unwrap();

    // Bettor 2 bets NO (2 SOL)
    let bettor2 = ctx.svm.create_funded_account(5_000_000_000).unwrap();
    let position2_pda = get_position_pda(&market_pda, &bettor2.pubkey());

    let ix = ctx
        .program()
        .accounts(accounts::PlaceBet {
            user: bettor2.pubkey(),
            market: market_pda,
            user_position: position2_pda,
            system_program: anchor_lang::system_program::ID,
        })
        .args(args::PlaceBet {
            amount: 2_000_000_000,
            bet_yes: false,
        })
        .instruction()
        .unwrap();

    ctx.execute_instruction(ix, &[&bettor2]).unwrap();

    // Advance time past resolution deadline
    advance_time(&mut ctx, 999_999_999_999);

    // Resolve market as YES
    let ix = ctx
        .program()
        .accounts(accounts::ResolveMarket {
            creator: creator.pubkey(),
            market: market_pda,
        })
        .args(args::ResolveMarket { outcome: true })
        .instruction()
        .unwrap();

    ctx.execute_instruction(ix, &[&creator]).unwrap();

    // Bettor 1 claims winnings
    let balance_before = ctx.svm.get_account(&bettor1.pubkey()).unwrap().lamports;

    let ix = ctx
        .program()
        .accounts(accounts::ClaimWinnings {
            user: bettor1.pubkey(),
            market: market_pda,
            user_position: position1_pda,
        })
        .args(args::ClaimWinnings {})
        .instruction()
        .unwrap();

    ctx.execute_instruction(ix, &[&bettor1]).unwrap();

    let balance_after = ctx.svm.get_account(&bettor1.pubkey()).unwrap().lamports;

    assert!(
        balance_after > balance_before + 2_500_000_000,
        "Winner should receive winnings"
    );
}

#[test]
fn test_cannot_double_claim() {
    let mut ctx = setup();
    let creator = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let market_id: u64 = 1;
    let market_pda = get_market_pda(&creator.pubkey(), market_id);

    create_market(
        &mut ctx,
        &creator,
        market_id,
        "Test market".to_string(),
        999_999_999,
    );

    // Bettor bets YES
    let bettor = ctx.svm.create_funded_account(5_000_000_000).unwrap();
    let position_pda = get_position_pda(&market_pda, &bettor.pubkey());

    let bet_ix = ctx
        .program()
        .accounts(accounts::PlaceBet {
            user: bettor.pubkey(),
            market: market_pda,
            user_position: position_pda,
            system_program: anchor_lang::system_program::ID,
        })
        .args(args::PlaceBet {
            amount: 1_000_000_000,
            bet_yes: true,
        })
        .instruction()
        .unwrap();

    ctx.execute_instruction(bet_ix, &[&bettor]).unwrap();

    // Advance time and resolve
    advance_time(&mut ctx, 999_999_999_999);

    let resolve_ix = ctx
        .program()
        .accounts(accounts::ResolveMarket {
            creator: creator.pubkey(),
            market: market_pda,
        })
        .args(args::ResolveMarket { outcome: true })
        .instruction()
        .unwrap();

    ctx.execute_instruction(resolve_ix, &[&creator]).unwrap();

    // First claim - should succeed
    let claim_ix = ctx
        .program()
        .accounts(accounts::ClaimWinnings {
            user: bettor.pubkey(),
            market: market_pda,
            user_position: position_pda,
        })
        .args(args::ClaimWinnings {})
        .instruction()
        .unwrap();

    let result = ctx
        .execute_instruction(claim_ix.clone(), &[&bettor])
        .unwrap();
    result.assert_success();

    // Second claim - should fail
    let result = ctx.execute_instruction(claim_ix, &[&bettor]);
    result.unwrap().assert_failure();
}
