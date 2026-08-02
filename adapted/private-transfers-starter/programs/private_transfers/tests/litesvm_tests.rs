use anchor_lang::prelude::*;
use anchor_lang::solana_program::instruction::{AccountMeta, Instruction};
use anchor_lang::solana_program::system_program;
use anchor_litesvm::{AnchorLiteSVM, Signer, TestHelpers};
use borsh::{BorshDeserialize, BorshSerialize};

const PROGRAM_ID: Pubkey = pubkey!("E18mjY5Fi5Fbwwxmun3vS65SZc8UoXuQECfdWCijPdav");
const MOCK_VERIFIER_ID: Pubkey = pubkey!("EhC8sQdwFshy1r6fq2QfjpnKzMVu3WHreEN6QDLPtDcz");

const MIN_DEPOSIT: u64 = 1_000_000;
const DEPOSIT_AMOUNT: u64 = 5_000_000_000;
const WITHDRAW_AMOUNT: u64 = 1_000_000_000;

// Instruction discriminators: SHA256("global:<name>")[..8]
const DISCRIMINATOR_INITIALIZE: [u8; 8] = [175, 175, 109, 31, 13, 152, 155, 237];
const DISCRIMINATOR_DEPOSIT: [u8; 8] = [242, 35, 198, 137, 82, 225, 242, 182];
const DISCRIMINATOR_WITHDRAW: [u8; 8] = [183, 18, 70, 156, 148, 109, 161, 34];

// Account discriminators: SHA256("account:<name>")[..8]
const POOL_DISCRIMINATOR: [u8; 8] = [241, 154, 109, 4, 17, 177, 109, 188];
const NULLIFIER_SET_DISCRIMINATOR: [u8; 8] = [251, 219, 17, 100, 208, 102, 127, 25];

#[derive(BorshSerialize)]
struct DepositArgs {
    commitment: [u8; 32],
    new_root: [u8; 32],
    amount: u64,
}

#[derive(BorshSerialize)]
struct WithdrawArgs {
    proof: Vec<u8>,
    nullifier_hash: [u8; 32],
    root: [u8; 32],
    recipient: Pubkey,
    amount: u64,
}

#[derive(BorshDeserialize)]
struct PoolData {
    authority: Pubkey,
    total_deposits: u64,
    next_leaf_index: u64,
    current_root_index: u64,
    roots: [Pubkey; 10],
}

#[derive(BorshDeserialize)]
struct NullifierSetData {
    pool: Pubkey,
    nullifiers: Vec<Pubkey>,
}

fn find_pool_pda() -> Pubkey {
    Pubkey::find_program_address(&[b"pool"], &PROGRAM_ID).0
}

fn find_vault_pda(pool: &Pubkey) -> Pubkey {
    Pubkey::find_program_address(&[b"vault", pool.as_ref()], &PROGRAM_ID).0
}

fn find_nullifier_set_pda(pool: &Pubkey) -> Pubkey {
    Pubkey::find_program_address(&[b"nullifier", pool.as_ref()], &PROGRAM_ID).0
}

fn build_initialize_ix(
    pool: Pubkey,
    nullifier_set: Pubkey,
    vault: Pubkey,
    authority: Pubkey,
) -> Instruction {
    let mut data = Vec::from(DISCRIMINATOR_INITIALIZE);
    Instruction {
        program_id: PROGRAM_ID,
        accounts: vec![
            AccountMeta::new(pool, false),
            AccountMeta::new(nullifier_set, false),
            AccountMeta::new_readonly(vault, false),
            AccountMeta::new(authority, true),
            AccountMeta::new_readonly(system_program::ID, false),
        ],
        data,
    }
}

fn build_deposit_ix(
    pool: Pubkey,
    vault: Pubkey,
    depositor: Pubkey,
    commitment: [u8; 32],
    new_root: [u8; 32],
    amount: u64,
) -> Instruction {
    let args = DepositArgs {
        commitment,
        new_root,
        amount,
    };
    let mut data = Vec::from(DISCRIMINATOR_DEPOSIT);
    data.extend_from_slice(&borsh::to_vec(&args).unwrap());
    Instruction {
        program_id: PROGRAM_ID,
        accounts: vec![
            AccountMeta::new(pool, false),
            AccountMeta::new(vault, false),
            AccountMeta::new(depositor, true),
            AccountMeta::new_readonly(system_program::ID, false),
        ],
        data,
    }
}

