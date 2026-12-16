/**
 * Convert the backend's deterministic (column, layer) layout into pixel coordinates.
 * Each layer is a horizontal row; rows are centred relative to the widest row.
 */
export interface LayoutInput {
  id: number;
  column: number;
  layer: number;
}

export interface PlacedNode {
  id: number;
  x: number;
  y: number;
}

export interface LayoutOptions {
  nodeWidth: number;
  nodeHeight: number;
  hGap: number;
  vGap: number;
  padding: number;
}

export const DEFAULT_LAYOUT: LayoutOptions = {
  nodeWidth: 170,
  nodeHeight: 54,
  hGap: 36,
  vGap: 70,
  padding: 24,
};

export function placeNodes(
  nodes: LayoutInput[],
  opts: LayoutOptions = DEFAULT_LAYOUT,
): { placed: Map<number, PlacedNode>; width: number; height: number } {
  const placed = new Map<number, PlacedNode>();
  if (nodes.length === 0) return { placed, width: opts.padding * 2, height: opts.padding * 2 };
  const perLayer = new Map<number, number>();
  for (const n of nodes) perLayer.set(n.layer, Math.max(perLayer.get(n.layer) ?? 0, n.column + 1));
  const maxCols = Math.max(...perLayer.values());
  const layers = Math.max(...nodes.map((n) => n.layer)) + 1;
  const step = opts.nodeWidth + opts.hGap;
  const width = opts.padding * 2 + maxCols * step - opts.hGap;
  const height = opts.padding * 2 + layers * (opts.nodeHeight + opts.vGap) - opts.vGap;
  for (const n of nodes) {
    const cols = perLayer.get(n.layer) ?? 1;
    const offset = ((maxCols - cols) * step) / 2;
    placed.set(n.id, {
      id: n.id,
      x: opts.padding + offset + n.column * step,
      y: opts.padding + n.layer * (opts.nodeHeight + opts.vGap),
    });
  }
  return { placed, width, height };
}

/** Cubic path from the bottom-centre of ``from`` to the top-centre of ``to``. */
export function edgePath(from: PlacedNode, to: PlacedNode, opts: LayoutOptions = DEFAULT_LAYOUT): string {
  const x1 = from.x + opts.nodeWidth / 2;
  const x2 = to.x + opts.nodeWidth / 2;
  if (to.y > from.y) {
    const y1 = from.y + opts.nodeHeight;
    const y2 = to.y;
    const my = (y1 + y2) / 2;
    return `M${x1},${y1} C${x1},${my} ${x2},${my} ${x2},${y2}`;
  }
  // Same layer or upward (cycles): arc over the top of the nodes.
  const y1 = from.y;
  const y2 = to.y + (to.y < from.y ? opts.nodeHeight : 0);
  const lift = Math.min(y1, y2) - opts.vGap * 0.6;
  return `M${x1},${y1} C${x1},${lift} ${x2},${lift} ${x2},${y2}`;
}
