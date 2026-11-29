// Verify the deployed EquipmentDepositEscrow contract on Etherscan.
const fs = require("fs");
const path = require("path");
const hre = require("hardhat");

async function main() {
  const infoPath = path.join(__dirname, "..", "deployment", "deployment-info.json");
  if (!fs.existsSync(infoPath)) {
    throw new Error("deployment/deployment-info.json not found. Run scripts/deploy.js first.");
  }
  const info = JSON.parse(fs.readFileSync(infoPath, "utf8"));

  console.log("Verifying", info.address, "on", info.network);
  console.log("Compiler:", info.compiler.version, "optimizer runs:", info.compiler.optimizer.runs);

  await hre.run("verify:verify", {
    address: info.address,
    constructorArguments: [],
  });
  console.log(`Verified: ${info.etherscanUrl}#code`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
