import { startInteractionsConsumer } from "./interactionsConsumer";

startInteractionsConsumer().catch((e) => {
  console.error("Interactions consumer failed to start:", e);
  process.exit(1);
});
