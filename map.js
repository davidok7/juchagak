/* =========================================================================
   주차각 v3 · map.js
   화면 안에서 직접 그리는 '주차장 안내 지도' (외부 타일·CDN 없음).

   좌표를 실제 위경도에서 미터로 바꿔 투영하고, 그 위에 주차장(P)·진입 입구(문)·
   거점 본체·추천 동선을 얹습니다. 미니앱은 외부 네트워크가 막혀 있어도 그대로 뜹니다.
   ========================================================================= */

const MAPW = 360;
const MAPH = 300;

/* 위경도 → 원점(core) 기준 동/북 미터 */
function metersFrom(core, lat, lng) {
  const kx = 111320 * Math.cos(core.lat * Math.PI / 180);
  return { x: (lng - core.lng) * kx, y: (lat - core.lat) * 110540 };
}

function projection(v, H) {
  const core = v.core;
  const pts = [];
  (v.pins || []).forEach((p) => pts.push(metersFrom(core, p.lat, p.lng)));
  (v.alts || []).forEach((a) => {
    const m = metersFrom(core, a.lat, a.lng);
    if (Math.hypot(m.x, m.y) < 1200) pts.push(m);
  });
  let mx = 260, my = 220;
  pts.forEach((p) => { mx = Math.max(mx, Math.abs(p.x)); my = Math.max(my, Math.abs(p.y)); });
  const pad = Math.max(22, Math.min(46, H * 0.12));
  const k = Math.min((MAPW / 2 - pad) / mx, (H / 2 - pad) / my, 0.5);
  return {
    k,
    xy(lat, lng) {
      const m = metersFrom(core, lat, lng);
      return { x: MAPW / 2 + m.x * k, y: H / 2 - m.y * k };
    },
    xyM(m) { return { x: MAPW / 2 + m.x * k, y: H / 2 - m.y * k }; }
  };
}

const clampN = (v, a, b) => Math.max(a, Math.min(b, v));
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function labelW(text, size) {
  let w = 0;
  for (const ch of String(text)) w += /[ㄱ-힣]/.test(ch) ? size * 1.02 : size * 0.62;
  return w;
}

function bubble(px, py, label, opt) {
  const o = Object.assign({
    fill: '#fff', stroke: '#CBD5E1', ink: '#0D1B2A', size: 10.5, weight: 800,
    dash: '', active: false, pin: '', cls: 'mp', anchor: null, aria: ''
  }, opt || {});
  const w = o.w || Math.max(24, labelW(label, o.size) + 14);
  const h = o.size + 10;
  const sw = o.active ? 2.8 : 1.6;
  const dy = o.active ? -1.5 : 0;
  const lead = o.anchor
    ? `<line x1="${(o.anchor.x - px).toFixed(1)}" y1="${(o.anchor.y - py).toFixed(1)}" x2="0" y2="-4"
        stroke="${o.stroke}" stroke-width="1" opacity=".45" stroke-linecap="round"/>`
    : '';
  return `<g class="${o.cls} ${o.active ? 'on' : ''}" data-pin="${esc(o.pin)}" tabindex="0" role="button"
      aria-label="${esc(o.aria || label)}" transform="translate(${px.toFixed(1)},${py.toFixed(1)})">
      ${lead}
      ${o.active ? `<circle r="12" fill="none" stroke="${o.stroke}" stroke-width="1.2" opacity=".35"/>` : ''}
      <g transform="translate(0,${dy})">
        <path d="M-4.6 -4.4 L0 1 L4.6 -4.4 Z" fill="${o.fill}" stroke="${o.stroke}" stroke-width="1.1"/>
        <rect x="${(-w / 2).toFixed(1)}" y="${(-h - 4.6).toFixed(1)}" width="${w.toFixed(1)}" height="${h}"
          rx="${(h / 2).toFixed(1)}" fill="${o.fill}" stroke="${o.stroke}" stroke-width="${sw}"
          ${o.dash ? `stroke-dasharray="${o.dash}"` : ''} class="bb"/>
        <text x="0" y="${(-h - 4.6 + h / 2 + o.size * 0.36).toFixed(1)}" text-anchor="middle"
          font-size="${o.size}" font-weight="${o.weight}" fill="${o.ink}"
          style="letter-spacing:-.02em">${esc(label)}</text>
      </g>
    </g>`;
}

