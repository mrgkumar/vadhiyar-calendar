import eslint from "@eslint/js";
import tseslint from "@typescript-eslint/eslint-plugin";
import parser from "@typescript-eslint/parser";
import reactHooks from "eslint-plugin-react-hooks";

export default [
  { ignores: ["dist", "node_modules"] },
  eslint.configs.recommended,
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: { parser, parserOptions: { ecmaVersion: "latest", sourceType: "module" } },
    plugins: { "@typescript-eslint": tseslint, "react-hooks": reactHooks },
    rules: { ...tseslint.configs.recommended.rules, ...reactHooks.configs.recommended.rules },
  },
  { files: ["**/*.{ts,tsx}"], languageOptions: { globals: { BroadcastChannel: "readonly", MessageEvent: "readonly", Response: "readonly", console: "readonly", document: "readonly", fetch: "readonly", window: "readonly", process: "readonly" } } },
];
