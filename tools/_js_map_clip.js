() => {
  const st = document.querySelector('#mapStage').getBoundingClientRect();
  const items = [];
  document.querySelectorAll('#mapStage .mp, #mapStage .kdest, #mapStage .mpOff').forEach(g => {
    const r = g.getBoundingClientRect();
    if (!r.width) return;
    items.push({
      t: (g.textContent || '').trim().slice(0, 20),
      x: Math.round(r.x), right: Math.round(r.right), y: Math.round(r.y),
      w: Math.round(r.width),
      outR: Math.round(r.right - st.right + 0.4),
      outL: Math.round(st.x - r.x + 0.4),
      outT: Math.round(st.y - r.y + 0.4),
      outB: Math.round(r.bottom - st.bottom + 0.4)
    });
  });
  const clipped = items.filter(o => o.outR > 0 || o.outL > 0 || o.outT > 0 || o.outB > 0);
  return { venue: state.venId, filter: state.mapFilter,
           filters: [...document.querySelectorAll('.mfTools .filters .filter')]
             .map(c => { const r = c.getBoundingClientRect(); return c.innerText + ':' + Math.round(r.right); }),
           stageRight: Math.round(st.right), n: items.length,
           clipped: clipped, labels: items.map(o => o.t + '@' + o.right) };
}
