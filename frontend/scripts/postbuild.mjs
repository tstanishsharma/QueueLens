import { copyFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
copyFileSync(
  fileURLToPath(new URL("../THIRD_PARTY_NOTICES.txt", import.meta.url)),
  fileURLToPath(
    new URL(
      "../../src/queuelens/web/dashboard/THIRD_PARTY_NOTICES.txt",
      import.meta.url,
    ),
  ),
);
