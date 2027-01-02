/* =========================================================================
   주차각 v6.3 · kakaomap.js
   카카오맵(JavaScript SDK) 타일 위에 우리 동선·핀을 얹는 지도 위젯.

   · 지도 타일·도로·건물·지하철역은 카카오맵이 실제 데이터로 그립니다.
   · 그 위에 카카오 CustomOverlay(HTML)로 핀·추천 배지(①②③)를, Polyline으로
     진입 동선(청록 실선)과 도보 동선(파란 점선)을 얹습니다.
   · SDK는 appkey + 등록 도메인에서만 동작합니다. 로드 실패(미니앱처럼 외부
     호스트가 막힌 환경·도메인 미등록·네트워크 실패)면 기존 SVG 지도로
     자동 폴백합니다 — 화면은 항상 지도가 보입니다.
   · 폴백 SVG는 카카오 타일이 실제로 그려지기 전까지 아래에 깔아 두었다가,
     타일이 뜨면 감춥니다(빈 화면이 보이는 순간이 없습니다).
   ========================================================================= */

var KAKAO_JS_KEY = '400ba1935df48df2ca6c549ab3ffba0e';

var KM = (function () {
  'use strict';

  var SDK_URL = 'https://dapi.kakao.com/v2/maps/sdk.js?appkey=' + KAKAO_JS_KEY + '&autoload=false';
  var sdkState = 'idle';            /* idle | loading | ready | off */
  var waiters = [];
  var seq = 0;
  var pending = {};                 /* widget id -> {v,o} */
  var lives = new Map();            /* element -> instance */
  var LOAD_TIMEOUT = 4000;

  /* ------------------------------------------------------------ 유틸 */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function num(v, d) { var n = Number(v); return isFinite(n) ? n : d; }
  function metersFromSelf(lat, lng, dLatM, dLngM) {
    return { lat: lat + dLatM / 110540, lng: lng + dLngM / (111320 * Math.cos(lat * Math.PI / 180)) };
  }
  function statusInk(pct) {
    if (pct == null) return '#16C47F';
    return pct >= 90 ? '#FF4D4F' : pct >= 70 ? '#FFB020' : '#16C47F';
  }

  /* --------------------------------------------------------- SDK 로드 */
  function ensureSdk(cb) {
    if (sdkState === 'ready' || sdkState === 'off') { cb(); return; }
    waiters.push(cb);
    if (sdkState === 'loading') return;
    sdkState = 'loading';

    var done = false;
    function flush(state) {
      if (done) return;
      done = true;
      sdkState = state;
      var q = waiters; waiters = [];
      for (var i = 0; i < q.length; i++) { try { q[i](); } catch (e) { /* noop */ } }
    }
    function fail() { flush('off'); }

    try {
      var s = document.createElement('script');
      s.src = SDK_URL;
      s.async = true;
      s.onload = function () {
        if (!window.kakao || !window.kakao.maps) { fail(); return; }
        try {
          window.kakao.maps.load(function () {
            if (!window.kakao || !window.kakao.maps) { fail(); return; }
            flush('ready');
          });
        } catch (e) { fail(); }
      };
      s.onerror = fail;
      (document.head || document.documentElement).appendChild(s);
    } catch (e) { fail(); return; }
    setTimeout(function () { if (sdkState !== 'ready') fail(); }, LOAD_TIMEOUT);
  }

  /* ------------------------------------------------------- 위젯 만들기 */
  function html(v, o) {
    var id = 'km' + (++seq);
    var opts = o || {};
    pending[id] = { v: v, o: opts };
    var fallback = '';
    try { fallback = mapSVG(v, opts); } catch (e) { fallback = ''; }
    return '<div class="kmap" id="' + id + '" data-kmap="' + id + '">'
      + '<div class="kmapCanvas"></div>'
      + '<div class="kmapSvg" aria-hidden="true">' + fallback + '</div>'
      + '</div>';
  }

  function sweep() {
    lives.forEach(function (inst, el) {
      if (!el.isConnected) { destroy(inst); lives.delete(el); }
    });
  }

  function mountAll(root) {
    sweep();
    var scope = root || document;
    var els = scope.querySelectorAll ? scope.querySelectorAll('[data-kmap]') : [];
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      if (lives.has(el) || el.dataset.kmmount === '1') continue;
      mountOne(el);
    }
  }

  function mountOne(el) {
    var cfg = pending[el.dataset.kmap];
    if (!cfg) return;
    el.dataset.kmmount = '1';
    if (sdkState === 'off') { fallbackTo(el, cfg); return; }
    if (sdkState === 'ready') { build(el, cfg); return; }
    ensureSdk(function () {
      if (!el.isConnected) { el.dataset.kmmount = ''; return; }
      if (sdkState !== 'ready') { fallbackTo(el, cfg); return; }
      build(el, cfg);
    });
  }

  /* SDK를 못 쓰는 환경: 위젯 자리를 기존 SVG 지도로 바꿔 끼웁니다 */
  function fallbackTo(el, cfg) {
    try {
      var tmp = document.createElement('div');
      tmp.innerHTML = mapSVG(cfg.v, cfg.o);
      var svg = tmp.firstElementChild;
      if (svg) el.parentNode.replaceChild(svg, el);
      else el.remove();
      delete pending[el.dataset.kmap];
    } catch (e) { /* noop */ }
  }

  function destroy(inst) {
    try { inst.overlays.forEach(function (c) { c.setMap(null); }); } catch (e) { /* noop */ }
    try { inst.shapes.forEach(function (s) { s.setMap(null); }); } catch (e) { /* noop */ }
    inst.overlays = []; inst.shapes = [];
    lives.delete(inst.el);
  }

  /* ------------------------------------------------------------ 그리기 */
  function build(el, cfg) {
    var v = cfg.v, o = cfg.o;
    var canvas = el.querySelector('.kmapCanvas');
    if (!canvas || !window.kakao || !kakao.maps) { fallbackTo(el, cfg); return; }
    var mini = !!o.mini;
    var center = new kakao.maps.LatLng(v.core.lat, v.core.lng);

    var map;
    try {
      map = new kakao.maps.Map(canvas, {
        center: center,
        level: mini ? 5 : 4,
        /* 미리보기(홈·상세 300px)에서도 한 손가락으로 끌어 이동할 수 있게 항상 켭니다.
           (v6.4.4 까지는 mini 에서 draggable:false 라 두 손가락 확대만 되고 끌기가 먹혔습니다) */
        draggable: true,
        scrollwheel: !mini,
        disableDoubleClickZoom: mini,
        keyboardShortcuts: !mini
      });
    } catch (e) { fallbackTo(el, cfg); return; }

    var inst = {
      el: el, map: map, v: v, o: o, stage: !!o.safeTop || !!o.safeBottom,
      overlays: [], shapes: [], pills: [], chips: [], level0: map.getLevel(), sig: sigOf(v, o),
      w0: el.clientWidth, h0: el.clientHeight, tiles: false
    };
    lives.set(el, inst);

    draw(inst);
    fit(inst);
    layout(inst);

    /* 타일이 실제로 그려졌는지 확인 — 폴백 SVG를 언제 걷을지 결정합니다 */
    function live() {
      if (inst.tiles) return;
      inst.tiles = true;
      el.dataset.live = '1';
    }
    try {
      kakao.maps.event.addListener(map, 'tilesloaded', live);
    } catch (e) { /* noop */ }
    /* 타일 이미지가 보이는 즉시 SVG 폴백을 걷습니다(깜빡임 방지).
       tilesloaded 이벤트를 놓치는 경우(캐시 타일)에도 이 검사가 잡습니다. */
    var tries = 0;
    var poll = setInterval(function () {
      tries++;
      if (!el.isConnected || inst.tiles) { clearInterval(poll); return; }
      if (canvas.querySelectorAll('img').length) { live(); clearInterval(poll); return; }
      if (tries > 60) clearInterval(poll);
    }, 100);
    setTimeout(function () {
      if (!el.isConnected) return;
      collapse(inst);
      syncPct(inst);
      layout(inst);
    }, 1200);
    try {
      kakao.maps.event.addListener(map, 'idle', function () {
        collapse(inst);
        syncPct(inst);
        layout(inst);
      });
    } catch (e) { /* noop */ }
  }

  function sigOf(v, o) {
    return [v.id, o.filter || 'all', o.onlyAlt == null ? '' : o.onlyAlt,
      o.walkTo ? ('w' + (o.walkTo.lat || '') + ',' + (o.walkTo.lng || '')) : '',
      o.mini ? 'm' : '', o.safeTop || 0, o.safeBottom || 0].join('|');
  }

  function clear(inst) {
    inst.overlays.forEach(function (c) { try { c.setMap(null); } catch (e) { /* noop */ } });
    inst.shapes.forEach(function (s) { try { s.setMap(null); } catch (e) { /* noop */ } });
    inst.overlays = []; inst.shapes = []; inst.pills = []; inst.chips = [];
  }

  function addOverlay(inst, lat, lng, contentEl, opt) {
    var cfg = {
      position: new kakao.maps.LatLng(lat, lng),
      content: contentEl,
      xAnchor: 0.5,
      yAnchor: 0.5,
      zIndex: 3
    };
    if (opt) for (var k in opt) cfg[k] = opt[k];
    var ov = new kakao.maps.CustomOverlay(cfg);
    ov.setMap(inst.map);
    inst.overlays.push(ov);
    return ov;
  }

  function el(html) {
    var d = document.createElement('div');
    d.className = 'kov';
    d.innerHTML = html;
    return d.firstElementChild;
  }

  function addShape(inst, shape) {
    shape.setMap(inst.map);
    inst.shapes.push(shape);
    return shape;
  }

  function draw(inst) {
    var v = inst.v, o = inst.o;
    var core = v.core;
    var map = inst.map;
    var showRoute = (o.filter || 'all') !== 'alt';
    var showLots = !o.filter || o.filter === 'all' || o.filter === 'lot';
    var showGates = !o.filter || o.filter === 'all' || o.filter === 'gate';
    var showAlts = !o.filter || o.filter === 'all' || o.filter === 'alt';
    var route = v.route || {};
    var recGate = (v.pins || []).filter(function (p) { return p.id === route.from; })[0] || null;
    var recLot = (v.pins || []).filter(function (p) { return p.id === route.to; })[0] || null;
    var active = o.active || null;

    /* 1. 거점 본체 — 실제 크기(m) 그대로 사각형 */
    var dLat = (num(core.h, 34) / 2) / 110540;
    var dLng = (num(core.w, 56) / 2) / (111320 * Math.cos(core.lat * Math.PI / 180));
    var bounds = new kakao.maps.LatLngBounds(
      new kakao.maps.LatLng(core.lat - dLat, core.lng - dLng),
      new kakao.maps.LatLng(core.lat + dLat, core.lng + dLng)
    );
    addShape(inst, new kakao.maps.Rectangle({
      bounds: bounds,
      fillColor: '#0DA79A', fillOpacity: 0.18,
      strokeColor: '#0B8C82', strokeWeight: 1.6, strokeOpacity: 0.9, strokeStyle: 'dashed'
    }));

    /* 2. 진입 동선(입구 → 추천 주차장) + 도보 동선(주차장 → 거점) */
    var walkFrom = o.walkTo || (showRoute ? recLot : null);
    if (showRoute && recGate && recLot) {
      var path = [new kakao.maps.LatLng(recGate.lat, recGate.lng), new kakao.maps.LatLng(recLot.lat, recLot.lng)];
      addShape(inst, new kakao.maps.Polyline({
        path: path, strokeWeight: 12, strokeColor: '#FFFFFF', strokeOpacity: 0.92, strokeStyle: 'solid'
      }));
      addShape(inst, new kakao.maps.Polyline({
        path: path, strokeWeight: 6, strokeColor: '#079B8E', strokeOpacity: 0.95,
        strokeStyle: 'solid', endArrow: true
      }));
    }
    if (walkFrom && (showRoute || o.filter === 'alt' || o.onlyAlt != null)) {
      var wpath = [new kakao.maps.LatLng(walkFrom.lat, walkFrom.lng), new kakao.maps.LatLng(core.lat, core.lng)];
      addShape(inst, new kakao.maps.Polyline({
        path: wpath, strokeWeight: 4, strokeColor: '#2F6BFF', strokeOpacity: 0.9,
        strokeStyle: 'dashed', endArrow: true
      }));
    }

    /* 3. 목적지 이름표 — ③ 배지가 없을 때만(미니 지도·우회 필터) */
    if (o.mini || !showRoute) {
      var destLabel = el('<div class="kdest"><span>' + esc(core.label) + '</span></div>');
      addOverlay(inst, core.lat - dLat * 0.62, core.lng, destLabel, { zIndex: 2 });
    }

    /* 4. 진입 입구 / 추천 주차장 — 추천 배지(①②) */
    if (showRoute && recLot) {
      addPill(inst, recLot, '2', '추천 주차', '#079B8E', active === recLot.id, o);
    }
    if (showRoute && recGate) {
      addPill(inst, recGate, '1', '진입 입구', '#1B4A6B', active === recGate.id, o);
    }
    if (showRoute && !o.mini) {
      var walkTxt = walkWord(v);
      var p3 = el('<div class="mp kb s3' + (active === 'dest' ? ' on' : '') + '"><span class="pill">'
        + '<i class="n">3</i><b>' + esc(walkTxt) + '</b><em>' + esc(core.label) + '</em></span>'
        + '<i class="tip"></i></div>');
      addOverlay(inst, core.lat + dLat * 0.5, core.lng, p3, { xAnchor: 0, yAnchor: 0, zIndex: 4 });
      inst.pills.push({ node: p3, latlng: new kakao.maps.LatLng(core.lat + dLat * 0.5, core.lng), kind: 'dest' });
    }

    /* 5. 보조 핀 — 주차장(여유 초록·혼잡 노랑·만차 빨강) · 입구(회색) · 우회(파랑) */
    var chips = [];
    (v.pins || []).forEach(function (p) {
      var isRecPin = showRoute && (p === recGate || p === recLot);
      if (isRecPin) return;
      var kindOk = p.kind === 'lot' ? showLots : showGates;
      if (!kindOk) return;
      var ink = p.kind === 'gate' ? '#6B7A88' : (p.blocked ? '#8B9AA8' : statusInk(p.pct));
      chips.push({
        lat: p.lat, lng: p.lng, pin: p.id, label: p.label, ink: ink,
        rank: p.kind === 'lot' ? 2 : 1,
        aria: p.kind === 'gate' ? p.name : p.name + (p.cap ? ' · 총 ' + p.cap + '대' : ''),
        cls: 'kbA'
      });
    });
    if (showAlts && !o.mini) {
      (v.alts || []).forEach(function (a, i) {
        if (o.onlyAlt != null && o.onlyAlt !== i) return;
        var m = meters(a);
        if (Math.hypot(m.x, m.y) > 1300) return;
        var near = (v.pins || []).some(function (p) {
          if (p.kind !== 'lot') return false;
          var q = meters(p);
          return Math.hypot(q.x - m.x, q.y - m.y) < 80;
        });
        if (near) return;
        chips.push({
          lat: a.lat, lng: a.lng, pin: 'alt' + i, label: '우회', ink: '#2F6BFF',
          rank: 0, aria: '우회 주차장 ' + a.name, cls: 'kbAlt'
        });
      });
    }
    /* 중요도 순서로 그려 z-index가 자연스럽게 쌓이게 */
    chips.sort(function (a, b) { return b.rank - a.rank; });
    chips.forEach(function (c) {
      if (o.onlyAlt != null && c.cls !== 'kbAlt') return;
      var node = el('<div class="mp kpn ' + c.cls + (active === c.pin ? ' on' : '') + '" data-pin="' + esc(c.pin) + '"'
        + ' tabindex="0" role="button" aria-label="' + esc(c.aria) + '">'
        + '<i class="d" style="background:' + c.ink + '"></i>'
        + '<span class="t">' + esc(c.label) + '</span></div>');
      addOverlay(inst, c.lat, c.lng, node, { zIndex: 3 + c.rank });
      inst.chips.push({ node: node, latlng: new kakao.maps.LatLng(c.lat, c.lng) });
    });

    function meters(x) {
      var kx = 111320 * Math.cos(core.lat * Math.PI / 180);
      return { x: (x.lng - core.lng) * kx, y: (x.lat - core.lat) * 110540 };
    }
  }

  function walkWord(v) {
    var s = (((v.steps || [])[2] || {}).s) || '';
    var m = String(s).match(/도보\s*\d+\s*분/);
    if (m) return m[0].replace(/\s+/g, ' ');
    return String(s).split('(')[0].trim().slice(0, 10) || '도보';
  }

  /* 추천 배지(①②) — 핀 머리에 번호 + 이름 + 역할 */
  function addPill(inst, pin, n, sub, color, on, o) {
    var cls = 'kb s' + n + (on ? ' on' : '');
    var node = el('<div class="mp ' + cls + '" data-pin="' + esc(pin.id) + '" tabindex="0" role="button"'
      + ' aria-label="' + esc(pin.name + ' ' + sub) + '">'
      + '<span class="pill"><i class="n">' + n + '</i><b>' + esc(pin.label) + '</b><em>' + esc(sub) + '</em></span>'
      + '<i class="tip"></i></div>');
    node.style.setProperty('--c', color);
    addOverlay(inst, pin.lat, pin.lng, node, { xAnchor: 0, yAnchor: 0, zIndex: 5 });
    inst.pills.push({ node: node, latlng: new kakao.maps.LatLng(pin.lat, pin.lng), kind: 'pin' });
  }

  /* ------------------------------------- 추천 배지(①②③) 겹침 정리
     배지는 핀 위에 고정 폭으로 떠 있어서, 핀이 가까운 거점(잠실·고척·여의도 등)에서는
     화면에서 서로 겹칩니다. 그래서 지도 좌표를 화면 픽셀로 바꿔 놓고,
     겹치지 않는 자리(위→옆→아래)를 골라 translate 로 밀어냅니다. */
  function layout(inst) {
    if (!inst || !inst.pills || !inst.pills.length || inst.o.mini) return;
    var proj;
    try { proj = inst.map.getProjection(); } catch (e) { return; }
    if (!proj || !proj.containerPointFromCoords) return;
    var W = inst.el.clientWidth || 360, H = inst.el.clientHeight || 600;
    var topSafe = num(inst.o.safeTop, 0) + 4;
    var placed = [];
    inst.pills.forEach(function (it) {
      var node = it.node;
      if (!node || !node.isConnected) return;
      var w = node.offsetWidth || 110, h = node.offsetHeight || 34;
      var p = proj.containerPointFromCoords(it.latlng);
      var cands = it.kind === 'dest'
        ? [[0, 0], [10, -h / 2], [-w - 10, -h / 2], [0, 10], [-w, 10], [10, 12], [0, -h - 8], [10, -h - 8]]
        : [[-w / 2, -h - 12], [10, -h / 2], [-w - 10, -h / 2], [-w / 2, 14],
           [-w / 2, -h - 34], [12, -h - 26], [-w - 12, -h - 26], [-w / 2, 34]];
      var best = cands[0], bestScore = Infinity;
      for (var i = 0; i < cands.length; i++) {
        var dx = cands[i][0], dy = cands[i][1];
        var r = { l: p.x + dx, t: p.y + dy, r: p.x + dx + w, b: p.y + dy + h };
        var over = 0, out = 0;
        for (var j = 0; j < placed.length; j++) {
          var q = placed[j];
          var ix = Math.min(r.r, q.r) - Math.max(r.l, q.l) + 4;
          var iy = Math.min(r.b, q.b) - Math.max(r.t, q.t) + 4;
          if (ix > 0 && iy > 0) over += ix * iy;
        }
        if (r.l < 6) out += (6 - r.l);
        if (r.r > W - 6) out += (r.r - W + 6);
        if (r.t < topSafe) out += (topSafe - r.t) * 3;
        if (r.b > H - 8) out += (r.b - H + 8) * 3;
        /* 확대·축소 버튼과 범례 자리에는 앉히지 않습니다(v6.5.1) */
        if (!(r.r < W - 56 || r.b < H - 150 || r.t > H - 8)) out += 600;
        if (!(r.b < H - 34)) out += 600;
        var score = over * 4 + out;
        if (score < bestScore) { bestScore = score; best = cands[i]; }
        if (score === 0) break;
      }
      /* 후보가 모두 화면 밖이라도 잘려 보이지 않도록 보이는 자리로 누릅니다.
         우측 끝에 붙은 주차장이 낼던 '우회' 라벨 잘림이 이 경우였습니다. */
      var dx = best[0], dy = best[1];
      var minL = 6, maxR = W - 6, minT = topSafe, maxB = H - 8;
      var left = p.x + dx, top = p.y + dy;
      if (left + w > maxR) left = maxR - w;
      if (left < minL) left = minL;
      if (top < minT) top = minT;
      if (top + h > maxB) top = Math.max(minT, maxB - h);
      dx = left - p.x; dy = top - p.y;
      node.style.transform = 'translate(' + Math.round(dx) + 'px,' + Math.round(dy) + 'px)';
      node.classList.toggle('side', best[1] !== -h - 12 && it.kind !== 'dest');
      placed.push({ l: left, t: top, r: left + w, b: top + h });
    });

    /* 보조 핀(작은 점 + 이름표)도 화면 밖으로 잘리지 않게 — v6.5.1.
       잠실·전체 필터에서 우측 끝 '우회' 점이 경계를 7px 넘던 문제. */
    (inst.chips || []).forEach(function (c) {
      var node = c.node;
      if (!node || !node.isConnected) return;
      node.style.visibility = '';
      var w = node.offsetWidth || 15, h = node.offsetHeight || 15;
      var p = proj.containerPointFromCoords(c.latlng);
      /* 화면 밖으로 완전히 나간 점은 숨기고(지도를 옮기면 다시 나옴), 걸친 점은 안으로 누릅니다 */
      if (p.x < -8 || p.x > W + 8 || p.y < -8 || p.y > H + 8) { node.style.visibility = 'hidden'; return; }
      var left = p.x - w / 2, top = p.y - h / 2;
      var nl = Math.min(Math.max(left, 6), W - 6 - w);
      var nt = Math.min(Math.max(top, topSafe), H - 10 - h);
      var dx2 = Math.round(nl - left), dy2 = Math.round(nt - top);
      node.style.transform = (dx2 || dy2) ? 'translate(' + dx2 + 'px,' + dy2 + 'px)' : '';
      /* 이름표가 오른쪽으로 넘치면 핀 왼쪽으로 뒤집습니다 */
      var t = node.querySelector('.t');
      var lw = t ? t.offsetWidth : 0;
      if (lw && nl + 19 + lw > W - 6 && nl - 19 - lw > 6) node.classList.add('flip');
    });
  }

  /* ------------------------------------------------ 화면 맞춤(핏)·줌 */
  function pointsFor(inst) {
    var v = inst.v, o = inst.o;
    var pts = [];
    var route = v.route || {};
    var showRoute = (o.filter || 'all') !== 'alt';
    if (o.mini) {
      (v.pins || []).forEach(function (p) { pts.push([p.lat, p.lng]); });
      pts.push([v.core.lat, v.core.lng]);
      return pts;
    }
    if (o.filter === 'alt' || o.onlyAlt != null) {
      (v.alts || []).forEach(function (a, i) {
        if (o.onlyAlt != null && o.onlyAlt !== i) return;
        var kx = 111320 * Math.cos(v.core.lat * Math.PI / 180);
        var dx = (a.lng - v.core.lng) * kx, dy = (a.lat - v.core.lat) * 110540;
        if (Math.hypot(dx, dy) > 1400) return;
        pts.push([a.lat, a.lng]);
      });
      pts.push([v.core.lat, v.core.lng]);
    } else if (showRoute) {
      var g = (v.pins || []).filter(function (p) { return p.id === route.from; })[0];
      var l = (v.pins || []).filter(function (p) { return p.id === route.to; })[0];
      if (g) pts.push([g.lat, g.lng]);
      if (l) pts.push([l.lat, l.lng]);
      pts.push([v.core.lat, v.core.lng]);
    }
    if (!pts.length) pts.push([v.core.lat, v.core.lng]);
    return pts;
  }

  function fit(inst, ptsOverride) {
    var map = inst.map, elm = inst.el, o = inst.o;
    var pts = ptsOverride && ptsOverride.length ? ptsOverride : pointsFor(inst);
    var lats = pts.map(function (p) { return p[0]; });
    var lngs = pts.map(function (p) { return p[1]; });
    var minLat = Math.min.apply(null, lats), maxLat = Math.max.apply(null, lats);
    var minLng = Math.min.apply(null, lngs), maxLng = Math.max.apply(null, lngs);

    var W = elm.clientWidth || 360, H = elm.clientHeight || 420;
    var top = o.mini ? 42 : num(o.safeTop, 0) + 14;
    var bottom = o.mini ? 22 : num(o.safeBottom, 0) + 18;
    var sideL = o.mini ? 56 : 20;
    var sideR = o.mini ? 56 : 56;        /* 오른쪽 확대·축소 버튼 자리 */
    var availW = Math.max(60, W - sideL - sideR);
    var availH = Math.max(60, H - top - bottom);

    var lat0 = (minLat + maxLat) / 2, lng0 = (minLng + maxLng) / 2;
    var kx = 111320 * Math.cos(lat0 * Math.PI / 180);
    /* 너무 가까운 동선에서 과확대되지 않게 최소 표시 범위를 둡니다(약 300m) */
    var spanLat = Math.max(300 / 110540, maxLat - minLat);
    var spanLng = Math.max(300 / kx, maxLng - minLng);

    /* 상단 오버레이·하단 카드가 가리는 픽셀만큼 지리 범위를 여유로 두고,
       카카오 setBounds 가 배율·중심을 한 번에 잡게 합니다. */
    var padLatT = spanLat * top / availH, padLatB = spanLat * bottom / availH;
    var padLngL = spanLng * sideL / availW, padLngR = spanLng * sideR / availW;
    var b = new kakao.maps.LatLngBounds(
      new kakao.maps.LatLng(lat0 - spanLat / 2 - padLatB, lng0 - spanLng / 2 - padLngL),
      new kakao.maps.LatLng(lat0 + spanLat / 2 + padLatT, lng0 + spanLng / 2 + padLngR)
    );
    map.setBounds(b);
    if (!o.mini && map.getLevel() < 3) map.setLevel(3);
    inst.level0 = map.getLevel();
    syncPct(inst);
  }

  function syncPct(inst) {
    var badge = document.getElementById('zoomPct');
    if (!badge || !inst.stage) return;
    var lv = inst.map.getLevel(), base = inst.level0 || lv;
    var pct = Math.round(Math.pow(1.75, base - lv) * 100);
    if (!isFinite(pct) || pct <= 0) pct = 100;
    badge.textContent = pct + '%';
  }

  function instOf(el) {
    if (!el) return null;
    if (lives.has(el)) return lives.get(el);
    var node = el.querySelector ? el.querySelector('[data-kmap]') : null;
    return node && lives.has(node) ? lives.get(node) : null;
  }

  function current(el) {
    if (el) return instOf(el);
    var st = document.getElementById('mapStage');
    return st ? instOf(st) : null;
  }

  function zoom(kind, el) {
    var inst = current(el);
    if (!inst) return false;
    var lv = inst.map.getLevel();
    if (kind === 'in') inst.map.setLevel(Math.max(1, lv - 1));
    else if (kind === 'out') inst.map.setLevel(Math.min(13, lv + 1));
    else if (kind === 'all') {
      var pts = [];
      (inst.v.pins || []).forEach(function (p) { pts.push([p.lat, p.lng]); });
      (inst.v.alts || []).forEach(function (a) { pts.push([a.lat, a.lng]); });
      pts.push([inst.v.core.lat, inst.v.core.lng]);
      fit(inst, pts);
    } else { fit(inst); return true; }
    syncPct(inst);
    return true;
  }

  /* 선택한 핀이 하단 카드에 가리지 않게 살짝 올려 줍니다 */
  function focusPin(el, pinId) {
    var inst = current(el);
    if (!inst || !pinId) return;
    var v = inst.v, o = inst.o;
    var latlng = null;
    (v.pins || []).forEach(function (p) { if (p.id === pinId) latlng = [p.lat, p.lng]; });
    if (!latlng && String(pinId).indexOf('alt') === 0) {
      var a = (v.alts || [])[Number(String(pinId).slice(3))];
      if (a) latlng = [a.lat, a.lng];
    }
    if (!latlng) return;
    try {
      var pt = inst.map.getProjection().containerPointFromCoords(new kakao.maps.LatLng(latlng[0], latlng[1]));
      var H = inst.el.clientHeight, bottom = num(o.safeBottom, 0) + 30, top = num(o.safeTop, 0) + 30;
      if (pt.y > H - bottom || pt.y < top) {
        var dy = Math.round(pt.y - (top + (H - top - bottom) / 2));
        inst.map.panBy(0, dy);
      }
    } catch (e) { /* noop */ }
  }

  /* v6.6.39 — 우회 모달 '지도에서 보기': 그 핀을 상단 컨트롤·하단 카드 사이 가운데로 옮깁니다.
     SVG 폴백의 mapPinView 와 같은 역할(카카오맵은 setCenter/panBy 로 움직입니다).
     opt.level 이 있으면 그 배율로, 없으면 기본 뷰보다 한 단계 당깁니다(최소 2). */
  function centerPin(el, pinId, opt) {
    var inst = current(el);
    if (!inst || !pinId) return false;
    var ll = null;
    (inst.v.pins || []).forEach(function (p) { if (p.id === pinId) ll = [p.lat, p.lng]; });
    if (!ll && String(pinId).indexOf('alt') === 0) {
      var a = (inst.v.alts || [])[Number(String(pinId).slice(3))];
      if (a) ll = [a.lat, a.lng];
    }
    if (!ll) return false;
    try {
      var o2 = opt || {};
      var H = inst.el.clientHeight || 844, W = inst.el.clientWidth || 390;
      var top = num(inst.o.safeTop, 0), bottom = num(inst.o.safeBottom, 0);
      var lv = inst.map.getLevel();
      if (o2.level != null) inst.map.setLevel(o2.level);
      else inst.map.setLevel(Math.max(2, (inst.level0 || lv) - 1));
      inst.map.setCenter(new kakao.maps.LatLng(ll[0], ll[1]));
      /* 핀이 컨테이너 가운데(H/2)에 왔으니 목표 높이(top~H-bottom 사이 가운데)까지 수직으로 옮깁니다 */
      var targetY = top + Math.max(60, H - top - bottom) / 2;
      var dy = Math.round(H / 2 - targetY);
      if (Math.abs(dy) > 2) inst.map.panBy(0, dy);
      return true;
    } catch (e) { return false; }
  }

  /* --------------------------------------------- 겹침 정리(라벨 접기) */
  function collapse(inst) {
    if (inst.o.mini) return;
    var elm = inst.el;
    var box = elm.getBoundingClientRect();
    var zc = document.querySelector('.mapPage .zoomCtl');
    var zrect = zc ? zc.getBoundingClientRect() : null;

    /* 추천 배지가 오른쪽 확대 버튼·화면 끝에 걸리면 핀 왼쪽으로 뒤집습니다 */
    elm.querySelectorAll('.kb').forEach(function (b) {
      b.classList.remove('flip');
      var r = b.getBoundingClientRect();
      if (!r.width) return;
      var hitsZoom = zrect ? overlap(r, zrect) : false;
      if ((hitsZoom || r.right > box.right - 6) && r.left > box.left + 40) b.classList.add('flip');
    });

    var rects = [];
    var blockers = [];
    var ui = [document.querySelector('.mapPage .mapTop'), document.querySelector('.mapPage .pinCard')];
    ui.forEach(function (u) {
      if (!u) return;
      var r = u.getBoundingClientRect();
      if (r.height > 4) blockers.push(r);
    });
    if (zrect) blockers.push(zrect);

    /* 추천 배지는 항상 1순위 — 자리를 먼저 차지합니다 */
    elm.querySelectorAll('.kb').forEach(function (b) {
      var r = b.getBoundingClientRect();
      if (r.width > 2) rects.push(r);
    });
    var chips = Array.prototype.slice.call(elm.querySelectorAll('.kpn'));
    chips.forEach(function (c) {
      var t = c.querySelector('.t');
      if (t) t.style.visibility = '';
      c.classList.remove('flip');
    });
    chips.forEach(function (c) {
      var t = c.querySelector('.t');
      if (!t) return;
      var r = t.getBoundingClientRect();
      if (!r.width) return;
      if (r.right > box.right - 4) { c.classList.add('flip'); r = t.getBoundingClientRect(); }
      var hit = rects.some(function (q) { return overlap(q, r); })
        || blockers.some(function (q) { return overlap(q, r); })
        || r.left < box.left + 2;
      if (hit) { t.style.visibility = 'hidden'; return; }
      rects.push(r);
    });
  }

  function overlap(a, b) {
    return !(a.right + 2 <= b.left || a.left - 2 >= b.right || a.bottom + 2 <= b.top || a.top - 2 >= b.bottom);
  }

  /* -------------------------------------------------------- 갱신·정리 */
  function update(el, v, o) {
    var inst = instOf(el);
    if (!inst) {
      var node0 = el && el.querySelector ? el.querySelector('[data-kmap]') : null;
      var pend = node0 ? pending[node0.dataset.kmap] : null;
      if (pend) { pend.v = v; pend.o = o; }
      return false;
    }
    var sig = sigOf(v, o);
    inst.v = v; inst.o = o;
    if (sig !== inst.sig) {
      inst.sig = sig;
      clear(inst);
      draw(inst);
      fit(inst);
      layout(inst);
    } else if (inst.el.clientWidth !== inst.w0 || inst.el.clientHeight !== inst.h0) {
      inst.w0 = inst.el.clientWidth; inst.h0 = inst.el.clientHeight;
      try { inst.map.relayout(); } catch (e) { /* noop */ }
      fit(inst);
      layout(inst);
    } else {
      /* 선택 핀만 바뀐 경우 — 클래스만 갈아 끼웁니다.
         v6.6.39: 카카오 SDK 가 화면 밖 오버레이 DOM 을 잠시 떼어 두기도 해서, inst.chips·inst.pills
         노드 참조에도 같은 클래스를 걸어 둡니다(다시 붙을 때도 'on' 유지). */
      var act = o.active || null;
      inst.el.querySelectorAll('[data-pin]').forEach(function (n) {
        n.classList.toggle('on', !!act && n.dataset.pin === act);
      });
      (inst.chips || []).concat(inst.pills || []).forEach(function (c) {
        var n = c && c.node;
        if (n && n.dataset && n.dataset.pin) n.classList.toggle('on', !!act && n.dataset.pin === act);
      });
    }
    collapse(inst);
    layout(inst);
    return true;
  }

  function live(el) { return !!current(el); }
  function available() { return sdkState !== 'off'; }

  function debug() {
    var out = [];
    lives.forEach(function (inst, el) {
      out.push({
        id: el.id, connected: el.isConnected, sig: inst.sig, live: !!inst.tiles,
        ov: inst.overlays.length, chips: el.querySelectorAll('.kpn').length,
        level: inst.map.getLevel(), size: [el.clientWidth, el.clientHeight],
        center: (function (c) { return [+c.getLat().toFixed(5), +c.getLng().toFixed(5)]; })(inst.map.getCenter()),
        bboxPt: (function () {
          try { return inst.map.getProjection().containerPointFromCoords(new kakao.maps.LatLng(inst.v.core.lat, inst.v.core.lng)); } catch (e) { return null; }
        })()
      });
    });
    return out;
  }

  return {
    html: html,
    mountAll: mountAll,
    debug: debug,
    update: update,
    zoom: zoom,
    focusPin: focusPin,
    centerPin: centerPin,
    live: live,
    available: available,
    collapse: collapse
  };
})();

/* app.js 는 이 함수 하나만 부르면 됩니다 — 카카오맵이 안 되는 환경에서는 SVG 지도 */
function mapWidget(v, o) {
  if (KM.available()) return KM.html(v, o);
  return mapSVG(v, o);
}
