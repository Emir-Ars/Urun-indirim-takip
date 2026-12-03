/**
 * web/openapi.json dosyasından deterministik TypeScript şema tiplerini üretir
 * veya mevcut src/api/schema.ts dosyasının güncel olduğunu denetler (--check).
 */

import { readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

import openapiTS, { astToString } from "openapi-typescript";

const HEADER =
  "// Bu dosya web/openapi.json üzerinden otomatik üretilir; elle düzenlemeyin.\n" +
  "// Güncellemek için web/ klasöründe: npm run api:types\n\n";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const webDir = resolve(scriptDir, "..");
const openapiPath = resolve(webDir, "openapi.json");
const outputPath = resolve(webDir, "src", "api", "schema.ts");

function normalizeLf(text) {
  const unified = text.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  return unified.endsWith("\n") ? unified : `${unified}\n`;
}

async function renderSchemaTypes() {
  const ast = await openapiTS(pathToFileURL(openapiPath));
  return normalizeLf(`${HEADER}${astToString(ast)}`);
}

async function main() {
  const args = process.argv.slice(2);
  const checkOnly = args.includes("--check");
  const unknownArgs = args.filter((arg) => arg !== "--check");
  if (unknownArgs.length > 0) {
    console.error(`Bilinmeyen argüman: ${unknownArgs.join(", ")}`);
    process.exit(2);
  }

  const expected = await renderSchemaTypes();

  if (checkOnly) {
    let actual;
    try {
      actual = await readFile(outputPath, "utf8");
    } catch {
      console.error(
        "src/api/schema.ts bulunamadı. Üretmek için: npm run api:types",
      );
      process.exit(1);
    }
    if (actual !== expected) {
      console.error(
        "src/api/schema.ts, web/openapi.json ile uyuşmuyor. Güncellemek için: npm run api:types",
      );
      process.exit(1);
    }
    console.log("API tipleri güncel: src/api/schema.ts == web/openapi.json");
    return;
  }

  await writeFile(outputPath, expected, "utf8");
  console.log("API tipleri üretildi: src/api/schema.ts");
}

main().catch((error) => {
  console.error("API tip üretimi başarısız:", error);
  process.exit(1);
});
