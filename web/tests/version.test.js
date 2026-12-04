// The version shown on each page matches VERSION in src/config.js.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { VERSION } from "../src/config.js";

const web = fileURLToPath(new URL("../", import.meta.url));

test("VERSION is MAJOR.MINOR.PATCH", () => {
  assert.match(VERSION, /^\d+\.\d+\.\d+$/);
});

for (const page of ["index.html", "present.html"]) {
  test(`${page} shows v${VERSION}`, () => {
    const html = readFileSync(web + page, "utf8");
    const shown = [...html.matchAll(/<span[^>]*data-version[^>]*>v([^<]*)<\/span>/g)].map((m) => m[1]);
    assert.deepEqual(shown, [VERSION]);
  });
}
