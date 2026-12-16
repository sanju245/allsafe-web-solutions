"""Independent browser regression checks; never send a real inquiry."""
import argparse, json, os, time
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROUTES = ["/", "/work/", "/landing-page-design/", "/restaurant-website-design/", "/hotel-website-design/", "/plumber-website-design/", "/website-redesign/", "/website-launch-checklist/"]
WIDTHS = [320,360,375,390,414,768,820,1024,1280,1440,1920]
parser=argparse.ArgumentParser()
parser.add_argument("--browser", choices=["chromium","firefox","webkit"],required=True)
parser.add_argument("--candidate",default="http://127.0.0.1:4173")
parser.add_argument("--baseline",default="http://127.0.0.1:4174")
parser.add_argument("--output",default="qa-evidence")
args=parser.parse_args()
out=Path(args.output)/args.browser; out.mkdir(parents=True,exist_ok=True)
results=[]
def record(name, fn):
    try:
        fn()
        results.append({"check":name,"passed":True})
    except Exception as exc:
        results.append({"check":name,"passed":False,"error":str(exc)[:1500]})
def assert_true(condition, message):
    if not condition: raise AssertionError(message)
def local_only(route):
    if urlsplit(route.request.url).hostname in ("127.0.0.1","localhost"):
        route.continue_()
    else:
        route.abort()
