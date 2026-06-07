import { HardhatUserConfig } from "hardhat/config";
import "@nomicfoundation/hardhat-toolbox";
import "@nomicfoundation/hardhat-ethers";
import "@nomicfoundation/hardhat-verify";
import "hardhat-gas-reporter";
import "solidity-coverage";
import * as dotenv from "dotenv";

dotenv.config();

const PRIVATE_KEY   = process.env.DEPLOYER_PRIVATE_KEY || "0x" + "0".repeat(64);
const ALCHEMY_KEY   = process.env.ALCHEMY_API_KEY       || "";
const ETHERSCAN_KEY = process.env.ETHERSCAN_API_KEY     || "";
const POLYGONSCAN_KEY = process.env.POLYGONSCAN_API_KEY  || "";
const BASESCAN_KEY   = process.env.BASESCAN_API_KEY      || "";

const config: HardhatUserConfig = {
  solidity: {
    version: "0.8.24",
    settings: {
      optimizer: {
        enabled: true,
        runs: 200,
      },
      viaIR: true,
    },
  },

  networks: {
    // Local development
    hardhat: {
      chainId: 31337,
      allowUnlimitedContractSize: false,
    },
    localhost: {
      url: "http://127.0.0.1:8545",
      chainId: 31337,
    },

    // Testnets
    sepolia: {
      url: `https://eth-sepolia.g.alchemy.com/v2/${ALCHEMY_KEY}`,
      accounts: [PRIVATE_KEY],
      chainId: 11155111,
      gasPrice: "auto",
    },
    "polygon-amoy": {
      url: `https://polygon-amoy.g.alchemy.com/v2/${ALCHEMY_KEY}`,
      accounts: [PRIVATE_KEY],
      chainId: 80002,
      gasPrice: "auto",
    },
    "base-sepolia": {
      url: `https://base-sepolia.g.alchemy.com/v2/${ALCHEMY_KEY}`,
      accounts: [PRIVATE_KEY],
      chainId: 84532,
      gasPrice: "auto",
    },
  },

  etherscan: {
    apiKey: {
      sepolia:       ETHERSCAN_KEY,
      polygonAmoy:   POLYGONSCAN_KEY,
      baseSepolia:   BASESCAN_KEY,
    },
    customChains: [
      {
        network: "baseSepolia",
        chainId: 84532,
        urls: {
          apiURL:    "https://api-sepolia.basescan.org/api",
          browserURL:"https://sepolia.basescan.org",
        },
      },
      {
        network: "polygonAmoy",
        chainId: 80002,
        urls: {
          apiURL:    "https://api-amoy.polygonscan.com/api",
          browserURL:"https://amoy.polygonscan.com",
        },
      },
    ],
  },

  gasReporter: {
    enabled: process.env.REPORT_GAS === "true",
    currency: "USD",
    outputFile: "gas-report.txt",
    noColors: true,
    coinmarketcap: process.env.COINMARKETCAP_API_KEY,
  },

  paths: {
    sources:  "./src",
    tests:    "./test",
    cache:    "./cache",
    artifacts:"./artifacts",
  },

  mocha: {
    timeout: 120_000,
  },
};

export default config;
