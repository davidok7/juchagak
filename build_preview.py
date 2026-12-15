#!/usr/bin/env python3
"""모바일 검수용 390x844 미리보기 파일을 만듭니다 (배포용 아님, 검수 후 삭제).

index.html 의 style/data/app 을 그대로 인라인한 앱 페이지와, 그 페이지를
390x844 로 띄우는 프레임 페이지를 함께 만듭니다. 파일 이름에 내용 해시를 붙여
CDN 캐시와 무관하게 항상 지금 작업 중인 화면을 봅니다.
"""
import hashlib
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
html = (ROOT / "index.html").read_text(encoding="utf-8")
css = (ROOT / "style.css").read_text(encoding="utf-8")
data = (ROOT / "data.js").read_text(encoding="utf-8")
app = (ROOT / "app.js").read_text(encoding="utf-8")

probe = (
    "<script>window.__errs=[];"
    'window.addEventListener("error",function(e){window.__errs.push(String(e.message)+" @ "+(e.filename||"")+":"+(e.lineno||""))});'
    'window.addEventListener("unhandledrejection",function(e){window.__errs.push("promise: "+String(e.reason))});'
    "</script>"
)

out = html.replace("<head>", "<head>" + probe)
out = out.replace('<link rel="stylesheet" href="style.css" />', "<style>" + css + "</style>")
out = out.replace('<script src="data.js"></script>', "<script>" + data.replace("</", "<\\/") + "</script>")
out = out.replace('<script src="app.js"></script>', "<script>" + app.replace("</", "<\\/") + "</script>")

H = os.environ.get("H", "844")
W = os.environ.get("W", "390")
digest = hashlib.sha1((out + H + W).encode("utf-8")).hexdigest()[:8]
app_name = f"p-app-{digest}.html"
frame_name = f"p-{digest}.html"
(ROOT / app_name).write_text(out, encoding="utf-8")

(ROOT / frame_name).write_text(
    """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8" /><meta name="robots" content="noindex" />
<title>주차각 모바일 미리보기</title>
<style>
html,body{margin:0;height:100%%;background:#DDE4EA;font-family:system-ui,sans-serif}
.stage{min-height:100%%;display:flex;align-items:center;justify-content:center;padding:16px;box-sizing:border-box}
.phone{width:%(w)spx;height:%(h)spx;border-radius:44px;background:#fff;box-shadow:0 24px 60px rgba(9,20,32,.28),0 0 0 10px #1b2530;overflow:hidden}
iframe{width:%(w)spx;height:%(h)spx;border:0;display:block;background:#F6F8FA}
</style></head>
<body><div class="stage"><div class="phone"><iframe id="fr" src="%(app)s" title="주차각"></iframe></div></div></body></html>
"""
    % {"app": app_name, "w": W, "h": H},
    encoding="utf-8",
)

for old in list(ROOT.glob("p-*.html")) + list(ROOT.glob("preview.html")):
    if old.name not in (app_name, frame_name):
        old.unlink()
print(frame_name)
