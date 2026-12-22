import js from "@eslint/js";
import { createNodeResolver, importX } from "eslint-plugin-import-x";
import reactHooks from "eslint-plugin-react-hooks";
import { defineConfig, globalIgnores } from "eslint/config";
import tseslint from "typescript-eslint";

// Imports only go down: pages → components/hooks → services → types/lib (ADR-0002).
const above = (target, from) => ({
  target: `./src/${target}`,
  from: from.map((folder) => `./src/${folder}`),
  message: "Imports only go down: pages → components/hooks → services → types/lib (ADR-0002).",
});

export default defineConfig([
  globalIgnores(["dist"]),
  {
    files: ["**/*.{ts,tsx}"],
    extends: [js.configs.recommended, tseslint.configs.strict, reactHooks.configs.flat.recommended],
    plugins: { "import-x": importX },
    settings: {
      "import-x/resolver-next": [createNodeResolver({ extensions: [".ts", ".tsx", ".js"] })],
    },
    rules: {
      "import-x/no-restricted-paths": [
        "error",
        {
          basePath: import.meta.dirname,
          zones: [
            above("components", ["pages"]),
            above("hooks", ["pages", "components"]),
            above("services", ["pages", "components", "hooks"]),
            above("lib", ["pages", "components", "hooks", "services"]),
            above("types", ["pages", "components", "hooks", "services", "lib"]),
          ],
        },
      ],
    },
  },
]);
