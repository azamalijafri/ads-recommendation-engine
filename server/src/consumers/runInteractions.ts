/**
 * Interactions Consumer Bootstrap
 * ------------------------------
 * Entry point for starting the interactions consumer service.
 *
 * Functions:
 * - Main execution: Starts the interactions message consumer
 */

import { startInteractionsConsumer } from "./interactionsConsumer";

/**
 * Starts the interactions consumer service
 * @desc Initializes and runs the RabbitMQ message consumer
 * @throws {Error} If consumer fails to start
 * @returns {Promise<void>} Resolves when consumer starts successfully
 */
startInteractionsConsumer().catch((e) => {
  console.error("Interactions consumer failed to start:", e);
  process.exit(1);
});
