// Format a server-computed ket. Amplitudes and squares come from /api/state.
const near0 = 0.015;

function formatTerm(term, first) {
  const re = term.re, im = term.im, ket = `|${term.square}⟩`;
  let sign = 1, body;
  if (Math.abs(im) < near0) {
    sign = re < 0 ? -1 : 1;
    body = Math.abs(re).toFixed(2);
  } else if (Math.abs(re) < near0) {
    sign = im < 0 ? -1 : 1;
    body = `${Math.abs(im).toFixed(2)}i`;
  } else {
    const isign = im >= 0 ? '+' : '';
    body = `(${re.toFixed(2)}${isign}${im.toFixed(2)}i)`;
  }
  if (first) return `${sign < 0 ? '−' : ''}${body}${ket}`;
  return `${sign < 0 ? ' − ' : ' + '}${body}${ket}`;
}

export function formatKet(piece) {
  if (!piece || piece.collapsed || !piece.terms || piece.terms.length < 2) return '';
  return `${piece.glyph}  |ψ⟩ ≈ ${piece.terms.map((term, i) => formatTerm(term, i === 0)).join('')}`;
}

export function formatKets(kets) {
  return (kets || []).map(formatKet).filter(Boolean);
}
