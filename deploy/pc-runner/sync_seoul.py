#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""주차각 — 서울 열린데이터광장 실시간 주차대수 → davidok7/juchagak/data/seoul_parking_live.json

노트북(고현석북프로360)의 Windows 작업 스케줄러 `JuchagakSeoulSync` 가 5분마다 실행한다.
(설치 위치: C:\\pickle-pc-runner\\work\\sync_seoul.py — 이 파일과 같은 내용)

동작
  1) C:\\pickle-pc-runner\\work\\seoul_key.txt 첫 줄을 읽는다(앞뒤 공백·줄바꿈·BOM·따옴표 제거).
     비어 있거나 20자 미만이면 **아무 일도 하지 않고 조용히 exit 0** (오류 아님, 키 입력 대기).
     키 값은 표준출력·로그·파일에 절대 남기지 않는다. 오류문에서도 지운다.
  2) http://openapi.seoul.go.kr:8088/{key}/json/GetParkingInfo/1/1000/ 호출(20초 × 최대 3회).
     RESULT.CODE == INFO-000 일 때만 축약 JSON 으로 정리한다.
     다른 코드·통신 실패면 기존 파일을 건드리지 않는다(마지막 정상값 유지).
  3) C:\\pickle-pc-runner\\work\\juchagak(없으면 clone) 의 data/seoul_parking_live.json 에 덮어쓰고
     내용이 바뀌었을 때만 git commit & push (origin main).
     5분마다 값이 바뀌므로 보통 매 실행 커밋된다. 실패 시 다음 실행이 알아서 다시 시도한다.

필드 매핑(서울 API → 축약 JSON row)
  PKLT_CD → code            PKLT_NM → name         ADDR → addr
  PRK_TYPE_NM → type        TPKCT → total          NOW_PRK_VHCL_CNT → occupied
  total - occupied → free   round(occupied/total*100) → pct
  NOW_PRK_VHCL_UPDT_TM → updated
  PRK_STTS_YN → sttsYn      PRK_NOW_INFO_PVSN_YN → nowInfoPvsnYn
  LAT → lat                 LOT → lot
  PAY_YN_NM / PAY_YN → pay  WD_OPER_BGNG_TM·WD_OPER_END_TM → operDay   TELNO → tel

환경변수(시험용 — 없으면 기본값)
  SEOUL_KEY_FILE   기본 <스크립트 폴더>/seoul_key.txt
  JUCHAGAK_DIR     기본 <스크립트 폴더>/juchagak
  SEOUL_API_BASE   기본 http://openapi.seoul.go.kr:8088
  SEOUL_LOG_FILE   기본 <스크립트 폴더>/sync_seoul.log (256KB 넘으면 .old 로 회전)
  SEOUL_NO_GIT=1   git 단계를 건너뛰고 data/seoul_parking_live.json 만 쓴다(시험용)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
KEY_FILE = Path(os.environ.get("SEOUL_KEY_FILE") or (BASE_DIR / "seoul_key.txt"))
REPO_DIR = Path(os.environ.get("JUCHAGAK_DIR") or (BASE_DIR / "juchagak"))
LOG_FILE = Path(os.environ.get("SEOUL_LOG_FILE") or (BASE_DIR / "sync_seoul.log"))
LOCK_FILE = BASE_DIR / ".sync_seoul.lock"
REPO_URL = "https://github.com/davidok7/juchagak.git"
OUT_REL = Path("data") / "seoul_parking_live.json"
API_BASE = (os.environ.get("SEOUL_API_BASE") or "http://openapi.seoul.go.kr:8088").rstrip("/")
NO_GIT = os.environ.get("SEOUL_NO_GIT") == "1"
KST = timezone(timedelta(hours=9))
UA = "juchagak-pc-sync/1.0 (+seoul open data relay)"
LOG_MAX = 256 * 1024
MIN_KEY_LEN = 20
GIT_NAMES = ("git", r"C:\Program Files\Git\cmd\git.exe")


# --------------------------------------------------------------------------- 로그
def _scrub(text: str, key: str) -> str:
    """오류문에 키(원문·URL 인코딩)가 섞여도 지운다."""
    if not key:
        return text
    for form in {key, urllib.parse.quote(key, safe=""), urllib.parse.quote_plus(key)}:
        if form:
            text = text.replace(form, "***")
    return text


