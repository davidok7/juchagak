/* =========================================================================
   주차각 v4 · map.js
   화면 안에서 직접 그리는 '내비게이션 지도' (외부 타일·CDN 없음).

   · 도로망: OpenStreetMap 형상을 거점 좌표 기준 미터로 투영해 담은 GEO(mapdata_geo.js).
     간선도로는 흰 노면 + 회색 테두리, 고속화도로는 노란 노면, 공원 안 산책로는 점선.
   · 녹지·물·건물 블록을 실제 형상으로 깔고 도로명 라벨을 길 방향으로 눕혀 그립니다.
   · 그 위에 거점 본체, 진입 입구 → 추천 주차장 동선(굵은 화살표), 도보 동선, 핀, 범례를 얹습니다.
   · 확대는 viewBox 창을 좁히는 방식이라 배율이 그대로 화면에 반영됩니다(1 → 1.6 → 2.4 → 3.5).
     글자·핀은 확대 배율로 나눠 그려 화면에서는 같은 크기로 유지됩니다(진짜 지도처럼).
   ========================================================================= */

const MAPW = 360;

/* 위경도 → 원점(core) 기준 동/북 미터 */
function metersFrom(core, lat, lng) {
  const kx = 111320 * Math.cos(core.lat * Math.PI / 180);
  return { x: (lng - core.lng) * kx, y: (lat - core.lat) * 110540 };
}