with sync_playwright() as p:
    browser=getattr(p,args.browser).launch()
    ctx=browser.new_context(viewport={"width":1440,"height":900},reduced_motion="reduce")
    ctx.route("**/*", local_only)
    page=ctx.new_page()
    for route in ROUTES:
        for width in WIDTHS:
            def layout():
                page.set_viewport_size({"width":width,"height":900})
                response=page.goto(args.candidate+route,wait_until="load")
                assert_true(response and response.ok,"Page unavailable")
                assert_true(page.locator("h1").count()==1 and page.locator("h1").is_visible(),"Missing/hidden H1")
                assert_true(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),"Horizontal overflow")
                assert_true(page.evaluate("Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)"),"Broken image")
                if args.browser=="chromium" and width in (390,1440):
                    name=(route.strip("/") or "home")+"-"+str(width)+".png"
                    page.screenshot(path=str(out/("after-"+name)),full_page=True)
                    page.goto(args.baseline+route,wait_until="load")
                    page.screenshot(path=str(out/("before-"+name)),full_page=True)
            record(f"layout {route} {width}",layout)
    def nav():
        page.set_viewport_size({"width":390,"height":844})
        page.goto(args.candidate+"/")
        button=page.locator(".menu-toggle")
        assert_true(button.is_visible(),"Mobile menu button hidden")
        button.click()
        assert_true(button.get_attribute("aria-expanded")=="true","Menu not expanded")
        assert_true(page.locator("#mobile-navigation").is_visible(),"Menu invisible")
        page.keyboard.press("Escape")
        assert_true(button.get_attribute("aria-expanded")=="false","Escape failed")
        assert_true(button.evaluate("(el)=>el===document.activeElement"),"Focus not restored")
        page.locator(".faq-list summary").first.click()
        assert_true(page.locator(".faq-list details").first.get_attribute("open") is not None,"FAQ failed")
    record("mobile menu, escape, focus, FAQ",nav)
    def mock_form():
        page.goto(args.candidate+"/")
        calls=[]
        def mock(route):
            headers={"access-control-allow-origin":"*","access-control-allow-methods":"POST,OPTIONS","access-control-allow-headers":"content-type,accept"}
            if route.request.method=="OPTIONS":
                route.fulfill(status=204,headers=headers); return
            calls.append(route.request.method)
            route.fulfill(status=200,headers=headers,content_type="application/json",body=json.dumps({"success":len(calls)==1}))
        page.route("https://formsubmit.co/**",mock)
        form=page.locator(".request-form")
        def fill():
            for selector,value in {"#business":"QA test","#services":"Mock services","#reply":"qa@example.test","#mobile":"+1 202 555 0100","#message":"Mock request; never send"}.items():
                page.locator(selector).fill(value)
        form.locator("button[type=submit]").click()
        assert_true(len(calls)==0,"Invalid form made request")
        fill(); form.locator("button[type=submit]").click()
        page.locator(".form-status[data-state=success]").wait_for(timeout=10000)
        fill(); form.locator("button[type=submit]").click()
        page.locator(".form-status[data-state=error]").wait_for(timeout=10000)
        assert_true(len(calls)==2,"Unexpected mock request count")
        page.unroute("https://formsubmit.co/**",mock)
    record("mock invalid/success/error form",mock_form)
    ctx.close()
    def no_js():
        c=browser.new_context(java_script_enabled=False,viewport={"width":390,"height":844})
        c.route("**/*",local_only)
        try:
            pg=c.new_page()
            for route in ROUTES:
                pg.goto(args.candidate+route)
                assert_true(pg.locator("h1").is_visible(),f"JS-disabled H1 {route}")
                assert_true(pg.locator("main").is_visible(),f"JS-disabled main {route}")
                if route in ("/","/work/"):
                    assert_true(pg.locator("#mobile-navigation").is_visible(),"No-JS mobile navigation unavailable")
        finally: c.close()
    record("all pages visible without JavaScript",no_js)
    def optional_motion():
        c=browser.new_context(viewport={"width":1440,"height":900},reduced_motion="no-preference")
        c.route("**/*",local_only)
        try:
            pg=c.new_page()
            errors=[]
            pg.on("pageerror",lambda error: errors.append(str(error)))
            pg.add_init_script("Object.defineProperty(navigator,'hardwareConcurrency',{get:()=>8});Object.defineProperty(navigator,'deviceMemory',{get:()=>8});")
            pg.goto(args.candidate+"/")
            assert_true(pg.locator(".motion-field canvas").count()==0,"WebGL initialized without opt-in")
            pg.mouse.wheel(0,600)
            pg.wait_for_function("!!window.gsap",timeout=15000)
            assert_true(not errors,str(errors))
            pg.emulate_media(reduced_motion="reduce")
            assert_true(pg.locator(".motion-toggle").is_hidden(),"Motion control visible in reduced motion")
            assert_true(pg.locator(".motion-field canvas").count()==0,"Canvas remains")
        finally: c.close()
    record("GSAP lazy-load and reduced motion",optional_motion)
    def webgl_unavailable():
        c=browser.new_context(viewport={"width":1440,"height":900},reduced_motion="no-preference")
        c.route("**/*",local_only)
        try:
            pg=c.new_page()
            pg.add_init_script("""Object.defineProperty(navigator,'hardwareConcurrency',{get:()=>8});Object.defineProperty(navigator,'deviceMemory',{get:()=>8});const original=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(type,...args){if(type.startsWith('webgl')||type==='experimental-webgl')return null;return original.call(this,type,...args);};""")
            pg.goto(args.candidate+"/")
            t=pg.locator(".motion-toggle")
            assert_true(t.is_visible(),"Desktop test control not available")
            t.click()
            pg.wait_for_function("document.querySelector('.motion-toggle').textContent==='Motion unavailable'",timeout=25000)
            assert_true(pg.locator(".motion-field canvas").count()==0,"Orphan WebGL canvas")
            assert_true(pg.locator("#hero-heading").is_visible(),"Hero hidden after WebGL failure")
        finally: c.close()
    record("WebGL unavailable fallback",webgl_unavailable)
    browser.close()
(out/"results.json").write_text(json.dumps(results,indent=2))
print(json.dumps({"browser":args.browser,"total":len(results),"passed":sum(x["passed"] for x in results),"failed":[x for x in results if not x["passed"]]},indent=2))
if not all(x["passed"] for x in results): raise SystemExit(1)
