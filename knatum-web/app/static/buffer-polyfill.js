import { Buffer } from "buffer";

// Several Bitcoin/PSBT dependencies expect Node’s Buffer global. Install it
// as an evaluated entry dependency before those modules initialize.
globalThis.Buffer = Buffer;
