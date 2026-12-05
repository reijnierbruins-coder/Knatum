import { build } from "esbuild";
await build({
  entryPoints: ["app/static/app.js"],
  bundle: true,
  minify: true,
  sourcemap: false,
  platform: "browser",
  target: ["es2020"],
  outfile: "dist/app.js",
  define: { "process.env.NODE_ENV": '"production"' }
});
