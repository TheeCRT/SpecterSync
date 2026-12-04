// File metadata formatting (update time and hover text).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { formatStamp, fileTitle } from "../src/meta.js";

test("formatStamp keeps the stored offset", () => {
  assert.equal(formatStamp("2026-12-04T22:17:05+07:00"), "4 Dec 2026, 22:17 (UTC+7)");
  assert.equal(formatStamp("2026-12-05T00:05:00Z"), "5 Dec 2026, 00:05 (UTC)");
  assert.equal(formatStamp("2026-12-04T10:00:00+05:30"), "4 Dec 2026, 10:00 (UTC+5:30)");
  assert.equal(formatStamp("2026-12-04T10:00:00-08:00"), "4 Dec 2026, 10:00 (UTC-8)");
});

test("formatStamp rejects missing or malformed values", () => {
  for (const v of [undefined, null, "", "2026-12-04", "2026-12-04T22:17:05", "2026-13-04T22:17:05Z"]) {
    assert.equal(formatStamp(v), null, String(v));
  }
});

test("every manifest entry has a readable update time", () => {
  const manifest = JSON.parse(readFileSync(fileURLToPath(new URL("../data/manifest.json", import.meta.url)), "utf8"));
  for (const f of manifest.files) assert.ok(formatStamp(f.updated), `${f.file}: updated = ${f.updated}`);
});

test("fileTitle names the file, source and update time", () => {
  assert.equal(
    fileTitle("ghost_v0.csv", "runs/ghost/ghost_v0.csv", "2026-12-04T22:17:05+07:00"),
    "ghost_v0.csv\nsource: runs/ghost/ghost_v0.csv\nupdated 4 Dec 2026, 22:17 (UTC+7)",
  );
  assert.equal(fileTitle("mine.csv"), "mine.csv\nloaded from your computer");
});
