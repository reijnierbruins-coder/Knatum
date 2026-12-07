import { Buffer } from "buffer";
import process from "process";

// Bitcoin/PSBT dependencies expect Node globals. Install the browser shims
// as an evaluated entry dependency before those modules initialize.
globalThis.Buffer = Buffer;
globalThis.process = process;