fn build_withdraw_ix(
    pool: Pubkey,
    nullifier_set: Pubkey,
    vault: Pubkey,
    recipient: Pubkey,
    verifier: Pubkey,
    proof: Vec<u8>,
    nullifier_hash: [u8; 32],
    root: [u8; 32],
    recipient_key: Pubkey,
    amount: u64,
) -> Instruction {
    let args = WithdrawArgs {
        proof,
        nullifier_hash,
        root,
        recipient: recipient_key,
        amount,
    };
    let mut data = Vec::from(DISCRIMINATOR_WITHDRAW);
    data.extend_from_slice(&borsh::to_vec(&args).unwrap());
    Instruction {
        program_id: PROGRAM_ID,
        accounts: vec![
            AccountMeta::new_readonly(pool, false),
            AccountMeta::new(nullifier_set, false),
            AccountMeta::new(vault, false),
            AccountMeta::new(recipient, false),
            AccountMeta::new_readonly(verifier, false),
            AccountMeta::new_readonly(system_program::ID, false),
        ],
        data,
    }
}

fn read_pool(ctx: &anchor_litesvm::AnchorContext, addr: &Pubkey) -> PoolData {
    let acc = ctx.svm.get_account(addr).unwrap();
    let data = &acc.data;
    assert_eq!(
        &data[..8],
        POOL_DISCRIMINATOR,
        "Pool discriminator mismatch"
    );
    let data = &data[8..];
    PoolData {
        authority: Pubkey::new_from_array(data[..32].try_into().unwrap()),
        total_deposits: u64::from_le_bytes(data[32..40].try_into().unwrap()),
        next_leaf_index: u64::from_le_bytes(data[40..48].try_into().unwrap()),
        current_root_index: u64::from_le_bytes(data[48..56].try_into().unwrap()),
        roots: {
            let mut roots = [Pubkey::default(); 10];
            for i in 0..10 {
                roots[i] = Pubkey::new_from_array(
                    data[56 + i * 32..56 + (i + 1) * 32].try_into().unwrap(),
                );
            }
            roots
        },
    }
}

fn read_nullifier_set(ctx: &anchor_litesvm::AnchorContext, addr: &Pubkey) -> NullifierSetData {
    let acc = ctx.svm.get_account(addr).unwrap();
    let data = &acc.data;
    assert_eq!(
        &data[..8],
        NULLIFIER_SET_DISCRIMINATOR,
        "NullifierSet discriminator mismatch"
    );
    let data = &data[8..];
    let pool = Pubkey::new_from_array(data[..32].try_into().unwrap());
    let count = u32::from_le_bytes(data[32..36].try_into().unwrap()) as usize;
    let mut nullifiers = Vec::with_capacity(count);
    for i in 0..count {
        let start = 36 + i * 32;
        nullifiers.push(Pubkey::new_from_array(
            data[start..start + 32].try_into().unwrap(),
        ));
    }
    NullifierSetData { pool, nullifiers }
}

fn setup() -> anchor_litesvm::AnchorContext {
    let program_bytes = include_bytes!("../../../target/deploy/private_transfers.so");
    let verifier_bytes = include_bytes!("../../../target/deploy/mock_verifier.so");
    AnchorLiteSVM::new()
        .deploy_program(PROGRAM_ID, program_bytes)
        .deploy_program(MOCK_VERIFIER_ID, verifier_bytes)
        .build()
}

fn setup_initialized_pool(
    ctx: &mut anchor_litesvm::AnchorContext,
) -> (Pubkey, Pubkey, Pubkey, anchor_litesvm::Keypair) {
    let authority = ctx.create_funded_account(10_000_000_000).unwrap();
    let pool_pda = find_pool_pda();
    let vault_pda = find_vault_pda(&pool_pda);
    let nullifier_set_pda = find_nullifier_set_pda(&pool_pda);

    let ix = build_initialize_ix(pool_pda, nullifier_set_pda, vault_pda, authority.pubkey());
    let result = ctx.execute_instruction(ix, &[&authority]).unwrap();
    result.assert_success();

    (pool_pda, vault_pda, nullifier_set_pda, authority)
}

fn make_deposit(
    ctx: &mut anchor_litesvm::AnchorContext,
    pool_pda: Pubkey,
    vault_pda: Pubkey,
    amount: u64,
    commitment: [u8; 32],
    new_root: [u8; 32],
) -> anchor_litesvm::Keypair {
    let depositor = ctx.create_funded_account(20_000_000_000).unwrap();
    let ix = build_deposit_ix(
        pool_pda,
        vault_pda,
        depositor.pubkey(),
        commitment,
        new_root,
        amount,
    );
    ctx.execute_instruction(ix, &[&depositor])
        .unwrap()
        .assert_success();
    depositor
}

