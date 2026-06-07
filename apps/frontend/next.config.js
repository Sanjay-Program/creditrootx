/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",           // Required for multi-stage Docker build (copies server.js)
  // Suppress telemetry outbound connections inside Docker
  env: {
    NEXT_TELEMETRY_DISABLED: "1",
    NEXT_PUBLIC_API_URL:           process.env.NEXT_PUBLIC_API_URL           || "http://localhost:8000",
    NEXT_PUBLIC_CHAIN_ID:          process.env.NEXT_PUBLIC_CHAIN_ID          || "11155111",
    NEXT_PUBLIC_WALLETCONNECT_ID:  process.env.NEXT_PUBLIC_WALLETCONNECT_ID  || "",
    NEXT_PUBLIC_CREDIT_SCORER:     process.env.NEXT_PUBLIC_CREDIT_SCORER     || "",
    NEXT_PUBLIC_SOUL_TOKEN:        process.env.NEXT_PUBLIC_SOUL_TOKEN        || "",
    NEXT_PUBLIC_LENDING_POOL:      process.env.NEXT_PUBLIC_LENDING_POOL      || "",
    NEXT_PUBLIC_GOVERNANCE_TOKEN:  process.env.NEXT_PUBLIC_GOVERNANCE_TOKEN  || "",
  },
  images: {
    domains: ["ipfs.io", "gateway.pinata.cloud", "avatars.githubusercontent.com"],
  },
  webpack: (config, { webpack }) => {
    // Ignore optional dependencies that don't exist in the browser bundle
    config.plugins.push(
      new webpack.IgnorePlugin({
        resourceRegExp: /^(pino-pretty|@react-native-async-storage\/async-storage)$/,
      })
    );
    return config;
  },
};

module.exports = nextConfig;
