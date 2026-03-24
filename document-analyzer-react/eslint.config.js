import globals from 'globals';
import pluginJs from '@eslint/js';
import tseslint from 'typescript-eslint';
import pluginReact from 'eslint-plugin-react';
import pluginReactHooks from 'eslint-plugin-react-hooks';
import eslintPluginImport from 'eslint-plugin-import';
import eslintPluginPrettier from 'eslint-plugin-prettier';
import eslintPluginReactRefresh from 'eslint-plugin-react-refresh';
import checkFile from 'eslint-plugin-check-file';

// Includes Globals like Window and Module.Exports for node
const combinedGlobals = { ...globals.browser, ...globals.node };

export default [
  {
    ignores: ['.config/*', 'dist/', 'patches/*'],
  },
  {
    files: ['**/*.{js,mjs,cjs,ts,jsx,tsx}', '**/*.test.{js,ts,tsx}', '**/*.spec.{js,ts,tsx}'],
  },
  {
    languageOptions: { globals: combinedGlobals },
  },
  pluginJs.configs.recommended,
  ...tseslint.configs.recommended,
  pluginReact.configs.flat.recommended,
  {
    plugins: {
      import: eslintPluginImport,
      prettier: eslintPluginPrettier,
      'check-file': checkFile,
      'react-hooks': pluginReactHooks,
      'react-refresh': eslintPluginReactRefresh,
    },
    rules: {
      'react/react-in-jsx-scope': 'off',
      'prettier/prettier': 'error',
      'react-hooks/rules-of-hooks': 'error',
      '@typescript-eslint/consistent-type-definitions': ['error', 'interface'],
      '@typescript-eslint/explicit-module-boundary-types': 'warn',
      '@typescript-eslint/no-explicit-any': 'off',
      'react/jsx-pascal-case': 'error',
      'react/prop-types': 'off',
    },
    settings: {
      react: {
        version: 'detect',
      },
    },
  },
];
