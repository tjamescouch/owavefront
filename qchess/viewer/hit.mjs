// Hit-test the chess overlay. Glyphs are drawn at lobe positions, which can sit
// off the piece's home square, so a click is tested against those drawings first
// and only then against the board-plane square under the pointer.

export function squareName(file, rank) {
  return 'abcdefgh'[file] + (rank + 1);
}

export function squareAt(file, rank) {
  return {file, rank, name: squareName(file, rank)};
}

export function pointInPoly(x, y, pts) {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i], [xj, yj] = pts[j];
    const crosses = (yi > y) !== (yj > y);
    if (crosses && x < (xj - xi) * (y - yi) / ((yj - yi) || 1e-12) + xi) inside = !inside;
  }
  return inside;
}

export function squareQuad(file, rank, project) {
  return [
    project(file - 4, rank - 4),
    project(file - 3, rank - 4),
    project(file - 3, rank - 3),
    project(file - 4, rank - 3),
  ];
}

export function drawnGlyphs(glyphs, poses, project) {
  const drawn = [];
  for (const g of glyphs || []) {
    const pose = (poses && (poses.get ? poses.get(g.id) : poses[g.id])) || {x: g.x, y: g.y};
    const dx = pose.x - g.x, dy = pose.y - g.y;
    const lobes = g.lobes && g.lobes.length ? g.lobes : [{x: g.x, y: g.y, file: g.file, rank: g.rank, p: g.norm}];
    for (const lobe of lobes) {
      const [sx, sy] = project(lobe.x + dx, lobe.y + dy);
      drawn.push({piece: g, lobe, sx, sy});
    }
  }
  return drawn;
}

export function boardSquareAt(clientX, clientY, project) {
  for (let file = 0; file < 8; file++) for (let rank = 0; rank < 8; rank++) {
    if (pointInPoly(clientX, clientY, squareQuad(file, rank, project))) return squareAt(file, rank);
  }
  return null;
}

export function occupantAt(glyphs, file, rank) {
  return (glyphs || []).find(g => g.file === file && g.rank === rank) || null;
}

export function hitTest(clientX, clientY, {project, glyphs, poses, radius = 18} = {}) {
  const sq = boardSquareAt(clientX, clientY, project);
  // A spill lobe is drawn on neighbouring squares, including occupied ones.
  // The piece that stands on the clicked square wins over a neighbour's spill.
  if (sq) {
    const home = occupantAt(glyphs, sq.file, sq.rank);
    if (home) return {kind: 'piece', ...sq, piece: home, lobe: null};
  }
  let best = null, bestD = radius * radius;
  for (const drawn of drawnGlyphs(glyphs, poses, project)) {
    const d = (drawn.sx - clientX) ** 2 + (drawn.sy - clientY) ** 2;
    if (d <= bestD) { bestD = d; best = drawn; }
  }
  if (best) {
    const home = squareAt(best.piece.file, best.piece.rank);
    return {kind: 'piece', ...home, piece: best.piece, lobe: best.lobe};
  }
  return sq ? {kind: 'square', ...sq, piece: null} : null;
}
