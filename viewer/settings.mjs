// The settings popup: S opens and closes it, Esc closes it. Hidden otherwise, so the
// screen stays black with only the point cloud. The choices are kept in this
// browser (localStorage); ?run= in the address wins over the kept run.
//
//   const s = settings(page, {onChange, films, titles});   // page: 'live', 'film' or 'repl' (points and
//   brightness only); films: the runs that can be shown here; titles: what each run is on this page
//   s.run, s.points, s.brightness, s.mode
//
// Changing the run or live/film loads the page again; points and brightness are
// handed to onChange and take effect at once.

// notice(text, runs) is what a page says instead when it cannot show anything: plain
// text on the black screen, with a link to each run that is there.

const KEY = 'owavefront-settings';
export const RUNS = {                                  // ?run= -> what it is
  'flux-0.5': 'half a flux quantum, 2D solve spread along the tube',
  'flux-0': 'no flux, 2D solve spread along the tube',
  'full-3d': 'half a flux quantum, all three dimensions solved',
};
export const POINTS = [100000, 200000, 400000, 800000];
export const MAX_POINTS = Math.max(...POINTS);
const DEFAULTS = {run: 'flux-0.5', points: 400000, brightness: 1, mode: 'live'};

function load() {
  let kept = {};
  try { kept = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { kept = {}; }
  const s = {...DEFAULTS, ...kept};
  if (!(s.run in RUNS)) s.run = DEFAULTS.run;
  if (!POINTS.includes(s.points)) s.points = DEFAULTS.points;
  if (!(s.brightness >= .25 && s.brightness <= 4)) s.brightness = DEFAULTS.brightness;
  if (s.mode !== 'live' && s.mode !== 'film') s.mode = DEFAULTS.mode;
  const asked = new URLSearchParams(location.search).get('run');
  if (asked !== null) s.run = asked.replace(/[^\w.-]/g, '');      // the address wins
  return s;
}

export function notice(text, runs = []) {
  const p = document.createElement('p');
  p.setAttribute('role', 'alert');
  p.style.cssText = 'position:fixed;inset:0;margin:auto;padding:0 20px;box-sizing:border-box;width:100%;max-width:36em;height:fit-content;' +
    'color:#cde;font:15px ui-monospace,Menlo,monospace;line-height:1.6;overflow-wrap:anywhere';
  p.textContent = text;
  for (const [name, href] of runs) {
    const a = document.createElement('a');
    a.href = href; a.textContent = name; a.style.color = '#7bf';
    p.append(' ', a);
  }
  document.body.append(p);
}

// caption(text) says in one line what the cloud is, then fades, so the screen is the
// point cloud alone again. It takes no clicks: a drag that starts on it still orbits.
export const CAPTION_SECONDS = 15;
export function caption(text) {
  const p = document.createElement('p');
  p.setAttribute('role', 'note');
  p.style.cssText = 'position:fixed;left:0;right:0;bottom:max(24px,env(safe-area-inset-bottom));margin:0 auto;padding:0 20px;box-sizing:border-box;' +
    'max-width:60em;text-align:center;text-wrap:balance;color:#cde;font:15px/1.5 ui-monospace,Menlo,monospace;text-shadow:0 0 6px #000,0 0 6px #000;' +
    'pointer-events:none;transition:opacity 1.5s';
  p.textContent = text;
  document.body.append(p);
  setTimeout(() => { p.style.opacity = 0; setTimeout(() => p.remove(), 1500); }, CAPTION_SECONDS * 1000);
}
// what the run shows, for someone who has not read the README
export const says = flux => 'One electron, drawn as a wave: it splits around a ' + (flux
  ? 'magnetic tube it can never touch, and the magnetism still shifts it.'
  : 'tube it can never touch. This tube has no magnetism inside.');

// The address of the page that shows these settings. A run that is only a film has no live page.
export function address(s) {
  const q = new URLSearchParams(location.search);
  q.set('run', s.mode === 'live' && !(s.run in RUNS) ? DEFAULTS.run : s.run);
  q.delete('film');
  return (s.mode === 'film' ? 'film.html' : 'index.html') + '?' + q;
}

export function settings(page, {onChange = () => {}, films = null, titles = RUNS} = {}) {
  const s = load();
  const save = () => {
    const {run, points, brightness, mode} = s;
    localStorage.setItem(KEY, JSON.stringify({run, points, brightness, mode}));
  };

  const box = document.createElement('div');
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-label', 'Settings');
  box.hidden = true;
  box.style.cssText = `position:fixed;top:16px;${page === 'repl' ? 'right' : 'left'}:16px;` + 'padding:12px 14px;background:#000;color:#9ab;' +
    'border:1px solid #234;font:12px ui-monospace,Menlo,monospace;line-height:1.9;z-index:1';
  const runs = Object.entries(titles).map(([k, why]) => `<option value="${k}" title="${why}">${k}</option>`).join('');
  box.innerHTML = `<style>
    [aria-label=Settings] select,[aria-label=Settings] input{font:inherit;background:#000;color:#cde;border:1px solid #234}
    [aria-label=Settings] label{display:grid;grid-template-columns:7em auto;align-items:center;gap:8px}
    [aria-label=Settings] small{color:#567}</style>
    ${page === 'repl' ? '' : `<label>run <select name="run">${runs}</select></label>
    <label>solve <select name="mode"><option value="live">live, on this GPU</option><option value="film">film, solved by SEL</option></select></label>`}
    <label>points <select name="points">${POINTS.map(n => `<option value="${n}">${n / 1000}k</option>`).join('')}</select></label>
    <label>brightness <input name="brightness" type="range" min="-2" max="2" step=".25"></label>
    <small>S or Esc to close</small>`;
  document.body.append(box);
  const field = n => box.querySelector(`[name=${n}]`);
  field('points').value = s.points;
  field('brightness').value = Math.log2(s.brightness);

  if (page !== 'repl') {
    if (films) for (const o of field('run').options) o.disabled = !films.includes(o.value);
    field('run').value = s.run;
    field('mode').value = page;                       // the select shows what this page is
    field('run').onchange = () => { s.run = field('run').value; save(); location.replace(address({...s, mode: page})); };
    field('mode').onchange = () => { s.mode = field('mode').value; save(); location.replace(address(s)); };
  }
  field('points').onchange = () => { s.points = +field('points').value; save(); onChange(s); };
  field('brightness').oninput = () => { s.brightness = 2 ** +field('brightness').value; save(); onChange(s); };

  // a text field keeps its S (the REPL's editor, say); a select or a slider does not type
  const typing = t => t instanceof HTMLElement && (t.isContentEditable || t.tagName === 'TEXTAREA' ||
    (t.tagName === 'INPUT' && !/^(range|checkbox|radio|button)$/.test(t.type)));
  addEventListener('keydown', e => {
    if (e.key === 'Escape' && !box.hidden) { box.hidden = true; e.preventDefault(); return; }
    if ((e.key === 's' || e.key === 'S') && !e.ctrlKey && !e.metaKey && !e.altKey && !typing(e.target)) {
      box.hidden = !box.hidden; e.preventDefault();
      if (!box.hidden) box.querySelector('select').focus();
    }
  });
  // The live page sends a kept 'film' choice to the film. The film page does not
  // send anyone back: it is also where a browser without WebGPU ends up.
  if (page === 'live' && s.mode === 'film') location.replace(address(s));
  return s;
}
