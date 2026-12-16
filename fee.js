/* =========================================================================
   주차각 v4 · fee.js
   공개된 요금 문구("10분당 600원 · 최초 10분 무료 · 1일 최대 20,000원")를
   그대로 읽어 계산합니다. 새로운 숫자를 만들지 않고, 운영기관이 적은 문구만 씁니다.
   ========================================================================= */

const num = (s) => Number(String(s).replace(/,/g, '')) || 0;
const fmtWon = (n) => Math.round(n).toLocaleString('ko-KR') + '원';

function parseFee(text) {
  const t = String(text || '').replace(/\s+/g, ' ');
  const r = {
    free: 0, freeDeduct: false, base: null, initial: null,
    block: 10, rate: 0, hourRate: 0, cap: null, raw: t
  };
  let m;

  if ((m = t.match(/기본\s*(\d+)\s*시간\s*([\d,]+)\s*원/))) {
    r.base = { min: Number(m[1]) * 60, won: num(m[2]) };
  }
  if ((m = t.match(/최초\s*(\d+)\s*분\s*무료/))) { r.free = Number(m[1]); r.freeDeduct = true; }
  if ((m = t.match(/(\d+)\s*분\s*이내[^·+]{0,8}무료/))) { r.free = Math.max(r.free, Number(m[1])); r.freeDeduct = false; }
  if ((m = t.match(/최초\s*(\d+)\s*분\s*([\d,]+)\s*원/))) {
    r.initial = { min: Number(m[1]), won: num(m[2]) };
    r.free = 0;
    r.freeDeduct = false;
  }
  if ((m = t.match(/(\d+)\s*분\s*당\s*([\d,]+)\s*원/))) { r.block = Number(m[1]); r.rate = num(m[2]); }
  if (!r.rate && (m = t.match(/(\d+)\s*시간\s*(?:당\s*)?([\d,]+)\s*원/))) {
    r.hourRate = num(m[2]) / Number(m[1]);
  }
  if ((m = t.match(/1일\s*(?:최대|상한)\s*([\d,]+)\s*원/))) r.cap = num(m[1]);

  /* '10분 600원'처럼 '당'을 빼고 쓴 표기 보정 ('최초 30분 2,000원'은 제외) */
  if (!r.rate && !r.hourRate && !r.base) {
    const re = /(\d+)\s*분\s*([\d,]+)\s*원/g;
    let mm;
    while ((mm = re.exec(t))) {
      const before = t.slice(Math.max(0, mm.index - 4), mm.index);
      if (/최초\s*$/.test(before)) continue;
      if (/이내/.test(t.slice(mm.index + mm[0].length - 6, mm.index + mm[0].length + 2))) continue;
      r.block = Number(mm[1]); r.rate = num(mm[2]);
      break;
    }
  }
  return r;
}

function feeFor(rule, minutes) {
  if (!rule) return 0;
  const m = Math.max(0, Math.round(minutes));
  if (rule.free && m <= rule.free) return 0;
  let left = rule.freeDeduct ? Math.max(0, m - rule.free) : m;
  let total = 0;
  if (rule.base) { total += rule.base.won; left -= rule.base.min; }
  if (rule.initial) { total += rule.initial.won; left -= rule.initial.min; }
  if (left > 0) {
    if (rule.rate) {
      /* 기본요금 구간을 넘긴 시간만 초과 요율로 */
      total += Math.ceil(left / rule.block) * rule.rate;
    } else if (rule.hourRate) {
      total += Math.ceil(left / 60) * rule.hourRate;
    }
  }
  if (rule.cap != null) total = Math.min(total, rule.cap);
  return Math.round(total);
}

/* 요금 문구에서 '1일 최대' 문구만 뽑아 보여줄 때 */
function capText(text) {
  const m = String(text || '').match(/1일\s*(?:최대|상한)\s*([\d,]+)\s*원/);
  return m ? `1일 최대 ${num(m[1]).toLocaleString('ko-KR')}원` : '';
}
