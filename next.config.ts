import type { NextConfig } from "next";

// Su GitHub Pages l'app è un sito statico servito sotto /mycelia (vedi .github/workflows/pages.yml).
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? "";
const statico = process.env.MYCELIA_STATICO === "1";

const nextConfig: NextConfig = {
  basePath: basePath || undefined,
  ...(statico
    ? { output: "export" as const, images: { unoptimized: true } }
    : {
        // Isolamento cross-origin: permette al riconoscimento di usare più core.
        // Un sito statico non può impostare intestazioni: lì il riconoscimento usa un solo core.
        async headers() {
          return [
            {
              source: "/:path*",
              headers: [
                { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
                { key: "Cross-Origin-Embedder-Policy", value: "require-corp" },
              ],
            },
          ];
        },
      }),
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
