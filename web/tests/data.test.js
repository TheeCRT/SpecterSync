// Bundled files are byte-identical to the manifest and to their sources (web-viewer Req. 13.3).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";

const web = fileURLToPath(new URL("../", import.meta.url));
const repo = fileURLToPath(new URL("../../", import.meta.url));
const manifest = JSON.parse(readFileSync(web + "data/manifest.json", "utf8"));
const sha = (b) => createHash("sha256").update(b).digest("hex");

test("manifest lists files", () => {
  assert.ok(Array.isArray(manifest.files));
});

for (const f of manifest.files) {
  test(`bundled ${f.file}: size and SHA-256 match the manifest`, () => {
    const b = readFileSync(web + "data/" + f.file);
    assert.equal(b.length, f.bytes);
    assert.equal(sha(b), f.sha256);
  });
  test(`bundled ${f.file}: byte-identical to ${f.source}`, { skip: !existsSync(repo + f.source) }, () => {
    assert.ok(readFileSync(web + "data/" + f.file).equals(readFileSync(repo + f.source)));
  });
}