/* 등급 색 */
function statusInk(pct) {
  if (pct == null) return '#16C47F';
  return pct >= 90 ? '#FF4D4F' : pct >= 70 ? '#FFB020' : '#16C47F';
}

/**
 * opts: {H, active, filter:'all'|'lot'|'gate'|'alt', walkTo:alt, mini:false, tone}
 */
function mapSVG(v, opts) {
  const o = Object.assign({ H: MAPH, active: null, filter: 'all', walkTo: null, mini: false, onlyGate: null, onlyAlt: null }, opts || {});
  const H = o.H;
  const pr = projection(v, H);
  const core = v.core;
  const cpt = { x: MAPW / 2, y: H / 2 };
  const uid = 'm' + Math.random().toString(36).slice(2, 7);
  const out = [];

  out.push(`<defs>
    <pattern id="grid-${uid}" width="14" height="14" patternUnits="userSpaceOnUse">
      <circle cx="1" cy="1" r="1" fill="#D8E2EA" opacity=".75"/>
    </pattern>
    <filter id="sh-${uid}" x="-60%" y="-60%" width="220%" height="220%">
      <feDropShadow dx="0" dy="1.5" stdDeviation="1.8" flood-color="#0D1B2A" flood-opacity=".18"/>
    </filter>
    <marker id="ar-${uid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 Z" fill="#0FB5A6"/>
    </marker>
  </defs>`);

  /* 땅 */
  out.push(`<rect width="${MAPW}" height="${H}" fill="#EDF3F7"/>`);
  out.push(`<rect width="${MAPW}" height="${H}" fill="url(#grid-${uid})"/>`);

  /* 물 */
  (v.water || []).forEach((w) => {
    if (w.band === 'top') {
      const y = pr.xyM({ x: 0, y: w.my }).y;
      out.push(`<path d="M0 ${Math.max(0, y).toFixed(1)} H${MAPW} V0 H0 Z" fill="#CFE7F7"/>`);
      out.push(`<path d="M0 ${Math.max(0, y).toFixed(1)} H${MAPW}" stroke="#B6D8EE" stroke-width="1.2"/>`);
      out.push(`<text x="12" y="${(Math.max(0, y) + 15).toFixed(1)}" font-size="9.5" font-weight="800" fill="#5A93B8">${esc(w.label)}</text>`);
    } else {
      const p = pr.xyM({ x: w.mx, y: w.my });
      out.push(`<ellipse cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" rx="${(w.rx * pr.k).toFixed(1)}" ry="${(w.ry * pr.k).toFixed(1)}" fill="#CFE7F7" stroke="#B6D8EE" stroke-width="1"/>`);
      out.push(`<text x="${p.x.toFixed(1)}" y="${(p.y + 3.5).toFixed(1)}" text-anchor="middle" font-size="9" font-weight="800" fill="#5A93B8">${esc(w.label)}</text>`);
    }
  });

  /* 거점 본체 */
  if (!o.walkTo) {
    out.push(`<rect x="${(cpt.x - core.w / 2).toFixed(1)}" y="${(cpt.y - core.h / 2).toFixed(1)}"
      width="${core.w}" height="${core.h}" rx="11" fill="#0FB5A6" opacity=".16" stroke="#0FB5A6" stroke-width="1.4" stroke-dasharray="4 3"/>`);
  }

  /* 거점 이름 (핀보다 먼저 — 핀이 위에 오도록). 본체와 같은 자리에 주차장 핀이 있으면 생략 */
  const lotOnCore = (v.pins || []).some((p) => {
    if (p.kind !== 'lot') return false;
    const m = metersFrom(core, p.lat, p.lng);
    return Math.hypot(m.x, m.y) < 60;
  });
  if (!o.walkTo && !lotOnCore) {
    out.push(`<text x="${cpt.x}" y="${(cpt.y + 4).toFixed(1)}" text-anchor="middle"
      font-size="9.4" font-weight="900" fill="#0B8C82" stroke="#EDF3F7" stroke-width="3"
      paint-order="stroke" style="letter-spacing:-.03em">${esc(core.label)}</text>`);
  }

  /* 추천 진입 동선 (입구 → 주차장) */
  const route = v.route;
  let routeLabel = null;
  if (route && o.filter !== 'alt') {
    const a = (v.pins || []).find((p) => p.id === route.from);
    const b = (v.pins || []).find((p) => p.id === route.to);
    if (a && b) {
      const s = pr.xy(a.lat, a.lng), e = pr.xy(b.lat, b.lng);
      const mx = (s.x + e.x) / 2, my = (s.y + e.y) / 2;
      const len = Math.hypot(e.x - s.x, e.y - s.y) || 1;
      if (len >= 55) {
      const nx = -(e.y - s.y) / len, ny = (e.x - s.x) / len;
      out.push(`<path d="M${(s.x + nx * 6).toFixed(1)} ${(s.y + ny * 6).toFixed(1)} L${(e.x + nx * 6).toFixed(1)} ${(e.y + ny * 6).toFixed(1)}"
        fill="none" stroke="#0FB5A6" stroke-width="2.2" stroke-linecap="round"
        stroke-dasharray="7 5" marker-end="url(#ar-${uid})" opacity=".85"/>`);
      const lx = mx + nx * 15, ly = my + ny * 15;
      out.push(`<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" font-size="8.4" font-weight="800"
        fill="#0B9A8D" stroke="#EDF3F7" stroke-width="3" paint-order="stroke" style="letter-spacing:-.02em">추천 진입</text>`);
      routeLabel = { x: lx, y: ly - 4 };
      }
    }
  }

  /* 도보 동선 (우회 주차장 상세) */
  if (o.walkTo) {
    const s = pr.xy(o.walkTo.lat, o.walkTo.lng), e = cpt;
    out.push(`<path d="M${s.x.toFixed(1)} ${s.y.toFixed(1)} L${e.x.toFixed(1)} ${e.y.toFixed(1)}"
      fill="none" stroke="#2F6BFF" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round" opacity=".75"/>`);
  }

  /* --- 핀 자리 배치: 겹치면 바깥 방향으로 밀고 지시선을 긋습니다 --- */
  const placed = [];
  const fits = (x, y, w, h) => {
    const r = { l: x - w / 2 - 3, r: x + w / 2 + 3, t: y - h - 7, b: y + 3 };
    return !placed.some((o2) => !(r.r < o2.l || r.l > o2.r || r.b < o2.t || r.t > o2.b));
  };
  const put = (p, label, size) => {
    const w = Math.max(24, labelW(label, size) + 14), h = size + 10;
    const dx = p.x - cpt.x, dy = p.y - cpt.y;
    const len = Math.hypot(dx, dy) || 1;
    const ux = dx / len, uy = dy / len;
    let bx = p.x, by = p.y, moved = false;
    for (const step of [0, 20, 34, 48, 62]) {
      const tx = clampN(p.x + ux * step, w / 2 + 5, MAPW - w / 2 - 5);
      const ty = clampN(p.y + uy * step, h + 14, H - 14);
      bx = tx; by = ty;
      if (fits(tx, ty, w, h)) { moved = step > 0; break; }
    }
    placed.push({ l: bx - w / 2, r: bx + w / 2, t: by - h - 6, b: by + 2 });
    return { x: bx, y: by, moved, w, h };
  };
  /* 거점 이름 자리와 '추천 진입' 라벨 자리도 미리 잡아 둡니다 */
  placed.push({ l: cpt.x - 34, r: cpt.x + 34, t: cpt.y - 7, b: cpt.y + 7 });
  if (routeLabel) placed.push({ l: routeLabel.x - 22, r: routeLabel.x + 22, t: routeLabel.y - 9, b: routeLabel.y + 3 });

  const showLots = o.filter === 'all' || o.filter === 'lot';
  const showGates = o.filter === 'all' || o.filter === 'gate' || !!o.onlyGate;
  const lots = showLots
    ? (v.pins || []).filter((p) => p.kind === 'lot' && (!o.onlyGate || p.id !== o.onlyGate))
    : [];
  const gates = showGates
    ? (v.pins || []).filter((p) => p.kind === 'gate' && (!o.onlyGate || p.id === o.onlyGate))
    : [];
  const alts = (o.filter === 'all' || o.filter === 'alt')
    ? (v.alts || []).map((a, i) => Object.assign({}, a, { i, xy: pr.xy(a.lat, a.lng) }))
        .filter((a) => o.onlyAlt == null || a.i === o.onlyAlt)
        .filter((a) => {
          const m = metersFrom(core, a.lat, a.lng);
          if (Math.hypot(m.x, m.y) > 1200) return false;
          /* 이미 본체 주차장으로 찍힌 자리(예: P4)는 우회 핀을 겹쳐 찍지 않습니다 */
          return !lots.some((p) => {
            const q = metersFrom(core, p.lat, p.lng);
            return Math.hypot(q.x - m.x, q.y - m.y) < 90;
          });
        })
    : [];

  const lotPlaced = lots.map((p) => ({ p, g: put(pr.xy(p.lat, p.lng), p.label, p.active ? 10.6 : 10) }));
  const gatePlaced = gates.map((p) => ({ p, g: put(pr.xy(p.lat, p.lng), p.label, 9.2) }));
  const altPlaced = alts.map((a) => ({ a, g: put(a.xy, '우회', 9) }));

  /* 우회 주차장 (뒤) */
  altPlaced.forEach(({ a, g }) => {
    const active = o.active === 'alt' + a.i;
    out.push(`<circle cx="${a.xy.x.toFixed(1)}" cy="${a.xy.y.toFixed(1)}" r="2.2" fill="#2F6BFF"/>`);
    out.push(bubble(g.x, g.y, '우회', {
      fill: '#fff', stroke: '#2F6BFF', ink: '#23408F', size: 9, weight: 800,
      dash: '3.5 2.5', active, pin: 'alt' + a.i, cls: 'mp mpAlt', w: g.w,
      anchor: g.moved ? a.xy : null, aria: `우회 주차장 ${a.name}`
    }));
  });

  /* 입구 */
  gatePlaced.forEach(({ p, g }) => {
    const q = pr.xy(p.lat, p.lng);
    out.push(`<circle cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="2.2" fill="#1D2B3A"/>`);
    out.push(bubble(g.x, g.y, p.label, {
      fill: '#1D2B3A', stroke: '#1D2B3A', ink: '#fff', size: 9.2, weight: 800,
      active: o.active === p.id, pin: p.id, cls: 'mp mpGate', w: g.w,
      anchor: g.moved ? q : null, aria: p.name
    }));
  });

  /* 주차장 (앞) */
  lotPlaced.forEach(({ p, g }) => {
    const q = pr.xy(p.lat, p.lng);
    const ink = p.blocked ? '#8B9AA8' : statusInk(p.pct);
    out.push(`<circle cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="2.4" fill="${ink}"/>`);
    out.push(bubble(g.x, g.y, p.label, {
      fill: '#fff', stroke: ink, ink: '#0D1B2A', size: o.active === p.id ? 10.6 : 10, weight: 800,
      active: o.active === p.id, pin: p.id, cls: 'mp mpLot', w: g.w,
      anchor: g.moved ? q : null, aria: `${p.name} ${p.cap ? p.cap + '면' : ''}`
    }));
  });


  /* 북쪽·축척 (미니 지도에선 생략) */
  if (!o.mini) {
    out.push(`<g transform="translate(${MAPW - 22},24)">
      <path d="M0 -9 L5.5 6 L0 2.6 L-5.5 6 Z" fill="#5A6B7B"/>
      <text y="17" text-anchor="middle" font-size="9" font-weight="800" fill="#5A6B7B">N</text>
    </g>`);
    const target = [1000, 500, 300, 200, 100, 50];
    let m = 100;
    for (const c of target) { const pxc = c * pr.k; if (pxc >= 36 && pxc <= 100) { m = c; break; } }
    const px = m * pr.k;
    const by = H - 16;
    out.push(`<g transform="translate(12,${by})">
      <path d="M0 0 H${px.toFixed(1)}" stroke="#5A6B7B" stroke-width="2" stroke-linecap="round"/>
      <path d="M0 -3.5 V0 M${px.toFixed(1)} -3.5 V0" stroke="#5A6B7B" stroke-width="2" stroke-linecap="round"/>
      <text x="${(px + 5).toFixed(1)}" y="3.5" font-size="8.6" font-weight="800" fill="#5A6B7B">${m}m</text>
    </g>`);
  }

  return `<svg class="map" viewBox="0 0 ${MAPW} ${H}" preserveAspectRatio="xMidYMid meet"
    role="group" aria-label="${esc(v.name)} 주차장 안내 지도">${out.join('')}</svg>`;
}
