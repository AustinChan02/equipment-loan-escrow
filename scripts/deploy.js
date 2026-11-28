/**
 * Deploys EquipmentDepositEscrow and records everything the report needs:
 * network, chain id, address, transaction hash, block number, deployer,
 * compiler settings and timestamp.
 *
 * Usage:
 *   npx hardhat run scripts/deploy.js --network sepolia
 */
const fs = require("fs");
const path = require("path");
const hre = require("hardhat");

const OUTPUT_DIR = path.join(__dirname, "..", "deployment");

async function main() {
  const { ethers, network, artifacts } = hre;

  const [deployer] = await ethers.getSigners();
  if (!deployer) {
    throw new Error(
      "No signer configured. Set SEPOLIA_PRIVATE_KEY in .env before deploying.",
    );
  }

  const provider = ethers.provider;
  const networkInfo = await provider.getNetwork();
  const balance = await provider.getBalance(deployer.address);

  console.log("──────────────────────────────────────────────────────────");
  console.log("Network      :", network.name);
  console.log("Chain ID     :", networkInfo.chainId.toString());
  console.log("Deployer     :", deployer.address);
  console.log("Balance      :", ethers.formatEther(balance), "ETH");
  console.log("──────────────────────────────────────────────────────────");

  if (balance === 0n) {
    throw new Error("Deployer balance is zero; fund the account before deploying.");
  }

  const artifact = await artifacts.readArtifact("EquipmentDepositEscrow");
  const solcConfig = hre.config.solidity.compilers?.[0]?.settings ?? {};

  const factory = await ethers.getContractFactory("EquipmentDepositEscrow");
  const escrow = await factory.deploy();
  const deploymentTx = escrow.deploymentTransaction();
  const receipt = await deploymentTx.wait();
  await escrow.waitForDeployment();

  const address = await escrow.getAddress();
  const block = await provider.getBlock(receipt.blockNumber);

  const record = {
    contractName: "EquipmentDepositEscrow",
    network: network.name,
    chainId: networkInfo.chainId.toString(),
    address,
    deployer: deployer.address,
    transactionHash: deploymentTx.hash,
    blockNumber: receipt.blockNumber,
    blockTimestamp: new Date(block.timestamp * 1000).toISOString(),
    gasUsed: receipt.gasUsed.toString(),
    gasPriceGwei: ethers.formatUnits(block.baseFeePerGas ?? 0n, "gwei"),
    compiler: {
      version: hre.config.solidity.compilers?.[0]?.version ?? hre.config.solidity.version,
      optimizer: solcConfig.optimizer ?? { enabled: true, runs: 200 },
      evmVersion: solcConfig.evmVersion ?? "default",
    },
    openzeppelinVersion: require("@openzeppelin/contracts/package.json").version,
    hardhatVersion: require("hardhat/package.json").version,
    etherscanUrl: `https://sepolia.etherscan.io/address/${address}`,
    bytecodeSize: (artifact.deployedBytecode.length - 2) / 2,
    deployedAt: new Date().toISOString(),
  };

  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  fs.writeFileSync(
    path.join(OUTPUT_DIR, "deployment-info.json"),
    JSON.stringify(record, null, 2) + "\n",
  );
  fs.writeFileSync(path.join(OUTPUT_DIR, "deployment-information.txt"), renderText(record));

  console.log("Contract     :", address);
  console.log("Tx hash      :", deploymentTx.hash);
  console.log("Block        :", receipt.blockNumber);
  console.log("Gas used     :", receipt.gasUsed.toString());
  console.log("Bytecode size:", record.bytecodeSize, "bytes");
  console.log("Etherscan    :", record.etherscanUrl);
  console.log("\nWrote deployment/deployment-info.json and deployment/deployment-information.txt");
}

function renderText(r) {
  return `CSIT5760 — EquipmentDepositEscrow deployment record
==================================================

Contract name                 : ${r.contractName}
Network                       : ${r.network}
Chain ID                      : ${r.chainId}
Contract address              : ${r.address}
Deployer address              : ${r.deployer}
Deployment transaction hash   : ${r.transactionHash}
Deployment block number       : ${r.blockNumber}
Deployment block timestamp    : ${r.blockTimestamp}
Gas used for deployment       : ${r.gasUsed}
Base fee at deployment        : ${r.gasPriceGwei} gwei
Deployed bytecode size        : ${r.bytecodeSize} bytes

Compiler version              : ${r.compiler.version}
Optimizer enabled             : ${r.compiler.optimizer.enabled}
Optimizer runs                : ${r.compiler.optimizer.runs}
EVM version                   : ${r.compiler.evmVersion}
OpenZeppelin Contracts        : ${r.openzeppelinVersion}
Hardhat                       : ${r.hardhatVersion}

Etherscan URL                 : ${r.etherscanUrl}
`;
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
