
(function () {
  const log = [];
  let out = null;
  const say = (m) => { log.push(m); if (!out) { out = document.createElement('pre'); out.id = 'out';
      out.style.cssText = 'position:fixed;left:0;bottom:0;right:0;max-height:40%;overflow:auto;background:#fff;border-top:1px solid #ccc;padding:6px;font:11px monospace;z-index:99999;white-space:pre-wrap';
      document.body.appendChild(out); } out.textContent = log.join('\n'); };
  const svgOf = () => document.querySelector('#mapStage svg');
  const read = () => {
    const s = svgOf();
    if (!s) return 'no-svg';
    const vb = s.getAttribute('viewBox').split(/\s+/).map(Number);
    const pct = document.getElementById('zoomPct');
    return 'pct=' + (pct ? pct.textContent : '?') + ' vbW=' + vb[2].toFixed(1) + ' cx=' + (vb[0] + vb[2] / 2).toFixed(1) + ' cy=' + (vb[1] + vb[3] / 2).toFixed(1);
  };
  const pe = (type, id, x, y) => new PointerEvent(type, {
    pointerId: id, pointerType: 'touch', isPrimary: id === 1, bubbles: true, cancelable: true,
    clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1
  });
  const fire = (type, id, x, y) => document.getElementById('mapStage').dispatchEvent(pe(type, id, x, y));

  function run() {
    const stage = document.getElementById('mapStage');
    if (!stage || !svgOf()) { setTimeout(run, 400); return; }
    const r = stage.getBoundingClientRect();
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    say('stage ' + Math.round(r.width) + 'x' + Math.round(r.height));
    say('start         ' + read());

    fire('pointerdown', 1, cx - 45, cy - 10);
    fire('pointerdown', 2, cx + 45, cy + 10);
    for (let i = 1; i <= 8; i++) {
      fire('pointermove', 1, cx - 45 - i * 16, cy - 10 - i * 4);
      fire('pointermove', 2, cx + 45 + i * 16, cy + 10 + i * 4);
    }
    const pinch1 = read();
    say('pinch(벌림)   ' + pinch1);
    fire('pointerup', 1, cx - 173, cy - 42);
    say('up#1 (2→1)    ' + read());
    fire('pointerup', 2, cx + 173, cy + 42);
    setTimeout(() => {
      const settled = read();
      say('up#2 (0)      ' + settled);
      say('settle 후      ' + read() + (read() === settled ? '  (유지)' : '  (변경!)'));
      const zKeep = read();
      fire('pointerdown', 3, cx, cy);
      fire('pointerup', 3, cx, cy);
      setTimeout(() => {
        say('탭 후         ' + read() + (read() === zKeep ? '  OK 유지' : '  FAIL 바뀜'));
        const zin = document.querySelector('.zoomCtl [data-z="in"]');
        if (zin) zin.click();
        say('＋버튼        ' + read());
        fire('pointerdown', 4, cx - 30, cy);
        fire('pointermove', 4, cx - 30, cy + 40);
        fire('pointerup', 4, cx - 30, cy + 40);
        say('팬 후         ' + read());
        fire('pointerdown', 5, cx - 20, cy);
        fire('pointerdown', 6, cx + 20, cy);
        for (let i = 1; i <= 6; i++) {
          fire('pointermove', 5, cx - 20 + i * 4, cy);
          fire('pointermove', 6, cx + 20 - i * 4, cy);
        }
        say('pinch(오므림)  ' + read());
        fire('pointerup', 5, cx + 4, cy);
        fire('pointerup', 6, cx - 4, cy);
        setTimeout(() => {
          say('최종          ' + read());
          say('errors: ' + JSON.stringify(window.__errs || []));
          window.__pinchResult = log.join('\n');
        }, 700);
      }, 700);
    }, 800);
  }

  setTimeout(() => {
    location.hash = '#/map';
    setTimeout(run, 1500);
  }, 400);
})();
