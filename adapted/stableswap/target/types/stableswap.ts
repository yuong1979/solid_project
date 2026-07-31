/**
 * Program IDL in camelCase format in order to be used in JS/TS.
 *
 * Note that this is only a type helper and is not the actual IDL. The original
 * IDL can be found at `target/idl/stableswap.json`.
 */
export type Stableswap = {
  "address": "GTQnbrEHGdfvbqnTjZoZW2rdMBLHkVyjypShm7XemHwu",
  "metadata": {
    "name": "stableswap",
    "version": "0.1.0",
    "spec": "0.1.0",
    "description": "StableSwap AMM for stablecoin pairs on Solana"
  },
  "instructions": [
    {
      "name": "addLiquidity",
      "discriminator": [
        181,
        157,
        89,
        67,
        143,
        182,
        52,
        72
      ],
      "accounts": [
        {
          "name": "tokenMintA"
        },
        {
          "name": "tokenMintB"
        },
        {
          "name": "pool",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  111,
                  111,
                  108
                ]
              },
              {
                "kind": "account",
                "path": "lpMint"
              }
            ]
          }
        },
        {
          "name": "vaultA",
          "writable": true
        },
        {
          "name": "vaultB",
          "writable": true
        },
        {
          "name": "lpMint",
          "writable": true
        },
        {
          "name": "userTokenA",
          "writable": true
        },
        {
          "name": "userTokenB",
          "writable": true
        },
        {
          "name": "userLpToken",
          "writable": true
        },
        {
          "name": "oraclePriceFeedA"
        },
        {
          "name": "oraclePriceFeedB"
        },
        {
          "name": "user",
          "signer": true
        },
        {
          "name": "tokenProgram",
          "address": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        }
      ],
      "args": [
        {
          "name": "amountA",
          "type": "u64"
        },
        {
          "name": "amountB",
          "type": "u64"
        },
        {
          "name": "minLpOut",
          "type": "u64"
        }
      ]
    },
    {
      "name": "checkDepeg",
      "discriminator": [
        224,
        251,
        1,
        132,
        42,
        188,
        160,
        123
      ],
      "accounts": [
        {
          "name": "tokenMintA"
        },
        {
          "name": "tokenMintB"
        },
        {
          "name": "lpMint"
        },
        {
          "name": "pool",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  111,
                  111,
                  108
                ]
              },
              {
                "kind": "account",
                "path": "lpMint"
              }
            ]
          }
        },
        {
          "name": "oraclePriceFeedA"
        },
        {
          "name": "oraclePriceFeedB"
        }
      ],
      "args": []
    },
    {
      "name": "initializePool",
      "discriminator": [
        95,
        180,
        10,
        172,
        84,
        174,
        232,
        40
      ],
      "accounts": [
        {
          "name": "admin",
          "writable": true,
          "signer": true
        },
        {
          "name": "tokenMintA"
        },
        {
          "name": "tokenMintB"
        },
        {
          "name": "pool",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  111,
                  111,
                  108
                ]
              },
              {
                "kind": "account",
                "path": "lpMint"
              }
            ]
          }
        },
        {
          "name": "lpMint",
          "writable": true,
          "signer": true
        },
        {
          "name": "vaultA",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "account",
                "path": "pool"
              },
              {
                "kind": "const",
                "value": [
                  6,
                  221,
                  246,
                  225,
                  215,
                  101,
                  161,
                  147,
                  217,
                  203,
                  225,
                  70,
                  206,
                  235,
                  121,
                  172,
                  28,
                  180,
                  133,
                  237,
                  95,
                  91,
                  55,
                  145,
                  58,
                  140,
                  245,
                  133,
                  126,
                  255,
                  0,
                  169
                ]
              },
              {
                "kind": "account",
                "path": "tokenMintA"
              }
            ],
            "program": {
              "kind": "const",
              "value": [
                140,
                151,
                37,
                143,
                78,
                36,
                137,
                241,
                187,
                61,
                16,
                41,
                20,
                142,
                13,
                131,
                11,
                90,
                19,
                153,
                218,
                255,
                16,
                132,
                4,
                142,
                123,
                216,
                219,
                233,
                248,
                89
              ]
            }
          }
        },
        {
          "name": "vaultB",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "account",
                "path": "pool"
              },
              {
                "kind": "const",
                "value": [
                  6,
                  221,
                  246,
                  225,
                  215,
                  101,
                  161,
                  147,
                  217,
                  203,
                  225,
                  70,
                  206,
                  235,
                  121,
                  172,
                  28,
                  180,
                  133,
                  237,
                  95,
                  91,
                  55,
                  145,
                  58,
                  140,
                  245,
                  133,
                  126,
                  255,
                  0,
                  169
                ]
              },
              {
                "kind": "account",
                "path": "tokenMintB"
              }
            ],
            "program": {
              "kind": "const",
              "value": [
                140,
                151,
                37,
                143,
                78,
                36,
                137,
                241,
                187,
                61,
                16,
                41,
                20,
                142,
                13,
                131,
                11,
                90,
                19,
                153,
                218,
                255,
                16,
                132,
                4,
                142,
                123,
                216,
                219,
                233,
                248,
                89
              ]
            }
          }
        },
        {
          "name": "oraclePriceFeedA"
        },
        {
          "name": "oraclePriceFeedB"
        },
        {
          "name": "systemProgram"
        },
        {
          "name": "tokenProgram"
        },
        {
          "name": "associatedTokenProgram"
        },
        {
          "name": "rent",
          "address": "SysvarRent111111111111111111111111111111111"
        }
      ],
      "args": [
        {
          "name": "amplification",
          "type": "u64"
        },
        {
          "name": "baseFeeBps",
          "type": "u16"
        },
        {
          "name": "maxDynamicFeeBps",
          "type": "u16"
        },
        {
          "name": "depegThresholdBps",
          "type": "u16"
        },
        {
          "name": "maxPriceAgeSec",
          "type": "u64"
        }
      ]
    },
    {
      "name": "removeLiquidity",
      "discriminator": [
        80,
        85,
        209,
        72,
        24,
        206,
        177,
        108
      ],
      "accounts": [
        {
          "name": "tokenMintA"
        },
        {
          "name": "tokenMintB"
        },
        {
          "name": "pool",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  111,
                  111,
                  108
                ]
              },
              {
                "kind": "account",
                "path": "lpMint"
              }
            ]
          }
        },
        {
          "name": "vaultA",
          "writable": true
        },
        {
          "name": "vaultB",
          "writable": true
        },
        {
          "name": "lpMint",
          "writable": true
        },
        {
          "name": "userTokenA",
          "writable": true
        },
        {
          "name": "userTokenB",
          "writable": true
        },
        {
          "name": "userLpToken",
          "writable": true
        },
        {
          "name": "user",
          "signer": true
        },
        {
          "name": "tokenProgram",
          "address": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        }
      ],
      "args": [
        {
          "name": "lpAmount",
          "type": "u64"
        },
        {
          "name": "minA",
          "type": "u64"
        },
        {
          "name": "minB",
          "type": "u64"
        }
      ]
    },
    {
      "name": "swap",
      "discriminator": [
        248,
        198,
        158,
        145,
        225,
        117,
        135,
        200
      ],
      "accounts": [
        {
          "name": "pool",
          "writable": true
        },
        {
          "name": "oraclePriceFeedA"
        },
        {
          "name": "oraclePriceFeedB"
        },
        {
          "name": "user",
          "signer": true
        },
        {
          "name": "tokenProgram",
          "address": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        }
      ],
      "args": [
        {
          "name": "amountIn",
          "type": "u64"
        },
        {
          "name": "minAmountOut",
          "type": "u64"
        },
        {
          "name": "inputIndex",
          "type": "u8"
        },
        {
          "name": "outputIndex",
          "type": "u8"
        }
      ]
    }
  ],
  "accounts": [
    {
      "name": "pool",
      "discriminator": [
        241,
        154,
        109,
        4,
        17,
        177,
        109,
        188
      ]
    }
  ],
  "errors": [
    {
      "code": 6000,
      "name": "invalidAmplification",
      "msg": "Amplification parameter must be between 1 and 1,000,000"
    },
    {
      "code": 6001,
      "name": "invalidFee",
      "msg": "Fee exceeds maximum of 100%"
    },
    {
      "code": 6002,
      "name": "invalidFeeConfig",
      "msg": "Dynamic fee configuration is invalid"
    },
    {
      "code": 6003,
      "name": "invalidDepegThreshold",
      "msg": "Depeg threshold is outside the supported range"
    },
    {
      "code": 6004,
      "name": "invalidOracleAge",
      "msg": "Oracle price maximum age must be greater than zero"
    },
    {
      "code": 6005,
      "name": "slippageExceeded",
      "msg": "Slippage exceeded: output less than minimum"
    },
    {
      "code": 6006,
      "name": "insufficientLiquidity",
      "msg": "Insufficient liquidity in pool"
    },
    {
      "code": 6007,
      "name": "mathOverflow",
      "msg": "Math overflow"
    },
    {
      "code": 6008,
      "name": "zeroAmount",
      "msg": "Zero amount not allowed"
    },
    {
      "code": 6009,
      "name": "convergenceFailed",
      "msg": "Convergence failed in Newton's method"
    },
    {
      "code": 6010,
      "name": "emptyPool",
      "msg": "Pool is empty"
    },
    {
      "code": 6011,
      "name": "insufficientInitialLiquidity",
      "msg": "Initial liquidity too small"
    },
    {
      "code": 6012,
      "name": "singleSidedWithdrawalNotAllowed",
      "msg": "Single-sided withdrawals are not supported; LP exits must stay proportional"
    },
    {
      "code": 6013,
      "name": "invalidTokenIndex",
      "msg": "Invalid token index"
    },
    {
      "code": 6014,
      "name": "sameTokenSwap",
      "msg": "Input and output token must be different"
    },
    {
      "code": 6015,
      "name": "invalidRemainingAccounts",
      "msg": "Invalid remaining accounts for swap instruction"
    },
    {
      "code": 6016,
      "name": "invalidVault",
      "msg": "Invalid vault account"
    },
    {
      "code": 6017,
      "name": "invalidMint",
      "msg": "Invalid token mint"
    },
    {
      "code": 6018,
      "name": "invalidMintDecimals",
      "msg": "Both token mints must use the same decimals for this StableSwap pool"
    },
    {
      "code": 6019,
      "name": "invalidOracleAccount",
      "msg": "Invalid oracle account"
    },
    {
      "code": 6020,
      "name": "invalidSystemProgram",
      "msg": "Invalid system program account"
    },
    {
      "code": 6021,
      "name": "invalidTokenProgram",
      "msg": "Invalid token program account"
    },
    {
      "code": 6022,
      "name": "invalidAssociatedTokenProgram",
      "msg": "Invalid associated token program account"
    },
    {
      "code": 6023,
      "name": "staleOraclePrice",
      "msg": "Oracle price is stale"
    },
    {
      "code": 6024,
      "name": "invalidOraclePrice",
      "msg": "Oracle price is invalid"
    },
    {
      "code": 6025,
      "name": "poolPaused",
      "msg": "Pool is paused because one of the stablecoins is outside the peg band"
    }
  ],
  "types": [
    {
      "name": "oracleConfig",
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "oracleA",
            "type": "pubkey"
          },
          {
            "name": "oracleB",
            "type": "pubkey"
          },
          {
            "name": "maxDepegBps",
            "type": "u16"
          },
          {
            "name": "emergencyFeeBps",
            "type": "u16"
          },
          {
            "name": "enabled",
            "type": "bool"
          }
        ]
      }
    },
    {
      "name": "pool",
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "admin",
            "type": "pubkey"
          },
          {
            "name": "lpMint",
            "type": "pubkey"
          },
          {
            "name": "amplification",
            "type": "u64"
          },
          {
            "name": "feeBps",
            "type": "u16"
          },
          {
            "name": "tokenMints",
            "type": {
              "array": [
                "pubkey",
                2
              ]
            }
          },
          {
            "name": "bump",
            "type": "u8"
          },
          {
            "name": "oracleConfig",
            "type": {
              "defined": {
                "name": "oracleConfig"
              }
            }
          },
          {
            "name": "isPaused",
            "type": "bool"
          }
        ]
      }
    }
  ]
};
