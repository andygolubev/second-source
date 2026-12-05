import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { deploy, cloudflareApi } from "./release.mjs";

const account = process.env["INPUT_ACCOUNT-ID"];
const token = process.env["INPUT_API-TOKEN"];
const commit = process.env.GITHUB_SHA;
if (!/^[a-f0-9]{32}$/.test(account) || !token || !/^[a-f0-9]{40}$/.test(commit)) {
  throw new Error("Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in GitHub Actions secrets.");
}

function pushImage({username, password}, registry) {
  const config = mkdtempSync(join(tmpdir(), "second-source-registry-"));
  const repository = registry + "/" + account + "/second-source";
  const tag = repository + ":" + commit;
  const docker = (args, options = {}) =>
    execFileSync("docker", ["--config", config, ...args], {encoding: "utf8", ...options});
  try {
    docker(["login", registry, "--username", username, "--password-stdin"], {input: password + "\n"});
    docker(["tag", "second-source-ci", tag]);
    docker(["push", tag], {stdio: "inherit"});
    const digests = JSON.parse(docker(["image", "inspect", "--format", "{{json .RepoDigests}}", tag]));
    const image = digests.find(ref => ref.startsWith(repository + "@") && /@sha256:[a-f0-9]{64}$/.test(ref));
    if (!image) throw new Error("Docker did not return a registry digest for the tested image.");
    return image;
  } finally {
    rmSync(config, {recursive: true, force: true});
  }
}

try {
  await deploy(cloudflareApi(account, token), pushImage);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
