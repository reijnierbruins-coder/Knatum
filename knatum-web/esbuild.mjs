import { build } from "esbuild";
await build({
  entryPoints: ["app/static/app.js"],
  bundle: true,
  minify: true,
  sourcemap: false,
  platform: "browser",
  alias: { "stream": "stream-browserify", "events": "events", "tiny-secp256k1": "@bitcoin-js/tiny-secp256k1-asmjs" },
  target: ["es2020"],
  outfile: "dist/app.js",
  define: { "process.env.NODE_ENV": '"production"' }
});