def log(msg: str, key: str = "") -> None:
    line = "%s %s" % (datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S"), _scrub(str(msg), key))
    try:
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > LOG_MAX:
            old = LOG_FILE.with_suffix(LOG_FILE.suffix + ".old")
            try:
                if old.exists():
                    old.unlink()
                LOG_FILE.rename(old)
            except OSError:
                pass
        with open(LOG_FILE, "a", encoding="utf-8", newline="\n") as fp:
            fp.write(line + "\n")
    except OSError:
        pass


# --------------------------------------------------------------------------- 잠금
def acquire_lock(timeout_s: int = 900):
    """이전 실행이 겹치지 않게. 15분 넘은 잠금은 버려진 것으로 본다."""
    for _ in range(2):
        try:
            fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode("ascii"))
            return fd
        except FileExistsError:
            try:
                age = time.time() - LOCK_FILE.stat().st_mtime
            except OSError:
                continue
            if age < timeout_s:
                return None
            try:
                LOCK_FILE.unlink()
            except OSError:
                return None
        except OSError:
            return None
    return None


def release_lock(fd) -> None:
    try:
        os.close(fd)
    except OSError:
        pass
    try:
        LOCK_FILE.unlink()
    except OSError:
        pass


# --------------------------------------------------------------------------- 키·조회·정리
def read_key() -> str:
    try:
        with open(KEY_FILE, "r", encoding="utf-8-sig", errors="replace") as fp:
            line = fp.readline()
    except OSError:
        return ""
    return line.strip().strip('"').strip("'").strip()


