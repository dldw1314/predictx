from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(channel="chrome")
 p=b.new_page()
 p.on("pageerror",lambda e:print(e))
 p.add_init_script("""window.calls=[];window.ethereum={request:async({method})=>{calls.push(method);return ['0x'+'a'.repeat(40)]}}""")
 p.goto(sys.argv[1] if len(sys.argv)>1 else Path("index.html").resolve().as_uri())
 p.get_by_text("Sports",exact=True).click()
 p.get_by_text("Will Aston Villa beat Leeds?").wait_for(timeout=18000)
 print(p.locator("article").count())
 assert p.locator("article").count()>=7
 p.screenshot(path='football.png',full_page=True)
 p.click("#add")
 p.get_by_text("Browser wallet",exact=True).click(timeout=4000)
 p.wait_for_function("document.querySelector('#next')?.disabled===false",timeout=45000)
 print(p.inner_text('#feed'),p.locator('#games option').count())
 p.click('#next')
 assert '0 GEN' in p.inner_text('#body')
 p.keyboard.press("Escape")
 p.get_by_text('Leaderboard',exact=True).click()
 scores=[int(x.split()[0]) for x in p.locator('.rank b').all_inner_texts()]
 assert scores and scores==sorted(scores,reverse=True) and all(n>=0 and n%10==0 for n in scores)
 p.get_by_text('Markets',exact=True).click()
 p.get_by_text('Sports',exact=True).click()
 p.set_viewport_size(dict(width=375,height=812))
 assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
 assert p.evaluate('calls')==['eth_requestAccounts']
 print('PASS')
 b.close()
