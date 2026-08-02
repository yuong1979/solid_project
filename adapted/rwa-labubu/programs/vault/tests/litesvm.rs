// Token-2022 CPI test requirements:
// create_labubu_mint and mint_random instructions call CPI into the Token-2022 program.
// To test them, load the Token-2022 BPF binary into litesvm:
//   let token_2022_id = solana_sdk::pubkey!("TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb");
//   svm.add_program_from_file(token_2022_id, "path/to/spl_token_2022.so");
// The binary can be obtained from https://github.com/solana-program/token-2022/releases
// or via `cargo build-sbf -p spl-token-2022` in the solana-program/token-2022 repo.

extern crate anchor_lang;
use anchor_lang::declare_program;
use anchor_litesvm::{AnchorLiteSVM, Pubkey, Signer, TestHelpers};

declare_program!(vault);

use self::vault::accounts::LabubuCollection;
use self::vault::client::{accounts, args};

const PROGRAM_BYTES: &[u8] = include_bytes!("../../../target/deploy/vault.so");

fn get_collection_pda() -> Pubkey {
    Pubkey::find_program_address(&[b"collection"], &self::vault::ID).0
}

fn setup() -> anchor_litesvm::AnchorContext {
    AnchorLiteSVM::build_with_program(self::vault::ID, PROGRAM_BYTES)
}

#[test]
fn test_initialize_collection() {
    let mut ctx = setup();
    let authority = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let collection_pda = get_collection_pda();

    let ix = ctx
        .program()
        .accounts(accounts::InitializeCollection {
            authority: authority.pubkey(),
            collection: collection_pda,
            system_program: anchor_lang::system_program::ID,
        })
        .args(args::InitializeCollection {})
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(ix, &[&authority]).unwrap();
    result.assert_success();

    let collection: LabubuCollection = ctx.get_account(&collection_pda).unwrap();
    assert_eq!(collection.total_minted, 0);
    assert_eq!(collection.authority, authority.pubkey());
    for i in 0..10 {
        assert_eq!(collection.remaining_supply[i], 120);
    }
    assert_eq!(collection.remaining_supply[10], 6);
}

#[test]
fn test_initialize_collection_fails_twice() {
    let mut ctx = setup();
    let authority = ctx.svm.create_funded_account(10_000_000_000).unwrap();
    let collection_pda = get_collection_pda();

    let ix = ctx
        .program()
        .accounts(accounts::InitializeCollection {
            authority: authority.pubkey(),
            collection: collection_pda,
            system_program: anchor_lang::system_program::ID,
        })
        .args(args::InitializeCollection {})
        .instruction()
        .unwrap();

    let result = ctx.execute_instruction(ix.clone(), &[&authority]).unwrap();
    result.assert_success();

    let result = ctx.execute_instruction(ix, &[&authority]).unwrap();
    result.assert_failure();
}

#[test]
fn test_pda_derivation() {
    let (mint_pda, _mb) = Pubkey::find_program_address(&[b"labubu_mint", &[1]], &self::vault::ID);
    let (collection_pda, _cb) = Pubkey::find_program_address(&[b"collection"], &self::vault::ID);

    assert_eq!(mint_pda.to_bytes().len(), 32);
    assert_eq!(collection_pda.to_bytes().len(), 32);
}