/* 핀·물·동선이 모두 들어오도록 축척(k)을 계산 */
function projection(v, H) {
  const core = v.core;
  const pts = [];
  (v.pins || []).forEach((p) => pts.push(metersFrom(core, p.lat, p.lng)));
  (v.alts || []).forEach((a) => {
    const m = metersFrom(core, a.lat, a.lng);
    if (Math.hypot(m.x, m.y) < 1300) pts.push(m);
  });
  let mx = 300, my = 260;
  pts.forEach((p) => { mx = Math.max(mx, Math.abs(p.x)); my = Math.max(my, Math.abs(p.y)); });
  const pad = Math.max(24, Math.min(52, H * 0.11));
  const k = Math.min((MAPW / 2 - pad) / mx, (H / 2 - pad) / my, 0.62);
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
  for (const ch of String(text)) {
    if (/[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(ch)) w += size * 1.02;
    else if (/[A-Z0-9]/.test(ch)) w += size * 0.64;
    else w += size * 0.55;
  }
  return w;
}

/* 등급 색 */
function statusInk(pct) {
  if (pct == null) return '#16C47F';
  return pct >= 90 ? '#FF4D4F' : pct >= 70 ? '#FFB020' : '#16C47F';
}

/* 도로 등급별 노면 스타일 */
const ROAD_STYLE = [
  { w: 6.6, c: '#F4C689', cas: '#E3B173', dash: '' },        // 0 motorway
  { w: 5.9, c: '#F7D9A6', cas: '#E4BE86', dash: '' },        // 1 trunk
  { w: 5.0, c: '#FFFFFF', cas: '#D5DCE4', dash: '' },        // 2 primary
  { w: 4.0, c: '#FFFFFF', cas: '#D9DFE6', dash: '' },        // 3 secondary
  { w: 3.3, c: '#FFFFFF', cas: '#DDE2E8', dash: '' },        // 4 tertiary
  { w: 2.6, c: '#FFFFFF', cas: '#E1E6EB', dash: '' },        // 5 residential
  { w: 2.3, c: '#FDFEFF', cas: '#E2E7EC', dash: '' },        // 6 minor
  { w: 1.8, c: '#F9FBFC', cas: '#E5E9EE', dash: '' },        // 7 service
  { w: 2.3, c: '#F7F9FB', cas: '#E3E8ED', dash: '' },        // 8 pedestrian
  { w: 1.15, c: '#C7D5BF', cas: null, dash: '2.2 2.2' },     // 9 foot
  { w: 1.35, c: '#BBD2C0', cas: null, dash: '5 3' }          // 10 cycle
];
const ROAD_ORDER = [9, 10, 7, 8, 6, 5, 4, 3, 2, 1, 0];
const GREEN_FILL = {
  park: ['#CFE7C4', '#B4D6A6'],
  grass: ['#DCEFD2', '#C6E2B8'],
  wood: ['#C3DEB4', '#A9CE97'],
  pitch: ['#D8EBCB', '#C3DFB3'],
  water: ['#C6E1F2', '#A9CFE8']
};

/* 길 이름이 붙은 도로의 라벨 자리(폴리라인의 중심 근처, 길 방향) */
function roadLabelSpot(p, cx, cy) {
  let total = 0;
  const seg = [];
  for (let i = 0; i < p.length - 2; i += 2) {
    const len = Math.hypot(p[i + 2] - p[i], p[i + 3] - p[i + 1]);
    seg.push(len); total += len;
  }
  if (total < 46) return null;
  let best = null, bestD = Infinity, acc = 0;
  for (let i = 0; i < seg.length; i++) {
    const x0 = p[i * 2], y0 = p[i * 2 + 1], x1 = p[i * 2 + 2], y1 = p[i * 2 + 3];
    const t = 0.5;
    const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
    const d = Math.hypot(mx - cx, my - cy);
    if (d < bestD) {
      bestD = d;
      let ang = Math.atan2(y1 - y0, x1 - x0) * 180 / Math.PI;
      if (ang > 90) ang -= 180;
      if (ang < -90) ang += 180;
      best = { x: mx, y: my, a: ang };
    }
    acc += seg[i];
  }
  return best;
}

function centroid(pts) {
  let x = 0, y = 0, n = 0;
  for (let i = 0; i < pts.length; i += 2) { x += pts[i]; y += pts[i + 1]; n++; }
  return { x: x / Math.max(1, n), y: y / Math.max(1, n) };
}

/* 기본 레이어(도로·녹지·물·건물·철도) — 거점·높이마다 한 번만 만들어 캐시 */
const layerCache = new Map();
function baseLayers(v, H) {
  const key = v.id + '|' + H;
  if (layerCache.has(key)) return layerCache.get(key);
  const pr = projection(v, H);
  const geo = (typeof GEO !== 'undefined' && GEO.venues[v.id]) ? GEO.venues[v.id] : null;
  const names = (typeof GEO !== 'undefined' && GEO.names) || [];
  const cx = MAPW / 2, cy = H / 2;
  const out = [];
  const labels = [];
  const areaLabels = [];

  out.push(`<rect x="-260" y="-260" width="${MAPW + 520}" height="${H + 520}" fill="#F1F3F4"/>`);

  if (geo) {
    const px = (arr) => {
      let s = '';
      for (let i = 0; i < arr.length; i += 2) {
        const q = pr.xyM({ x: arr[i], y: arr[i + 1] });
        s += (i ? 'L' : 'M') + q.x.toFixed(1) + ' ' + q.y.toFixed(1);
      }
      return s + 'Z';
    };

    /* 공원·녹지 */
    geo.g.forEach((g) => {
      const kind = g[0] || 'grass';
      const [fill, stroke] = GREEN_FILL[kind] || GREEN_FILL.grass;
      out.push(`<path d="${px(g[3])}" fill="${fill}" stroke="${stroke}" stroke-width=".7"/>`);
      const nm = names[g[1]];
      if (nm && nm.length >= 3 && g[2] > 24000) {
        const c = centroid(g[3]);
        areaLabels.push({ t: nm, ...pr.xyM(c), s: 'park', a: g[2] });
      }
    });

    /* 물 */
    geo.w.forEach((w) => {
      out.push(`<path d="${px(w[2])}" fill="#C6E1F2" stroke="#A9CFE8" stroke-width=".8"/>`);
      const nm = names[w[0]];
      if (nm && w[1] > 3000) {
        const c = centroid(w[2]);
        areaLabels.push({ t: nm, ...pr.xyM(c), s: 'water', a: w[1] });
      }
    });

    /* 하천 (선) */
    geo.s.forEach((s) => {
      const p = s[1];
      let d = '';
      for (let i = 0; i < p.length; i += 2) {
        const q = pr.xyM({ x: p[i], y: p[i + 1] });
        d += (i ? 'L' : 'M') + q.x.toFixed(1) + ' ' + q.y.toFixed(1);
      }
      out.push(`<path d="${d}" fill="none" stroke="#AFD2EA" stroke-width="3.2" stroke-linecap="round" opacity=".85"/>`);
      const nm = names[s[0]];
      if (nm && p.length > 12) {
        const mid = pr.xyM({ x: p[Math.floor(p.length / 4) * 2], y: p[Math.floor(p.length / 4) * 2 + 1] });
        areaLabels.push({ t: nm, x: mid.x, y: mid.y, s: 'stream', a: 0 });
      }
    });

    /* 철도 (지하철) */
    geo.m.forEach((r) => {
      const p = r[0];
      let d = '';
      for (let i = 0; i < p.length; i += 2) {
        const q = pr.xyM({ x: p[i], y: p[i + 1] });
        d += (i ? 'L' : 'M') + q.x.toFixed(1) + ' ' + q.y.toFixed(1);
      }
      out.push(`<path d="${d}" fill="none" stroke="#B9C2CC" stroke-width="1.6" stroke-dasharray="7 4" opacity=".8"/>`);
    });

    /* 건물 */
    geo.b.forEach((b) => {
      out.push(`<path d="${px(b)}" fill="#E4E8EC" stroke="#D6DCE2" stroke-width=".5"/>`);
    });

    /* 도로: 등급 낮은 것부터 그려 간선이 위로 오게 */
    ROAD_ORDER.forEach((cls) => {
      const st = ROAD_STYLE[cls];
      geo.r.forEach((r) => {
        if (r[0] !== cls) return;
        const p = r[2];
        let d = '';
        const pp = [];
        let minx = 1e9, maxx = -1e9, miny = 1e9, maxy = -1e9;
        for (let i = 0; i < p.length; i += 2) {
          const q = pr.xyM({ x: p[i], y: p[i + 1] });
          d += (i ? 'L' : 'M') + q.x.toFixed(1) + ' ' + q.y.toFixed(1);
          pp.push(q.x, q.y);
          minx = Math.min(minx, q.x); maxx = Math.max(maxx, q.x);
          miny = Math.min(miny, q.y); maxy = Math.max(maxy, q.y);
        }
        if (maxx < -260 || minx > MAPW + 260 || maxy < -260 || miny > H + 260) return;
        if (st.cas) {
          out.push(`<path d="${d}" fill="none" stroke="${st.cas}" stroke-width="${(st.w + 1.7).toFixed(2)}" stroke-linecap="round" stroke-linejoin="round"/>`);
        }
        out.push(`<path d="${d}" fill="none" stroke="${st.c}" stroke-width="${st.w}" stroke-linecap="round" stroke-linejoin="round"${st.dash ? ` stroke-dasharray="${st.dash}"` : ''}/>`);
        const nm = names[r[1]];
        if (nm && cls <= 6 && p.length >= 4) {
          const spot = roadLabelSpot(pp, cx, cy);
          if (spot) labels.push({ t: nm, x: spot.x, y: spot.y, a: spot.a, cls, len: pp.length });
        }
      });
    });
  }

  const res = { html: out.join(''), labels, areaLabels, pr };
  layerCache.set(key, res);
  return res;
}

/* 말풍선(핀) — 확대 배율로 나눠 화면 크기를 일정하게 유지 */
function bubble(px, py, label, o) {
  const w = Math.max(26, labelW(label, o.size) + o.pad * 2 + (o.dot ? 7 : 0));
  const h = o.size + o.pad * 1.5;
  const sw = o.active ? 2.6 * o.zs : 1.5 * o.zs;
  const tail = o.tail === false ? '' : `<path d="M${-4.2 * o.zs} ${-4.4 * o.zs} L0 ${1 * o.zs} L${4.2 * o.zs} ${-4.4 * o.zs} Z"
      fill="${o.fill}" stroke="${o.stroke}" stroke-width="${sw * 0.8}"/>`;
  const dot = o.dot
    ? `<circle cx="${(-w / 2 + o.pad + 1.6).toFixed(1)}" cy="${(-h - 4.4 + h / 2).toFixed(1)}" r="${2.1 * o.zs}" fill="${o.dot}"/>`
    : '';
  return `<g class="${o.cls || 'mp'} ${o.active ? 'on' : ''}" data-pin="${esc(o.pin || '')}" tabindex="0" role="button"
      aria-label="${esc(o.aria || label)}" transform="translate(${px.toFixed(1)},${py.toFixed(1)})">
      ${o.anchor ? `<line x1="0" y1="0" x2="${(o.anchor.x - px).toFixed(1)}" y2="${(o.anchor.y - py).toFixed(1)}"
        stroke="${o.stroke}" stroke-width="${1 * o.zs}" opacity=".5" stroke-linecap="round"/>` : ''}
      ${o.active ? `<circle r="${14 * o.zs}" fill="none" stroke="${o.stroke}" stroke-width="${1.4 * o.zs}" opacity=".3"/>` : ''}
      ${tail}
      <rect x="${(-w / 2).toFixed(1)}" y="${(-h - 4.4).toFixed(1)}" width="${w.toFixed(1)}" height="${h.toFixed(1)}"
        rx="${(h / 2).toFixed(1)}" fill="${o.fill}" stroke="${o.stroke}" stroke-width="${sw}"
        ${o.dash ? `stroke-dasharray="${o.dash}"` : ''} class="bb"/>
      ${dot}
      <text x="${((o.dot ? 2 : 0)).toFixed(1)}" y="${(-h - 4.4 + h / 2 + o.size * 0.35).toFixed(1)}" text-anchor="middle"
        font-size="${o.size}" font-weight="${o.ink2 ? 500 : 700}" fill="${o.ink}"
        style="letter-spacing:-.02em">${esc(label)}</text>
    </g>`;
}

/* 창이 세계보다 클 때는 가운데 고정, 작을 때는 세계 밖으로 나가지 않게 */
function clampCenter(v, size, world) {
  if (size >= world) return world / 2;
  return clampN(v, size / 2, world - size / 2);
}

/**
 * opts: H, active, filter, walkTo, onlyGate, onlyAlt, mini,
 *       z(확대배율), cx, cy(중심), aspect(화면 가로/세로)
 */
function mapSVG(v, opts) {
  const o = Object.assign({
    H: 300, active: null, filter: 'all', walkTo: null, mini: false,
    onlyGate: null, onlyAlt: null, z: 1, cx: null, cy: null, aspect: null
  }, opts || {});
  const H = o.H;
  const z = o.z || 1;
  const base = baseLayers(v, H);
  const pr = base.pr;
  const core = v.core;
  const cpt = { x: MAPW / 2, y: H / 2 };
  const zs = z;                       /* 글자·핀 크기 보정 계수 */
  const uid = 'm' + Math.random().toString(36).slice(2, 7);
  const out = [];

  /* 확대 창 (viewBox) — 화면 비율에 맞춰 잘리지 않게 */
  const A0 = o.aspect || (MAPW / H);
  const baseW = Math.max(MAPW, H * A0);
  const baseH = baseW / A0;
  const vw = baseW / z, vh = baseH / z;
  const ccx = clampCenter(o.cx == null ? MAPW / 2 : o.cx, vw, MAPW);
  const ccy = clampCenter(o.cy == null ? H / 2 : o.cy, vh, H);
  const vx = ccx - vw / 2, vy = ccy - vh / 2;

  out.push(`<defs>
    <filter id="sh-${uid}" x="-60%" y="-60%" width="220%" height="220%">
      <feDropShadow dx="0" dy="${1.4 / zs}" stdDeviation="${1.6 / zs}" flood-color="#0D1B2A" flood-opacity=".2"/>
    </filter>
    <marker id="ar-${uid}" viewBox="0 0 10 10" refX="7.6" refY="5" markerWidth="3" markerHeight="3"
      orient="auto-start-reverse" markerUnits="strokeWidth">
      <path d="M0 0.6 L10 5 L0 9.4 Z" fill="#0EA79A"/>
    </marker>
    <clipPath id="cp-${uid}"><rect x="-300" y="-300" width="${MAPW + 600}" height="${H + 600}"/></clipPath>
  </defs>`);

  /* 1. 바탕 + 실제 지도 형상 */
  out.push(`<g clip-path="url(#cp-${uid})">${base.html}</g>`);

  /* 2. 길 이름 (길 방향으로 눕혀서) */
  const placed = [];
  const fits = (x, y, w, h) => {
    const r = { l: x - w / 2 - 2, r: x + w / 2 + 2, t: y - h - 4, b: y + 4 };
    return !placed.some((p) => !(r.r < p.l || r.l > p.r || r.b < p.t || r.t > p.b));
  };
  const inView = (x, y, m = 26) => x > vx - m && x < vx + vw + m && y > vy - m && y < vy + vh + m;

  if (!o.mini) {
    const roadLabels = base.labels
      .map((l) => ({ ...l, d: Math.hypot(l.x - ccx, l.y - ccy) }))
      .filter((l) => inView(l.x, l.y, 10))
      .sort((a, b) => a.cls - b.cls);
    let cnt = 0;
    const used = new Set();
    for (const l of roadLabels) {
      if (cnt >= 16) break;
      if (used.has(l.t)) continue;
      const w = labelW(l.t, 7.6) + 6;
      if (!fits(l.x, l.y, w, 9)) continue;
      used.add(l.t);
      placed.push({ l: l.x - w / 2, r: l.x + w / 2, t: l.y - 9, b: l.y + 3 });
      out.push(`<text x="${l.x.toFixed(1)}" y="${l.y.toFixed(1)}" font-size="${7.6 / zs}" font-weight="600"
        fill="#6C7A87" stroke="#F1F3F4" stroke-width="${2.4 / zs}" paint-order="stroke" stroke-linejoin="round"
        text-anchor="middle" transform="rotate(${l.a.toFixed(1)} ${l.x.toFixed(1)} ${l.y.toFixed(1)})"
        style="letter-spacing:-.01em">${esc(l.t)}</text>`);
      cnt++;
    }
    /* 공원·물·하천 이름 */
    base.areaLabels.filter((a) => inView(a.x, a.y, 0)).sort((a, b) => b.a - a.a).slice(0, 8).forEach((a) => {
      const isWater = a.s === 'water' || a.s === 'stream';
      const size = a.a > 200000 ? 9.6 : 8.2;
      if (!fits(a.x, a.y, labelW(a.t, size) + 6, size)) return;
      placed.push({ l: a.x - 20, r: a.x + 20, t: a.y - 9, b: a.y + 3 });
      out.push(`<text x="${a.x.toFixed(1)}" y="${a.y.toFixed(1)}" font-size="${size / zs}" font-weight="600"
        fill="${isWater ? '#5E93B8' : '#5D8B52'}" stroke="${isWater ? '#C6E1F2' : '#D3E8C8'}"
        stroke-width="${2.6 / zs}" paint-order="stroke" stroke-linejoin="round" text-anchor="middle"
        style="letter-spacing:.02em">${esc(a.t)}</text>`);
    });
  }

  /* 3. 거점 본체 */
  const cw = core.w, chh = core.h;
  out.push(`<rect x="${(cpt.x - cw / 2).toFixed(1)}" y="${(cpt.y - chh / 2).toFixed(1)}" width="${cw}" height="${chh}"
    rx="${8 / zs}" fill="#0DA79A" opacity=".13" stroke="#0DA79A" stroke-width="${1.6 / zs}" stroke-dasharray="${5 / zs} ${3 / zs}"/>`);

  const lotOnCore = (v.pins || []).some((p) => {
    if (p.kind !== 'lot') return false;
    const m = metersFrom(core, p.lat, p.lng);
    return Math.hypot(m.x, m.y) < 55;
  });
  if (!lotOnCore || o.walkTo) {
    out.push(`<text x="${(cpt.x).toFixed(1)}" y="${(cpt.y + 3.4 / zs).toFixed(1)}" text-anchor="middle"
      font-size="${9.6 / zs}" font-weight="700" fill="#0B8C82" stroke="#EAF3F1" stroke-width="${3 / zs}"
      paint-order="stroke" style="letter-spacing:-.02em">${esc(core.label)}</text>`);
  }

  /* 4. 진입 동선 (입구 → 주차장) — 굵은 화살표 */
  const route = v.route;
  if (route && o.filter !== 'alt') {
    const a = (v.pins || []).find((p) => p.id === route.from);
    const b = (v.pins || []).find((p) => p.id === route.to);
    if (a && b) {
      const s = pr.xy(a.lat, a.lng), e = pr.xy(b.lat, b.lng);
      const len = Math.hypot(e.x - s.x, e.y - s.y) || 1;
      const nx = -(e.y - s.y) / len, ny = (e.x - s.x) / len;
      const off = 5.5;
      const p0 = { x: s.x + nx * off, y: s.y + ny * off };
      const p1 = { x: e.x + nx * off, y: e.y + ny * off };
      const midx = (p0.x + p1.x) / 2, midy = (p0.y + p1.y) / 2;
      /* 흰 테두리 → 진한 청록 본선 → 화살촉 */
      out.push(`<path d="M${p0.x.toFixed(1)} ${p0.y.toFixed(1)} L${p1.x.toFixed(1)} ${p1.y.toFixed(1)}"
        fill="none" stroke="#FFFFFF" stroke-width="${11.5 / zs}" stroke-linecap="round" opacity=".95"/>`);
      out.push(`<path d="M${p0.x.toFixed(1)} ${p0.y.toFixed(1)} L${p1.x.toFixed(1)} ${p1.y.toFixed(1)}"
        fill="none" stroke="#0EA79A" stroke-width="${6.4 / zs}" stroke-linecap="round"
        stroke-dasharray="${13 / zs} ${8 / zs}" marker-end="url(#ar-${uid})"/>`);
      /* 중간 진행 화살표 */
      const dx = (p1.x - p0.x) / len, dy = (p1.y - p0.y) / len;
      [0.34, 0.62].forEach((t) => {
        const mx2 = p0.x + (p1.x - p0.x) * t, my2 = p0.y + (p1.y - p0.y) * t;
        const cs = 4.4 / zs;
        out.push(`<path d="M${(mx2 - dx * cs - dy * cs * 0.7).toFixed(1)} ${(my2 - dy * cs + dx * cs * 0.7).toFixed(1)}
          L${mx2.toFixed(1)} ${my2.toFixed(1)}
          L${(mx2 - dx * cs + dy * cs * 0.7).toFixed(1)} ${(my2 - dy * cs - dx * cs * 0.7).toFixed(1)}"
          fill="none" stroke="#0EA79A" stroke-width="${2 * zs}" stroke-linecap="round" stroke-linejoin="round"/>`);
      });
      /* '진입 동선' 라벨 — 동선이 짧으면 생략(핀·배지와 겹치지 않게) */
      if (len >= 118) {
        const lw = labelW('진입 동선', 8.4) + 12;
        const lx = clampN(midx + nx * (22 / zs), lw / 2 + 3, MAPW - lw / 2 - 3);
        const ly = clampN(midy + ny * (22 / zs), 16, H - 8);
        out.push(`<g transform="translate(${lx.toFixed(1)},${ly.toFixed(1)})">
          <rect x="${(-lw / 2).toFixed(1)}" y="${(-7.6 / zs).toFixed(1)}" width="${lw.toFixed(1)}" height="${15 / zs}"
            rx="${7.5 / zs}" fill="#FFFFFF" stroke="#0EA79A" stroke-width="${1.2 / zs}"/>
          <text x="0" y="${(3 / zs).toFixed(1)}" text-anchor="middle" font-size="${8.4 / zs}" font-weight="700"
            fill="#0B8C82" style="letter-spacing:-.02em">진입 동선</text></g>`);
        placed.push({ l: lx - lw / 2, r: lx + lw / 2, t: ly - 9, b: ly + 9 });
      }
    }
  }

  /* 5. 주차장 → 거점 도보 동선 (STEP 3) */
  const walkFrom = o.walkTo || (route && (v.pins || []).find((p) => p.id === route.to));
  if (walkFrom && o.filter !== 'alt') {
    const s = pr.xy(walkFrom.lat, walkFrom.lng);
    const d = Math.hypot(s.x - cpt.x, s.y - cpt.y);
    if (d > 26) {
      out.push(`<path d="M${s.x.toFixed(1)} ${s.y.toFixed(1)} L${cpt.x.toFixed(1)} ${cpt.y.toFixed(1)}"
        fill="none" stroke="#2F6BFF" stroke-width="${2.6 / zs}" stroke-dasharray="${1.5 / zs} ${5 / zs}"
        stroke-linecap="round" opacity=".8"/>`);
    }
  }
  if (o.walkTo) {
    const s = pr.xy(o.walkTo.lat, o.walkTo.lng);
    out.push(`<path d="M${s.x.toFixed(1)} ${s.y.toFixed(1)} L${cpt.x.toFixed(1)} ${cpt.y.toFixed(1)}"
      fill="none" stroke="#2F6BFF" stroke-width="${2.6 / zs}" stroke-dasharray="${1.6 / zs} ${5.4 / zs}"
      stroke-linecap="round" opacity=".85"/>`);
  }

  /* 6. 핀 자리 배치 (겹치면 바깥으로 밀고 지시선) */
  placed.push({ l: cpt.x - 32, r: cpt.x + 32, t: cpt.y - 8, b: cpt.y + 8 });
  const put = (p, label, size, pad) => {
    const w = Math.max(26, labelW(label, size) + pad * 2), h = size + pad * 1.5;
    const dx = p.x - cpt.x, dy = p.y - cpt.y;
    const len = Math.hypot(dx, dy) || 1;
    const ux = dx / len, uy = dy / len;
    let bx = p.x, by = p.y, moved = false;
    for (const step of [0, 22, 36, 52, 68]) {
      const tx = clampN(p.x + ux * step, w / 2 + 6, MAPW - w / 2 - 6);
      const ty = clampN(p.y + uy * step, h + 14, H - 12);
      bx = tx; by = ty;
      if (fits(tx, ty, w, h)) { moved = step > 0; break; }
    }
    placed.push({ l: bx - w / 2, r: bx + w / 2, t: by - h - 6, b: by + 2 });
    return { x: bx, y: by, moved, w, h };
  };

  const showLots = o.filter === 'all' || o.filter === 'lot';
  const showGates = o.filter === 'all' || o.filter === 'gate' || !!o.onlyGate;
  const lots = showLots
    ? (v.pins || []).filter((p) => p.kind === 'lot' && (!o.onlyGate || p.id !== o.onlyGate))
    : [];
  const gates = showGates
    ? (v.pins || []).filter((p) => p.kind === 'gate' && (!o.onlyGate || p.id === o.onlyGate))
    : [];
  const alts = (o.filter === 'all' || o.filter === 'alt')
    ? (v.alts || []).map((a, i) => ({ ...a, i, xy: pr.xy(a.lat, a.lng) }))
      .filter((a) => o.onlyAlt == null || a.i === o.onlyAlt)
      .filter((a) => {
        const m = metersFrom(core, a.lat, a.lng);
        if (Math.hypot(m.x, m.y) > 1300) return false;
        return !lots.some((p) => {
          const q = metersFrom(core, p.lat, p.lng);
          return Math.hypot(q.x - m.x, q.y - m.y) < 80;
        });
      })
    : [];

  /* 가장 가까운 핀부터 자리를 잡아 중심 쪽 핀이 우선권을 갖게 */
  const order = (arr) => arr.slice().sort((a, b) => {
    const pa = pr.xy(a.lat, a.lng), pb = pr.xy(b.lat, b.lng);
    return Math.hypot(pa.x - cpt.x, pa.y - cpt.y) - Math.hypot(pb.x - cpt.x, pb.y - cpt.y);
  });

  const gatePl = new Map(), lotPl = new Map(), altPl = new Map();
  order(gates).forEach((p) => gatePl.set(p.id, put(pr.xy(p.lat, p.lng), p.label, 9.4 / zs, 6 / zs)));
  order(lots).forEach((p) => lotPl.set(p.id, put(pr.xy(p.lat, p.lng), p.label, 10.6 / zs, 6.5 / zs)));
  order(alts).forEach((a) => altPl.set(a.i, put(a.xy, '우회', 9.2 / zs, 6 / zs)));

  /* 7. 핀 그리기: 우회(뒤) → 입구 → 주차장(앞) */
  alts.forEach((a) => {
    const g = altPl.get(a.i);
    out.push(`<circle cx="${a.xy.x.toFixed(1)}" cy="${a.xy.y.toFixed(1)}" r="${2.6 / zs}" fill="#2F6BFF"/>`);
    out.push(bubble(g.x, g.y, '우회', {
      fill: '#F4F7FF', stroke: '#2F6BFF', ink: '#23408F', size: 9.2 / zs, pad: 6 / zs, zs,
      dash: `${3.5 / zs} ${2.5 / zs}`, active: o.active === 'alt' + a.i, pin: 'alt' + a.i, cls: 'mp mpAlt',
      anchor: g.moved ? a.xy : null, aria: `우회 주차장 ${a.name}`
    }));
  });

  gates.forEach((p) => {
    const g = gatePl.get(p.id), q = pr.xy(p.lat, p.lng);
    out.push(`<circle cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="${2.8 / zs}" fill="#1D2B3A" stroke="#fff" stroke-width="${1.2 / zs}"/>`);
    out.push(bubble(g.x, g.y, p.label, {
      fill: '#1D2B3A', stroke: '#1D2B3A', ink: '#FFFFFF', size: 9.4 / zs, pad: 6 / zs, zs,
      active: o.active === p.id, pin: p.id, cls: 'mp mpGate', anchor: g.moved ? q : null, aria: p.name
    }));
  });

  lots.forEach((p) => {
    const g = lotPl.get(p.id), q = pr.xy(p.lat, p.lng);
    const ink = p.blocked ? '#8B9AA8' : statusInk(p.pct);
    out.push(`<circle cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="${3 / zs}" fill="${ink}" stroke="#fff" stroke-width="${1.4 / zs}"/>`);
    out.push(bubble(g.x, g.y, p.label, {
      fill: o.active === p.id ? '#0D1B2A' : '#FFFFFF',
      stroke: o.active === p.id ? '#0D1B2A' : ink,
      ink: o.active === p.id ? '#FFFFFF' : '#0D1B2A',
      size: (o.active === p.id ? 10.8 : 10.2) / zs, pad: 6.5 / zs, zs, dot: o.active === p.id ? null : ink,
      active: o.active === p.id, pin: p.id, cls: 'mp mpLot', anchor: g.moved ? q : null,
      aria: `${p.name} ${p.cap ? p.cap + '면' : ''}`
    }));
  });

  /* 8. 동선 STEP 배지 (1 입구 → 2 주차) */
  if (route && o.filter !== 'alt') {
    const a = (v.pins || []).find((p) => p.id === route.from);
    const b = (v.pins || []).find((p) => p.id === route.to);
    const badge = (pt, n) => `<g transform="translate(${pt.x.toFixed(1)},${pt.y.toFixed(1)})" aria-hidden="true">
      <circle r="${8.4 / zs}" fill="#0EA79A" stroke="#FFFFFF" stroke-width="${2 / zs}"/>
      <text y="${3.4 / zs}" text-anchor="middle" font-size="${9.6 / zs}" font-weight="700" fill="#FFFFFF">${n}</text>
    </g>`;
    if (a) { const q = pr.xy(a.lat, a.lng); out.push(badge({ x: q.x - 9 / zs, y: q.y + 13 / zs }, '1')); }
    if (b) { const q = pr.xy(b.lat, b.lng); out.push(badge({ x: q.x + 9 / zs, y: q.y + 13 / zs }, '2')); }
  }

  /* 9. 북쪽 화살표 (좌상단 — 확대 배지와 겹치지 않게) */
  if (!o.mini) {
    const nx2 = vx + 20 / zs, ny2 = vy + 21 / zs;
    out.push(`<g transform="translate(${nx2.toFixed(1)},${ny2.toFixed(1)})">
      <circle r="${10 / zs}" fill="#FFFFFF" opacity=".85"/>
      <path d="M0 ${-6.4 / zs} L${4 / zs} ${4 / zs} L0 ${1.8 / zs} L${-4 / zs} ${4 / zs} Z" fill="#5A6B7B"/>
      <text y="${9.4 / zs}" text-anchor="middle" font-size="${6.4 / zs}" font-weight="700" fill="#5A6B7B">N</text>
    </g>`);
  }

  return `<svg class="map" viewBox="${vx.toFixed(2)} ${vy.toFixed(2)} ${vw.toFixed(2)} ${vh.toFixed(2)}"
    data-mw="${MAPW}" data-mh="${H}" data-ww="${baseW.toFixed(2)}" data-wh="${baseH.toFixed(2)}"
    data-z="${z}" data-cx="${ccx.toFixed(2)}" data-cy="${ccy.toFixed(2)}"
    preserveAspectRatio="xMidYMid slice" role="group" aria-label="${esc(v.name)} 주차장 안내 지도">${out.join('')}</svg>`;
}
