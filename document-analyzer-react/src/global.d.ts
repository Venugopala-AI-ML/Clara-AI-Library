// src/global.d.ts
declare global {
  // Augment globalThis to include importMeta
  const importMeta: { env: Record<string, string> };
}

// Make this file a module so TypeScript recognizes it
export {};
