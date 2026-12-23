// Runs a worker of the page in node: gives it the names that a worker in a browser has.
//   new Worker(new URL("./worker.mjs", import.meta.url), { workerData: "../src/past-worker.js" })
import { parentPort, workerData } from "node:worker_threads";

globalThis.onmessage = null;
globalThis.postMessage = (message, transfer) => parentPort.postMessage(message, transfer);
const early = [], keep = (data) => early.push(data);
parentPort.on("message", keep);
await import(workerData);
parentPort.off("message", keep);
parentPort.on("message", (data) => onmessage({ data }));
early.forEach((data) => onmessage({ data }));