#[test]
fn test_initialize_pool() {
    let mut ctx = setup();
    let authority = ctx.create_funded_account(10_000_000_000).unwrap();
    let pool_pda = find_pool_pda();
    let vault_pda = find_vault_pda(&pool_pda);
    let nullifier_set_pda = find_nullifier_set_pda(&pool_pda);

    let ix = build_initialize_ix(pool_pda, nullifier_set_pda, vault_pda, authority.pubkey());
    let result = ctx.execute_instruction(ix, &[&authority]).unwrap();
    result.assert_success();

    let pool = read_pool(&ctx, &pool_pda);
    assert_eq!(pool.authority, authority.pubkey());
    assert_eq!(pool.total_deposits, 0);
    assert_eq!(pool.next_leaf_index, 0);
    assert_eq!(pool.current_root_index, 0);

    let ns = read_nullifier_set(&ctx, &nullifier_set_pda);
    assert_eq!(ns.pool, pool_pda);
    assert!(ns.nullifiers.is_empty());
}

#[test]
fn test_deposit_with_commitment() {
    let mut ctx = setup();
    let (pool_pda, vault_pda, _nullifier_set_pda, _authority) = setup_initialized_pool(&mut ctx);

    let commitment = [1u8; 32];
    let new_root = [2u8; 32];
    make_deposit(
        &mut ctx,
        pool_pda,
        vault_pda,
        DEPOSIT_AMOUNT,
        commitment,
        new_root,
    );

    let vault = ctx.svm.get_account(&vault_pda).unwrap();
    assert!(
        vault.lamports >= DEPOSIT_AMOUNT,
        "Vault should hold deposited lamports"
    );

    let pool = read_pool(&ctx, &pool_pda);
    assert_eq!(pool.total_deposits, 1);
    assert_eq!(pool.next_leaf_index, 1);
    assert_eq!(pool.roots[0], Pubkey::new_from_array(new_root));
}

#[test]
fn test_multiple_deposits() {
    let mut ctx = setup();
    let (pool_pda, vault_pda, _nullifier_set_pda, _authority) = setup_initialized_pool(&mut ctx);

    for i in 0..5 {
        let mut commitment = [0u8; 32];
        commitment[0] = i as u8;
        let mut new_root = [0u8; 32];
        new_root[0] = (i + 1) as u8;
        make_deposit(
            &mut ctx,
            pool_pda,
            vault_pda,
            DEPOSIT_AMOUNT,
            commitment,
            new_root,
        );
    }

    let pool = read_pool(&ctx, &pool_pda);
    assert_eq!(pool.total_deposits, 5);
    assert_eq!(pool.next_leaf_index, 5);
    assert_eq!(pool.current_root_index, 5);

    for i in 0..5 {
        let mut expected = [0u8; 32];
        expected[0] = (i + 1) as u8;
        assert_eq!(pool.roots[i], Pubkey::new_from_array(expected));
    }
}

#[test]
fn test_reject_small_deposit() {
    let mut ctx = setup();
    let (pool_pda, vault_pda, _nullifier_set_pda, _authority) = setup_initialized_pool(&mut ctx);

    let commitment = [1u8; 32];
    let new_root = [2u8; 32];
    let depositor = ctx.create_funded_account(10_000_000_000).unwrap();
    let ix = build_deposit_ix(
        pool_pda,
        vault_pda,
        depositor.pubkey(),
        commitment,
        new_root,
        MIN_DEPOSIT - 1,
    );
    let result = ctx.execute_instruction(ix, &[&depositor]).unwrap();
    result.assert_failure();
}

#[test]
fn test_reject_deposit_when_tree_full() {
    let mut ctx = setup();
    let (pool_pda, vault_pda, _nullifier_set_pda, _authority) = setup_initialized_pool(&mut ctx);

    let depositor = ctx.create_funded_account(300_000_000_000).unwrap();

    for i in 0..32 {
        let mut commitment = [0u8; 32];
        commitment[0] = i as u8;
        let mut new_root = [0u8; 32];
        new_root[0] = (i + 1) as u8;
        let ix = build_deposit_ix(
            pool_pda,
            vault_pda,
            depositor.pubkey(),
            commitment,
            new_root,
            DEPOSIT_AMOUNT,
        );
        ctx.execute_instruction(ix, &[&depositor])
            .unwrap()
            .assert_success();
    }

    let pool = read_pool(&ctx, &pool_pda);
    assert_eq!(pool.total_deposits, 32);

    let ix = build_deposit_ix(
        pool_pda,
        vault_pda,
        depositor.pubkey(),
        [33u8; 32],
        [33u8; 32],
        DEPOSIT_AMOUNT,
    );
    let result = ctx.execute_instruction(ix, &[&depositor]).unwrap();
    result.assert_failure();
}

