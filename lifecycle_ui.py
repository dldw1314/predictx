from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
with sync_playwright() as w:
 b=w.chromium.launch(channel="chrome")
 p=b.new_page()
 errors=[]
 p.on("pageerror",lambda e:errors.append(str(e)))
 p.goto(sys.argv[1] if len(sys.argv)>1 else Path("index.html").resolve().as_uri())
 p.wait_for_selector("article .countdown")
 def tab(x):p.get_by_text(x,exact=True).click()
 assert "Resolved" not in p.inner_text("#cards")
 tab("Crypto")
 target=p.locator("article:has(.countdown[data-open=true])").first
 end=int(target.locator(".countdown").get_attribute("data-until"))
 question=target.locator(".question").inner_text()
 assert target.locator("button.yes").count()
 p.evaluate("end=>{Date.now=()=>end*1000}",end)
 p.wait_for_timeout(1300)
 tab("Pending")
 assert question in p.inner_text("#cards")
 assert not p.locator("article button.no").count()
 p.evaluate("end=>{Date.now=()=>end*1000}",end+7200)
 p.wait_for_timeout(1300)
 assert "SETTLE" in p.inner_text("#cards")
 tab("Resolved")
 assert p.locator("article").count()>=2 and not p.locator(".countdown").count()
 for width in [320,375,1280]:
  p.set_viewport_size(dict(width=width,height=800))
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
 assert not errors,errors
 print("PASS countdown, cutoff, pending, settlement, resolved and layout")
 b.close()
