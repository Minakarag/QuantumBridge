import type { AlgorithmInfo, Catalog, Classification, Purpose } from "../api/types";

export interface Config {
  algorithm: string;
  key_size: number | null;
}

export function classify(alg: AlgorithmInfo, keySize: number | null): Classification | undefined {
  return alg.classification[keySize === null ? "default" : String(keySize)];
}

export function algorithmsFor(catalog: Catalog, purpose: Purpose): AlgorithmInfo[] {
  return catalog.algorithms.filter((a) => a.purposes.includes(purpose));
}

const SAFE = new Set<Classification>(["post_quantum", "quantum_resistant"]);

/** Every purpose-compatible configuration acceptable as a migration target. */
export function safeTargets(catalog: Catalog, purpose: Purpose): Config[] {
  const out: Config[] = [];
  for (const alg of algorithmsFor(catalog, purpose)) {
    const sizes: (number | null)[] = alg.key_sizes.length ? alg.key_sizes : [null];
    for (const ks of sizes) {
      const c = classify(alg, ks);
      if (c && SAFE.has(c)) out.push({ algorithm: alg.id, key_size: ks });
    }
  }
  return out;
}

export const configKey = (c: Config) => `${c.algorithm}|${c.key_size ?? ""}`;
export const parseConfigKey = (k: string): Config => {
  const [algorithm, ks] = k.split("|");
  return { algorithm, key_size: ks ? Number(ks) : null };
};