def fetch_raw(key: str):
    """(body_dict, error_text). 키는 URL 안에만 있고 밖으로 나가지 않는다."""
    url = "%s/%s/json/GetParkingInfo/1/1000/" % (API_BASE, urllib.parse.quote(key, safe=""))
    last = None
    for attempt in (1, 2, 3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read()
            return json.loads(raw.decode("utf-8", "replace")), None
        except Exception as exc:  # noqa: BLE001 - 재시도 후 오류 보고
            last = "%s: %s" % (type(exc).__name__, str(exc)[:140])
            if attempt < 3:
                time.sleep(2.5)
    return None, last


def _num(v):
    try:
        return int(round(float(str(v).replace(",", "").strip())))
    except Exception:  # noqa: BLE001
        return None


def _coord(v):
    try:
        f = float(str(v).strip())
        return f if f != 0 else None
    except Exception:  # noqa: BLE001
        return None


def _hours(r):
    o = str(r.get("WD_OPER_BGNG_TM") or "").strip()
    c = str(r.get("WD_OPER_END_TM") or "").strip()
    if not o or not c:
        return ""
    if o in ("0000", "0001") and c in ("2400", "2359"):
        return "24시간"
    return "%s:%s~%s:%s" % (o[:2], o[2:], c[:2], c[2:])


def build_payload(body, fetched_at: str):
    """(payload, code, message). INFO-000 이 아니면 payload=None."""
    if not isinstance(body, dict):
        return None, "", "응답이 JSON 객체가 아닙니다"
    root = body.get("GetParkingInfo")
    if not isinstance(root, dict):
        # 오류 응답은 최상위 {"RESULT": {"CODE": "INFO-100", ...}} 로 오기도 한다
        res = body.get("RESULT") if isinstance(body.get("RESULT"), dict) else {}
        return None, str(res.get("CODE") or ""), str(res.get("MESSAGE") or "GetParkingInfo 응답 없음")
    res = root.get("RESULT") or {}
    code = str(res.get("CODE") or "")
    message = str(res.get("MESSAGE") or "")
    if code != "INFO-000":
        return None, code, message

    rows = []
    for r in root.get("row") or []:
        name = str(r.get("PKLT_NM") or "").strip()
        if not name:
            continue
        total = _num(r.get("TPKCT"))
        occ = _num(r.get("NOW_PRK_VHCL_CNT"))
        rows.append({
            "code": str(r.get("PKLT_CD") or "").strip(),
            "name": name,
            "addr": str(r.get("ADDR") or "").strip(),
            "type": str(r.get("PRK_TYPE_NM") or "").strip(),
            "total": total,
            "occupied": occ,
            "free": max(0, total - occ) if (total is not None and occ is not None) else None,
            "pct": round(occ / total * 100) if (total and occ is not None) else None,
            "updated": str(r.get("NOW_PRK_VHCL_UPDT_TM") or "").strip(),
            "sttsYn": str(r.get("PRK_STTS_YN") or "").strip(),
            "nowInfoPvsnYn": str(r.get("PRK_NOW_INFO_PVSN_YN") or "").strip(),
            "lat": _coord(r.get("LAT")),
            "lot": _coord(r.get("LOT")),
            "pay": str(r.get("PAY_YN_NM") or r.get("PAY_YN") or "").strip(),
            "operDay": _hours(r),
            "tel": str(r.get("TELNO") or "").strip(),
        })
    payload = {
        "status": "on",
        "code": code,
        "message": message,
        "source": "서울 열린데이터광장 GetParkingInfo",
        "list_total_count": root.get("list_total_count"),
        "fetched_at": fetched_at,
        "rows": rows,
    }
    return payload, code, message


# --------------------------------------------------------------------------- git
def _git_exe() -> str:
    for name in GIT_NAMES:
        p = shutil.which(name) if os.sep not in name and ":" not in name else (name if os.path.isfile(name) else None)
        if p:
            return p
    return "git"


def _git(args, cwd: Path, timeout: int = 120):
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"   # 자격 증명 창·입력 대기 금지
    env["GCM_INTERACTIVE"] = "never"
    try:
        p = subprocess.run([_git_exe(), *args], cwd=str(cwd), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout, env=env)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except Exception as exc:  # noqa: BLE001
        return -1, "", "%s: %s" % (type(exc).__name__, str(exc)[:160])


def ensure_repo():
    """저장소(없으면 clone). 오류 문자열 또는 None."""
    if (REPO_DIR / ".git").is_dir():
        return None
    REPO_DIR.parent.mkdir(parents=True, exist_ok=True)
    rc, _out, err = _git(["clone", "--depth", "1", REPO_URL, str(REPO_DIR)], cwd=REPO_DIR.parent, timeout=240)
    if rc != 0:
        return "clone 실패 rc=%d %s" % (rc, err[:200])
    return None


def publish(payload, key: str = ""):
    """data/seoul_parking_live.json 기록 → 바뀌었으면 commit & push.

    반환: (rc, 상태문자열) — rc 0 성공(또는 변경 없음), 1 실패.
    """
    err = ensure_repo()
    if err:
        return 1, err

    # 원격 최신 기준으로 맞춘다(다른 곳에서 푸시한 커밋을 받아둔다).
    rc, _o, e = _git(["fetch", "origin", "main"], REPO_DIR, timeout=90)
    if rc != 0:
        log("warn: fetch 실패 %s" % e[:160], key)

    # 이전 실행이 중간에 끊겨 남긴 변경은 버리고 깨끗하게 시작
    _git(["checkout", "--", str(OUT_REL)], REPO_DIR)
    rc, _o, e = _git(["pull", "--rebase", "--autostash", "origin", "main"], REPO_DIR, timeout=120)
    if rc != 0:
        _git(["rebase", "--abort"], REPO_DIR)
        log("warn: pull --rebase 실패 %s" % e[:200], key)

    out_path = REPO_DIR / OUT_REL
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, out_path)

    if NO_GIT:
        return 0, "no-git: %s 기록 (%d곳)" % (OUT_REL.as_posix(), len(payload.get("rows") or []))

    rc, _o, _e = _git(["add", "--", str(OUT_REL)], REPO_DIR)
    rc, _o, _e = _git(["diff", "--cached", "--quiet", "--", str(OUT_REL)], REPO_DIR)
    if rc == 0:
        return 0, "변경 없음"

    n = len(payload.get("rows") or [])
    msg = "data: 서울 실시간 주차대수 갱신 (%s, %d곳)" % (payload.get("fetched_at") or "", n)
    rc, _o, e = _git([
        "-c", "user.name=davidok7",
        "-c", "user.email=davidok7@users.noreply.github.com",
        "-c", "commit.gpgsign=false",
        "commit", "-q", "-m", msg, "--", str(OUT_REL),
    ], REPO_DIR)
    if rc != 0:
        return 1, "commit 실패 %s" % e[:200]

    for attempt in (1, 2):
        rc, _o, e = _git(["push", "origin", "main"], REPO_DIR, timeout=120)
        if rc == 0:
            return 0, "푸시 완료 (%d곳)" % n
        # 원격이 그새 앞서갔으면 rebase 후 한 번 더
        _git(["pull", "--rebase", "--autostash", "origin", "main"], REPO_DIR, timeout=120)
    _git(["rebase", "--abort"], REPO_DIR)
    return 1, "push 실패 %s" % e[:200]


# --------------------------------------------------------------------------- main
def main() -> int:
    key = read_key()
    if not key or len(key) < MIN_KEY_LEN:
        return 0  # 조용히 대기 — 로그도 남기지 않는다

    fd = acquire_lock()
    if fd is None:
        return 0
    try:
        fetched_at = datetime.now(KST).isoformat(timespec="seconds")
        body, ferr = fetch_raw(key)
        if body is None:
            log("조회 실패: %s (기존 파일 유지)" % ferr, key)
            return 1
        payload, code, message = build_payload(body, fetched_at)
        if payload is None:
            log("응답 코드 %s %s (기존 파일 유지)" % (code or "-", message or ""), key)
            return 1
        if not payload["rows"]:
            log("INFO-000 이지만 row 가 비어 있음 (기존 파일 유지)", key)
            return 1
        rc, note = publish(payload, key)
        log("result rc=%d %s" % (rc, note), key)
        return rc
    except Exception as exc:  # noqa: BLE001
        log("예상 못한 오류 %s: %s" % (type(exc).__name__, str(exc)[:160]), key)
        return 1
    finally:
        release_lock(fd)


if __name__ == "__main__":
    sys.exit(main())
