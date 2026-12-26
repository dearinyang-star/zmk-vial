import { layouts } from './layout-catalog.mjs';

export function keyboardName(value = '') {
  return value.normalize('NFKD').toLowerCase().replace(/\p{Mark}/gu, '')
    .replace(/[ʻ’']/g, '').replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '')
    .replace(/_(?:left|right)(?:_tsraneio)?$/, '');
}

export function matchingLayouts(file, targets, candidates = layouts) {
  const stem = keyboardName(file.split('/').pop().replace(/\.keymap$/i, ''));
  const matching = (name) => candidates.filter((layout) => layout.aliases?.includes(name));
  const byFile = matching(stem);
  if (byFile.length) return byFile;
  const byTarget = new Set(targets.map(keyboardName).filter(Boolean));
  return byTarget.size === 1 ? matching([...byTarget][0]) : [];
}

export function chooseLayout(file, targets, count, choice, native = []) {
  const available = [...native, ...layouts].filter((layout) => layout.keys.length === count);
  if (choice === 'grid') return null;
  if (choice && choice !== 'auto') return available.find((layout) => layout.id === choice) || null;

  const imported = available.filter((layout) => native.includes(layout));
  const selected = imported.filter((layout) => layout.selected);
  if (selected.length === 1) return selected[0];
  if (imported.length === 1) return imported[0];
  if (imported.length > 1) return null;
  const candidates = matchingLayouts(file, targets, available);
  return candidates.length === 1 ? candidates[0] : null;
}

// Rotate around the Devicetree pivot, then describe the same rectangle by its
// new centre. This keeps CSS positioning and the bounds in the same units.
export function positionKeys(keys) {
  let left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity;
  const rectangles = keys.map(([x, y, w = 1, h = 1, angle = 0, rx = x + w / 2, ry = y + h / 2]) => {
    const radians = angle * Math.PI / 180;
    const c = Math.cos(radians), s = Math.sin(radians);
    const dx = x + w / 2 - rx, dy = y + h / 2 - ry;
    const cx = rx + dx * c - dy * s, cy = ry + dx * s + dy * c;
    const halfWidth = (Math.abs(w * c) + Math.abs(h * s)) / 2;
    const halfHeight = (Math.abs(w * s) + Math.abs(h * c)) / 2;
    left = Math.min(left, cx - halfWidth);
    right = Math.max(right, cx + halfWidth);
    top = Math.min(top, cy - halfHeight);
    bottom = Math.max(bottom, cy + halfHeight);
    return { x: cx - w / 2, y: cy - h / 2, w, h, angle };
  });
  return { width: right - left, height: bottom - top,
    keys: rectangles.map((key) => ({ ...key, x: key.x - left, y: key.y - top })) };
}
