// Runs a worker of the page in node: gives it the names that a worker in a browser has.
//   new Worker(new URL("./worker.mjs", import.meta.url), { workerData: "../src/past-worker.js" })
import { parentPort, workerData } from "node:worker_threads";

// The workers send themselves a message to let others in. In a browser these come in between, in the order in
// which they were sent. Node first delivers up to a thousand messages of the same channel.
globalThis.MessageChannel = class {
  port1 = { onmessage: null };
  port2 = { postMessage: (data) => setImmediate(() => this.port1.onmessage({ data })) };
};

globalThis.onmessage = null;
globalThis.postMessage = (message, transfer) => parentPort.postMessage(message, transfer);
const early = [], keep = (data) => early.push(data);
parentPort.on("message", keep);
await import(workerData);
parentPort.off("message", keep);
parentPort.on("message", (data) => onmessage({ data }));
early.forEach((data) => onmessage({ data }));
