# Sepolia demonstration log

- Network: sepolia (chain id 11155111)
- Contract: `0x579cB806edd4FD04548A62c858C8C3Ef60aA1b8B`
- Etherscan: https://sepolia.etherscan.io/address/0x579cB806edd4FD04548A62c858C8C3Ef60aA1b8B
- Lender: `0xc44527c1020bFc6c05496F4f554Bb9e286dF3aBC`
- Borrower: `0x9E5BdE8928ec166199E9c248a37Ce263192923de` (ephemeral)
- Referee: `0x313DFAB808D40275ac818905fB13a0aF78f59440` (ephemeral)
- Deposit per loan: 0.001 ETH

| # | Step | Transaction hash | Block | Gas used |
|---|------|------------------|-------|----------|
| 1 | fund borrower account | `0xbbbb34b0b207a56493222897b8dd42264bd0e474d9b491ce5f7f64ed0041ba65` | 12242426 | 204600 |
| 2 | fund referee account | `0x6bbe6a6e321011da94f9567c54a7d858c2a089e039612ea7475b03c14c8583c8` | 12242427 | 204600 |
| 3 | loan 1: lender creates offer | `0xe9be6bb3967d033d0aa4161eceee409e5ec46ba55647ad3cc7d536852fe26202` | 12242428 | 479777 |
| 4 | loan 1: referee accepts role | `0xe6b1b3dd4e6cd2d81f2d1fc862ea3e947e2b9aaa5e4017202ac5011f712e5001` | 12242429 | 34226 |
| 5 | loan 1: borrower funds deposit | `0xacca20e319d097acfd485a0950c01f54860024a505a2cfcc9922b6a450bd5918` | 12242430 | 148822 |
| 6 | loan 1: borrower reports return | `0x91e3f91579a4f772da1f448b902a95f69bf0515819c5bc800c2030dfcb8b814a` | 12242432 | 32031 |
| 7 | loan 1: lender confirms return | `0x35d20fe77a5c23f9660f58939d87ff861ad58974c99585439597158b5cb81f00` | 12242433 | 148814 |
| 8 | loan 1: borrower withdraws refund | `0xbe4fc4dd91f1d1ea426aba77ad68629cd063334f4267363d9a012278dade4c99` | 12242434 | 51009 |
| 9 | loan 2: lender creates offer | `0xf8cc49f8cda2bed44ca241a09e7639ec9d34f4fd94366f06e8682508c66d7ca1` | 12242435 | 479777 |
| 10 | loan 2: referee accepts role | `0x01ea17550d6e7797630a5182d3165a7071aa3b5f5611738b147d01d03fd8705d` | 12242436 | 34226 |
| 11 | loan 2: borrower funds deposit | `0x99bf1b4404bbe85dff6a75fb6edb58a483540518e5c1d2d3e038d2f56c4c6f46` | 12242438 | 148822 |
| 12 | loan 2: borrower reports return | `0x9f30c336e227b1ba980a7e6888386085585b49c9dd407b20976c6047adf1b860` | 12242439 | 32031 |
| 13 | loan 2: lender opens dispute | `0x587755cd2fd67bdb5364cd2ad7679f8b75597cd0cfe976b39ff54ba519e36a8a` | 12242440 | 34047 |
| 14 | loan 2: referee rules 65/35 to borrower | `0x234952e4786012c60f10fb993e36e720e12a3b440bc9ba4211217d6c41ca3c8d` | 12242441 | 262363 |
| 15 | loan 2: borrower withdraws ruling share | `0x5c4b10387d6d24ce286355bef1aab22e0168fe41c2ea10b03e1a03be1095e4ae` | 12242442 | 51009 |
| 16 | loan 2: lender withdraws ruling share | `0xbdb37e56d3a5f9c320a2616af6d9f53805caddf220d080f0fca7f72ef0b1b77b` | 12242443 | 53453 |
| 17 | loan 3: lender creates offer (never funded) | `0x9a2fdbc49b544520637369e9fdf5f4a0dcc43d903afcd17a8fd8dfc314dc5d46` | 12242444 | 479777 |
| 18 | loan 3: anyone finalizes the funding timeout | `0xec8f9fd1cb46624ed19d36eb30b60b5c6ef5a5db5225a296dc1b4c1a0f847797` | 12242479 | 31987 |

## Final on-chain state

```json
{
  "loan1": {
    "loanId": "1",
    "status": 5,
    "deposit": "1000000000000000",
    "credits": {
      "0xc44527c1020bFc6c05496F4f554Bb9e286dF3aBC": "0",
      "0x9E5BdE8928ec166199E9c248a37Ce263192923de": "0"
    }
  },
  "loan2": {
    "loanId": "2",
    "status": 5,
    "deposit": "1000000000000000",
    "credits": {
      "0xc44527c1020bFc6c05496F4f554Bb9e286dF3aBC": "0",
      "0x9E5BdE8928ec166199E9c248a37Ce263192923de": "0"
    }
  },
  "loan3": {
    "loanId": "3",
    "status": 6,
    "deposit": "1000000000000000",
    "credits": {
      "0xc44527c1020bFc6c05496F4f554Bb9e286dF3aBC": "0",
      "0x9E5BdE8928ec166199E9c248a37Ce263192923de": "0"
    }
  },
  "escrowBalance": "0",
  "totalEscrowed": "0"
}
```
