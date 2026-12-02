export interface ImageCapabilities {
  sizes?: string[];
  max_images?: number;
  seed?: boolean;
  negative_prompt?: boolean;
}

export function imageSizeLabel(size: string, aspectOnly: boolean) {
  if (!aspectOnly) return size.replace("x", " × ");
  const [width, height] = size.split("x").map(Number);
  if (!width || !height) return size;
  const gcd = (a: number, b: number): number => (b ? gcd(b, a % b) : a);
  const divisor = gcd(width, height);
  return `${width / divisor}:${height / divisor} · ${width === height ? "Square" : width > height ? "Landscape" : "Portrait"}`;
}

/** Send only settings supported by the currently configured provider. */
export function imageConfiguration(
  capabilities: ImageCapabilities | undefined,
  selection: { size: string; count: number; seed: string; negative: string },
) {
  const sizes = capabilities?.sizes || [];
  const size = sizes.includes(selection.size)
    ? selection.size
    : sizes[0] || selection.size;
  const n = Math.max(
    1,
    Math.min(selection.count, capabilities?.max_images || 1),
  );
  return {
    size,
    n,
    ...(capabilities?.seed && selection.seed
      ? { seed: Number(selection.seed) }
      : {}),
    ...(capabilities?.negative_prompt && selection.negative
      ? { negative_prompt: selection.negative }
      : {}),
  };
}
