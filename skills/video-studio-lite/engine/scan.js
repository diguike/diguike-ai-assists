// Loaded into the page by `studio scan` only, never part of deck.html: rendering and frame-cache keys don't see it.
// ---------------------------------------------------------------- dense geometry scan (no screenshots)
// Every text on screen at this instant, where it really is: camera, scene and transforms applied,
// faded or clipped-away parts left out. qa.scan_* in Python turns many of these into time ranges.
window.__scan = () => {
  const c = shown[shown.length - 1];
  if (!c) return null;
  const memo = new Map(), isect = (a, b) => [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])];
  const vis = el => {
    if (memo.has(el)) return memo.get(el);
    const cs = getComputedStyle(el);
    const up = el === c || !el.parentElement ? {o: 1, clip: null} : vis(el.parentElement);
    let o = up.o * (+cs.opacity), clip = up.clip;
    if (cs.visibility === 'hidden' || cs.display === 'none') o = 0;
    // (the slide clips to the canvas too, but text cut by the canvas edge is what we are looking for)
    if (el !== c && (cs.overflowX !== 'visible' || cs.overflowY !== 'visible')) {
      const r = el.getBoundingClientRect(), b = [r.left, r.top, r.right, r.bottom];
      clip = clip ? isect(clip, b) : b;
    }
    const v = {o, clip, cs};
    memo.set(el, v);
    return v;
  };
  const opaque = el => {
    const v = vis(el), bg = v.cs.backgroundColor.match(/[\d.]+/g);
    if (v.o < .85) return false;
    return el.tagName === 'IMG' || (bg && bg.length >= 3 && (bg.length < 4 || +bg[3] >= .85));
  };
  const items = [];
  const walk = document.createTreeWalker(c, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const text = n.textContent.replace(/\s+/g, '');
    if (!text) continue;
    const host = n.parentElement;
    if (host.closest('.wm') || /^(STYLE|SCRIPT)$/.test(host.tagName)) continue;
    const v = vis(host);
    if (v.o < .35) continue;
    const rg = document.createRange();
    rg.selectNodeContents(n);
    let lines = [...rg.getClientRects()].filter(r => r.width > 1 && r.height > 1).map(r => [r.left, r.top, r.right, r.bottom]);
    if (v.clip) lines = lines.map(l => isect(l, v.clip)).filter(l => l[2] - l[0] > 1 && l[3] - l[1] > 1);
    lines = lines.filter(l => l[2] > 0 && l[0] < W && l[3] > 0 && l[1] < H);  // wholly off canvas: nobody sees it
    if (!lines.length) continue;
    // partly behind something opaque (a card flying over a label)? wholly behind it, nobody sees it
    let hidden = 0, probes = 0;
    for (const l of lines) for (const u of [.1, .3, .5, .7, .9]) {
      const x = l[0] + u * (l[2] - l[0]), y = (l[1] + l[3]) / 2;
      if (x < 0 || x >= W || y < 0 || y >= H) continue;
      probes++;
      for (const e of document.elementsFromPoint(x, y)) {
        if (e === host || e.contains(host) || host.contains(e)) break;
        if (c.contains(e) && opaque(e)) { hidden++; break; }
      }
    }
    if (probes && hidden === probes) continue;
    const r = host.getBoundingClientRect();
    const k = host.ownerSVGElement ? Math.abs(host.getScreenCTM().d) : (host.offsetHeight ? r.height / host.offsetHeight : 1);
    items.push({id: host.id || (typeof host.className === 'string' && host.className.split(' ')[0]) || host.tagName.toLowerCase(),
                text, o: +v.o.toFixed(2), lines: lines.map(l => l.map(Math.round)), fs: +(parseFloat(v.cs.fontSize) * k).toFixed(1),
                part: probes ? +(hidden / probes).toFixed(2) : 0});
  }
  const rects = el => { if (!el || !el.textContent.trim()) return []; const rg = document.createRange(); rg.selectNodeContents(el);
                        return [...rg.getClientRects()].filter(r => r.width > 1).map(r => [r.left, r.top, r.right, r.bottom].map(Math.round)); };
  const wm = c.querySelector(':scope > .wm');
  // a strip along the top that fades the world out behind the signature: [solid down to, gone by]
  let band = null;
  for (const e of c.children) {
    const bi = getComputedStyle(e).backgroundImage, r = e.getBoundingClientRect();
    if (r.top <= 0 && r.width >= W * .9 && r.height <= H * .2 && bi.includes('gradient')) {
      const m = bi.match(/([\d.]+)%/);
      band = [Math.round(r.height * (m ? +m[1] / 100 : .5)), Math.round(r.bottom)];
    }
  }
  return {items, band, sub: rects(document.getElementById('sub')), wm: wm && getComputedStyle(wm).display !== 'none' ? rects(wm) : []};
};