#[test]
fn test_withdraw() {
    let mut ctx = setup();
    let (pool_pda, vault_pda, nullifier_set_pda, _authority) = setup_initialized_pool(&mut ctx);

    let new_root = [2u8; 32];
    make_deposit(
        &mut ctx,
        pool_pda,
        vault_pda,
        DEPOSIT_AMOUNT,
        [1u8; 32],
        new_root,
    );

    let recipient = ctx.create_funded_account(1_000_000_000).unwrap();
    let balance_before = ctx.svm.get_account(&recipient.pubkey()).unwrap().lamports;

    let ix = build_withdraw_ix(
        pool_pda,
        nullifier_set_pda,
        vault_pda,
        recipient.pubkey(),
        MOCK_VERIFIER_ID,
        vec![],
        [3u8; 32],
        new_root,
        recipient.pubkey(),
        WITHDRAW_AMOUNT,
    );
    let fee_payer = ctx.create_funded_account(1_000_000).unwrap();
    let result = ctx.execute_instruction(ix, &[&fee_payer]).unwrap();
    result.assert_success();

    let balance_after = ctx.svm.get_account(&recipient.pubkey()).unwrap().lamports;
    assert!(
        balance_after > balance_before,
        "Recipient should receive funds"
    );

    let ns = read_nullifier_set(&ctx, &nullifier_set_pda);
    assert_eq!(ns.nullifiers.len(), 1);
    assert_eq!(ns.nullifiers[0], Pubkey::new_from_array([3u8; 32]));
}

#[test]
fn test_reject_withdraw_invalid_root() {
    let mut ctx = setup();
    let (pool_pda, vault_pda, nullifier_set_pda, _authority) = setup_initialized_pool(&mut ctx);

    let new_root = [2u8; 32];
    make_deposit(
        &mut ctx,
        pool_pda,
        vault_pda,
        DEPOSIT_AMOUNT,
        [1u8; 32],
        new_root,
    );

    let recipient = ctx.create_funded_account(1_000_000_000).unwrap();
    let bad_root = [0xffu8; 32];
    let ix = build_withdraw_ix(
        pool_pda,
        nullifier_set_pda,
        vault_pda,
        recipient.pubkey(),
        MOCK_VERIFIER_ID,
        vec![],
        [3u8; 32],
        bad_root,
        recipient.pubkey(),
        WITHDRAW_AMOUNT,
    );
    let fee_payer = ctx.create_funded_account(1_000_000).unwrap();
    let result = ctx.execute_instruction(ix, &[&fee_payer]).unwrap();
    result.assert_failure();
}

#[test]
fn test_reject_nullifier_reuse() {
    let mut ctx = setup();
    let (pool_pda, vault_pda, nullifier_set_pda, _authority) = setup_initialized_pool(&mut ctx);

    let new_root = [2u8; 32];
    make_deposit(
        &mut ctx,
        pool_pda,
        vault_pda,
        DEPOSIT_AMOUNT * 2,
        [1u8; 32],
        new_root,
    );

    let recipient = ctx.create_funded_account(1_000_000_000).unwrap();
    let nullifier_hash = [3u8; 32];

    let ix1 = build_withdraw_ix(
        pool_pda,
        nullifier_set_pda,
        vault_pda,
        recipient.pubkey(),
        MOCK_VERIFIER_ID,
        vec![],
        nullifier_hash,
        new_root,
        recipient.pubkey(),
        WITHDRAW_AMOUNT,
    );
    let fee_payer = ctx.create_funded_account(1_000_000).unwrap();
    ctx.execute_instruction(ix1, &[&fee_payer])
        .unwrap()
        .assert_success();

    let recipient2 = ctx.create_funded_account(1_000_000_000).unwrap();
    let ix2 = build_withdraw_ix(
        pool_pda,
        nullifier_set_pda,
        vault_pda,
        recipient2.pubkey(),
        MOCK_VERIFIER_ID,
        vec![],
        nullifier_hash,
        new_root,
        recipient2.pubkey(),
        WITHDRAW_AMOUNT,
    );
    let fee_payer2 = ctx.create_funded_account(1_000_000).unwrap();
    let result = ctx.execute_instruction(ix2, &[&fee_payer2]).unwrap();
    result.assert_failure();
}

#[test]
fn test_withdraw_insufficient_balance() {
    let mut ctx = setup();
    let (pool_pda, vault_pda, nullifier_set_pda, _authority) = setup_initialized_pool(&mut ctx);

    let recipient = ctx.create_funded_account(1_000_000_000).unwrap();
    let ix = build_withdraw_ix(
        pool_pda,
        nullifier_set_pda,
        vault_pda,
        recipient.pubkey(),
        MOCK_VERIFIER_ID,
        vec![],
        [3u8; 32],
        [0u8; 32],
        recipient.pubkey(),
        WITHDRAW_AMOUNT,
    );
    let fee_payer = ctx.create_funded_account(1_000_000).unwrap();
    let result = ctx.execute_instruction(ix, &[&fee_payer]).unwrap();
    result.assert_failure();
}
