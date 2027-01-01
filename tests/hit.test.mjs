// Pure hit-test math for the chess overlay. No browser.
import {describe, it} from 'node:test';
import assert from 'node:assert/strict';
import {boardSquareAt, hitTest, squareName} from '../qchess/viewer/hit.mjs';

const f2 = {
  id: 3, glyph: '♙', color: 'white', file: 5, rank: 1, x: 1.5, y: -2.5, norm: 1,
  lobes: [
    {file: 5, rank: 1, p: 0.58, x: 1.5, y: -2.5},
    {file: 5, rank: 2, p: 0.08, x: 1.5, y: -1.5},
  ],
};

// Orthographic board: file/rank map straight onto a 80 px grid, origin at (100, 100).
// A click 50 px from a square centre is still inside that square, and more than
// the old 80 px nearest-centre gate would allow on a large board... 50 < 80, so
// also check a 90 px offset on a 200 px square.
function project(x, y) {
  return [100 + (x + 4) * 80, 100 + (4 - y) * 80];
}
function projectBig(x, y) {
  return [40 + (x + 4) * 200, 40 + (4 - y) * 200];
}

const knight = {
  id: 1, glyph: '♘', color: 'white', file: 6, rank: 0, x: 2.5, y: -3.5, norm: 1,
  lobes: [
    {file: 5, rank: 0, p: 0.08, x: 1.5, y: -3.5},
    {file: 6, rank: 0, p: 0.58, x: 2.5, y: -3.5},
    {file: 7, rank: 0, p: 0.10, x: 3.5, y: -3.5},
  ],
};
const pawn = {
  id: 2, glyph: '♙', color: 'white', file: 6, rank: 1, x: 2.5, y: -2.5, norm: 1,
  lobes: [
    {file: 6, rank: 0, p: 0.10, x: 2.5, y: -3.5},
    {file: 6, rank: 1, p: 0.58, x: 2.5, y: -2.5},
  ],
};

describe('chess hit test', () => {
  it('names squares the way the viewer does', () => {
    assert.equal(squareName(6, 0), 'g1');
    assert.equal(squareName(5, 2), 'f3');
    assert.equal(squareName(1, 0), 'b1');
    assert.equal(squareName(2, 2), 'c3');
  });

  it('hits the knight on its home square and on a drawn spill lobe', () => {
    const home = project(2.5, -3.5);
    const spill = project(1.5, -3.5); // f1 lobe of the g1 knight
    const a = hitTest(home[0], home[1], {project, glyphs: [knight], radius: 22});
    const b = hitTest(spill[0], spill[1], {project, glyphs: [knight], radius: 22});
    console.log('home hit', a && a.name, a && a.kind, 'spill hit', b && b.name, b && b.kind);
    assert.equal(a.kind, 'piece');
    assert.equal(a.name, 'g1');
    assert.equal(b.kind, 'piece');
    assert.equal(b.name, 'g1');
  });

  it('does not let a pawn spill lobe steal the knight square', () => {
    const home = project(2.5, -3.5);
    const hit = hitTest(home[0], home[1], {project, glyphs: [knight, pawn], radius: 22});
    console.log('occupied square beats spill', hit && hit.name, hit && hit.piece && hit.piece.glyph);
    assert.equal(hit.name, 'g1');
    assert.equal(hit.piece.glyph, '♘');
  });

  it('hits an offset glyph that the old nearest-centre gate would miss', () => {
    // Glyph drawn 24 px off the home centre, still on the piece.
    const [cx, cy] = project(2.5, -3.5);
    const hit = hitTest(cx + 18, cy - 10, {project, glyphs: [knight], radius: 28});
    console.log('offset glyph', hit && hit.name, hit && hit.kind);
    assert.equal(hit.kind, 'piece');
    assert.equal(hit.name, 'g1');
  });

  it('keeps the destination square even when a pawn spill is drawn there', () => {
    const [cx, cy] = project(1.5, -1.5); // f3
    const hit = hitTest(cx, cy, {project, glyphs: [knight, f2], radius: 28});
    const dest = boardSquareAt(cx, cy, project);
    console.log('f3 spill hit', hit && hit.name, 'plane', dest && dest.name);
    assert.equal(dest.name, 'f3');
    assert.equal(hit.name, 'f2');
  });

  it('falls back to the board-plane square under the pointer', () => {
    const [cx, cy] = projectBig(0.5, -0.5); // e4 centre on a 200 px grid
    const edge = boardSquareAt(cx + 90, cy, projectBig);
    console.log('large-square edge', edge);
    assert.equal(edge.name, 'e4');
    const empty = hitTest(cx + 90, cy, {project: projectBig, glyphs: [], radius: 22});
    assert.equal(empty.kind, 'square');
    assert.equal(empty.name, 'e4');
  });

  it('still finds the square after a camera-like shear', () => {
    const yaw = 0.9, pitch = 0.25;
    const projectOrbit = (x, y) => {
      const xr = x * Math.cos(yaw) - y * Math.sin(yaw);
      const yr = x * Math.sin(yaw) + y * Math.cos(yaw);
      return [400 + xr * 70, 300 - (yr * Math.cos(pitch) * 70)];
    };
    const [sx, sy] = projectOrbit(2.5, -3.5);
    const hit = hitTest(sx, sy, {project: projectOrbit, glyphs: [knight], radius: 20});
    const dest = boardSquareAt(...projectOrbit(1.5, -1.5), projectOrbit);
    console.log('orbit hit', hit && hit.name, 'f3', dest);
    assert.equal(hit.name, 'g1');
    assert.equal(dest.name, 'f3');
  });
});
