# Sepolia demonstration log

- Network: sepolia (chain id 11155111)
- Contract: `0x3A8F7a30430F14b0A4687709ABD5E1B8Bf091d9F`
- Etherscan: https://sepolia.etherscan.io/address/0x3A8F7a30430F14b0A4687709ABD5E1B8Bf091d9F
- Lender: `0xc44527c1020bFc6c05496F4f554Bb9e286dF3aBC`
- Borrower: `0x5e0Cb99B87aE04A8667cD811C7AEc303f17c7934` (ephemeral)
- Referee: `0x2C3BFc8dD1dD0D21509B6d88D6594829b93990b6` (ephemeral)
- Deposit per loan: 0.001 ETH

| # | Step | Transaction hash | Block | Gas used |
|---|------|------------------|-------|----------|
| 1 | fund borrower account | `0x4d9aadf063e9377a15e348a9d99e0b45ae2e7946727c94943d4c21dad37aa03c` | 12223920 | 204600 |
| 2 | fund referee account | `0xcc16419695974dc8d02f43f80496eb978c82da1a6b7dee0db6d73bbd4592fae2` | 12223921 | 204600 |
| 3 | loan 1: lender creates offer | `0x3e98617ade2b80a093f5989be970e67a6f9b2b3ad2d96ae5ca816baf89171759` | 12223922 | 479777 |
| 4 | loan 1: referee accepts role | `0xe4a0111392fdb5d47e0b7992d3a1d388c00f0444b4ebd90f2f58cfb979fb7190` | 12223923 | 34226 |
| 5 | loan 1: borrower funds deposit | `0x6280a6003016a95fd64add68186a2d2855f3dbe759cfe8f3d946ab304adeada2` | 12223924 | 148822 |
| 6 | loan 1: borrower reports return | `0xd620c9b6c92a9e2d4a7d1493efeaaf6b2df9156310fb89c396701a58d3aebe07` | 12223926 | 32031 |
| 7 | loan 1: lender confirms return | `0x9d299212ff9256508e3ee9aac95b500db11e64d9ea311f113e574c86fbe77dc2` | 12223927 | 148814 |
| 8 | loan 1: borrower withdraws refund | `0x57ab1038d1cf19c2436f8dd3301b8cef468d04af729b5881ac7d53d98f21cf2e` | 12223928 | 51009 |
| 9 | loan 2: lender creates offer | `0x7342d0be2e4c63fa10f537ed220a33263a2abfb3dee980512d71556315c99356` | 12223929 | 479777 |
| 10 | loan 2: referee accepts role | `0x7a5e678638a553b82d277deee5d3c2adfdd084662413794535a6fb925a230498` | 12223930 | 34226 |
| 11 | loan 2: borrower funds deposit | `0x1eda1bcc4be46053bd7c9aab826c020a747906b26d382c729a56f7b28e1f18ad` | 12223931 | 148822 |
| 12 | loan 2: borrower reports return | `0xeddbae102da4b04d992a5371077282a450255cb1dfc2c28c894a256110b5aefe` | 12223932 | 32031 |
| 13 | loan 2: lender opens dispute | `0xd2a2ebf9460dbcc64c21fa738424f887f4331d843f5acd6e266e75215f26d3b5` | 12223933 | 34047 |
| 14 | loan 2: referee rules 65/35 to borrower | `0xe5ce7a26a29cc7f5ba8f752856a465bb4df3b6721d7c74948ee30aa4ddb1802d` | 12223934 | 262363 |
| 15 | loan 2: borrower withdraws ruling share | `0x296f9086f00c192d9699b5cbfc2c69b319a72673dcd3bec7c040c2c77b18db49` | 12223935 | 51009 |
| 16 | loan 2: lender withdraws ruling share | `0x929c9638b005da5a8528eb0b299ce32025abe70ddd6d30f1d191c0f8328aae57` | 12223936 | 51009 |
| 17 | loan 3: lender creates offer (never funded) | `0xfc9c2da815d4fc43fea98c306a3944ccec5a2c30feeee8e6ef606e05110e4019` | 12223937 | 479777 |
| 18 | loan 3: anyone finalizes the funding timeout | `0xa832f7a5c8021ba3a4b15f9e2bb593cee301b1b707750b49b78e6a3c753a6290` | 12223947 | 31987 |

## Final on-chain state

```json
{
  "loan1": {
    "loanId": "1",
    "status": 5,
    "deposit": "1000000000000000",
    "credits": {
      "0xc44527c1020bFc6c05496F4f554Bb9e286dF3aBC": "0",
      "0x5e0Cb99B87aE04A8667cD811C7AEc303f17c7934": "0"
    }
  },
  "loan2": {
    "loanId": "2",
    "status": 5,
    "deposit": "1000000000000000",
    "credits": {
      "0xc44527c1020bFc6c05496F4f554Bb9e286dF3aBC": "0",
      "0x5e0Cb99B87aE04A8667cD811C7AEc303f17c7934": "0"
    }
  },
  "loan3": {
    "loanId": "3",
    "status": 6,
    "deposit": "1000000000000000",
    "credits": {
      "0xc44527c1020bFc6c05496F4f554Bb9e286dF3aBC": "0",
      "0x5e0Cb99B87aE04A8667cD811C7AEc303f17c7934": "0"
    }
  },
  "escrowBalance": "0",
  "totalEscrowed": "0"
}
```
