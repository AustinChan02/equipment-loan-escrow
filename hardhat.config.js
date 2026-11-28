require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config();

const SEPOLIA_RPC_URL = process.env.SEPOLIA_RPC_URL || "https://ethereum-sepolia-rpc.publicnode.com";
const rawKey = (process.env.SEPOLIA_PRIVATE_KEY || "").trim();
const SEPOLIA_PRIVATE_KEY = /^[0-9a-fA-F]{64}$/.test(rawKey) ? `0x${rawKey}` : rawKey;
const ETHERSCAN_API_KEY = (process.env.ETHERSCAN_API_KEY || "").trim();

const sepoliaAccounts = /^0x[0-9a-fA-F]{64}$/.test(SEPOLIA_PRIVATE_KEY)
  ? [SEPOLIA_PRIVATE_KEY]
  : [];

/** @type {import("hardhat/config").HardhatUserConfig} */
module.exports = {
  solidity: {
    version: "0.8.35",
    settings: {
      optimizer: {
        enabled: true,
        runs: 200,
      },
      evmVersion: "cancun",
    },
  },
  networks: {
    hardhat: {
      chainId: 31337,
    },
    sepolia: {
      url: SEPOLIA_RPC_URL,
      chainId: 11155111,
      accounts: sepoliaAccounts,
    },
  },
  etherscan: {
    apiKey: ETHERSCAN_API_KEY,
  },
  mocha: {
    timeout: 120000,
  },
};
