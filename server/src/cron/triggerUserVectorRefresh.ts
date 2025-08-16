/**
 * Trigger script to manually run the nightly user vector refresh.
 * Usage:
 *   npx ts-node src/cron/triggerUserVectorRefresh.ts
 */

import { refreshUserVectors } from "./nightlyUserVectors";

(async () => {
  console.log("🚀 Manually triggering user vector refresh...");
  try {
    await refreshUserVectors();
    console.log("✅ Manual refresh complete");
    process.exit(0);
  } catch (err) {
    console.error("❌ Error running manual refresh:", err);
    process.exit(1);
  }
})();
