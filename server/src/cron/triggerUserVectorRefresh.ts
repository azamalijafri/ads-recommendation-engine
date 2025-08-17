/**
 * Trigger User Vector Refresh (Manual)
 * -----------------------------------
 * Provides manual execution of user vector refresh process.
 *
 * Functions:
 * - Main execution: Invokes the refreshUserVectors function
 */

import { refreshUserVectors } from "./nightlyUserVectors";

/**
 * Manually triggers user vector refresh
 * @desc Executes the same refresh logic as the nightly cron job
 * @returns {Promise<void>} Resolves when refresh completes or rejects on error
 */
(async () => {
  console.log("Manually triggering user vector refresh...");
  try {
    await refreshUserVectors();
    console.log("Manual refresh complete");
    process.exit(0);
  } catch (err) {
    console.error("Error running manual refresh:", err);
    process.exit(1);
  }
})();
