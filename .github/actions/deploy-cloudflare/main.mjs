import { deploy, cloudflareApi } from "./release.mjs";

const account = process.env["INPUT_ACCOUNT-ID"];
const token = process.env["INPUT_API-TOKEN"];
if (!/^[a-f0-9]{32}$/.test(account) || !token) {
  throw new Error("Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in GitHub Actions secrets.");
}

try {
  await deploy(cloudflareApi(account, token));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
