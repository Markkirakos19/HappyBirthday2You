"""End-to-end browser tests.  Start `python -m http.server 8765` in the project folder, then: python tools/qa.py [url]"""
import sys
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8765/'
results = []
SHOTS = __import__('os').environ.get('SHOTS')
def check(name, ok, info=''):
    results.append(ok); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{info}]' if info else ''), flush=True)

def open_page(b, w, h, touch=False, url=URL, **kw):
    ctx = b.new_context(viewport={'width': w, 'height': h}, has_touch=touch, is_mobile=touch, **kw)
    pg = ctx.new_page(); logs = []
    pg.on('console', lambda m: m.type in ('error', 'warning') and logs.append(m.text))
    pg.on('pageerror', lambda e: logs.append('PAGE ' + str(e)))
    pg.on('requestfailed', lambda r: logs.append('REQFAIL ' + r.url + ' ' + str(r.failure)))
    pg.on('response', lambda r: r.status >= 400 and logs.append(f'{r.status} {r.url}'))
    pg.add_init_script("window.__played=0; const o=HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play=function(){window.__played++; window.__audio=this; return o.call(this)}")
    pg.goto(url); return ctx, pg, logs

def rect(pg, sel): return pg.eval_on_selector(sel, 'e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,r:r.right,b:r.bottom}}')
def overlap(a, b): return a['x'] < b['r'] and b['x'] < a['r'] and a['y'] < b['b'] and b['y'] < a['b']
def vis(pg, sel): return pg.eval_on_selector(sel, "e=>{let n=e,o=1;while(n&&n.nodeType===1){const s=getComputedStyle(n);if(s.display==='none')return false;o*=+s.opacity;n=n.parentElement}return getComputedStyle(e).visibility==='visible'&&o>.5}")
def wait_state(pg, s, ms=9000): pg.wait_for_function(f"__gift.letter==='{s}'", timeout=ms)
def wait_ready(pg): pg.wait_for_function("document.body.classList.contains('ready')", timeout=40000); pg.wait_for_timeout(2200)

def full_journey(b, label, w, h, touch):
    print(f'\n=== {label} {w}x{h} touch={touch}')
    ctx, pg, logs = open_page(b, w, h, touch)
    tap = (lambda s: pg.tap(s)) if touch else (lambda s: pg.click(s))
    # order of the entrance
    order = pg.evaluate("""()=>new Promise(res=>{const seen=[],names=['run','stem-up','bud-up','bloomed','dewy','greeted','ui','ready'];let leaves=[],last=0;
      const t0=performance.now();const id=setInterval(()=>{for(const n of names)if(document.body.classList.contains(n)&&!seen.includes(n))seen.push(n);
      const c=document.querySelectorAll('.leaf.open').length;if(c>last){leaves.push(c);last=c}
      if(seen.length===names.length||performance.now()-t0>40000){clearInterval(id);res({seen,leaves})}},60)})""")
    check('entrance stages in order', set(order['seen'][:3]) == {'run', 'stem-up', 'bud-up'} and order['seen'].index('greeted') < order['seen'].index('ui') and len(order['seen']) == 8, ','.join(order['seen']))
    check('leaves unfold together', order['leaves'] == [4], str(order['leaves']))
    pg.wait_for_timeout(2300)
    check('rose fully open', pg.evaluate('__gift.openness') == 1)
    check('decoded bloom frames released afterwards', pg.evaluate('__gift.decoded') == 0)
    check('rose canvas has pixels', pg.evaluate("(()=>{const c=document.getElementById('rose');return c.getContext('2d').getImageData(c.width*.487|0,c.height*.446|0,1,1).data[3]})()") > 200)
    check('no autoplay before interaction', pg.evaluate('__played') == 0)
    for s in ['#greeting', '#envelope', '#hint', '#surprise', '.signature', '#music']:
        r = rect(pg, s); check(f'{s} inside viewport', r['x'] >= -1 and r['y'] >= -1 and r['r'] <= w + 1 and r['b'] <= h + 1, str({k: round(v) for k, v in r.items()}))
    check('no page overflow', pg.evaluate("[document.documentElement.scrollWidth,document.documentElement.scrollHeight]") == [w, h])
    names = ['#envelope', '#hint', '#surprise', '.signature', '#music', '#greeting']
    rects = {s: rect(pg, s) for s in names}
    bad = [(a, c) for i, a in enumerate(names) for c in names[i+1:] if overlap(rects[a], rects[c])]
    check('controls and text do not overlap', not bad, str(bad))
    head = pg.evaluate("(()=>{const r=document.getElementById('head').getBoundingClientRect();return {l:r.x+r.width*.158,r:r.x+r.width*.816,t:r.y+r.height*.14,b:r.y+r.height*.76}})()")
    fw = head['r'] - head['l']
    check('flower not cropped', head['l'] >= -1 and head['r'] <= w + 1 and head['t'] >= -1 and head['b'] <= h, f"width {round(fw)}px = {round(100*fw/w)}% of screen")
    # animations running
    def snap(): return pg.evaluate("['#float','.leaf-sway','.head-sway'].map(s=>getComputedStyle(document.querySelector(s)).transform).concat([document.getElementById('fx-back').toDataURL()])")
    a = snap(); pg.wait_for_timeout(1300); c = snap()
    check('envelope floats', a[0] != c[0]); check('leaves sway', a[1] != c[1]); check('flower moves subtly', a[2] != c[2]); check('particles move', a[3] != c[3])
    check('dew visible', pg.eval_on_selector_all('.dew', "e=>e.length>8&&e.every(d=>+getComputedStyle(d).opacity>.5)"))
    # music
    tap('#music'); pg.wait_for_timeout(3200)
    st = pg.evaluate("[__audio.paused, __audio.currentTime, __audio.error&&__audio.error.code, document.getElementById('music').getAttribute('aria-pressed')]")
    check('music plays after tap', not st[0] and st[1] > 1 and st[3] == 'true', str(st))
    tap('#music'); pg.wait_for_timeout(1700)
    check('music stops after fade', pg.evaluate('__audio.paused') and pg.get_attribute('#music', 'aria-pressed') == 'false')
    tap('#music'); tap('#music'); tap('#music'); pg.wait_for_timeout(1600)
    check('rapid music toggling stays consistent', not pg.evaluate('__audio.paused') and pg.get_attribute('#music', 'aria-pressed') == 'true')
    # letter, three round trips
    home = rect(pg, '#envelope')
    for n in range(3):
        pg.evaluate("document.getElementById('envelope').click();document.getElementById('envelope').click()")
        if n == 0:
            xs = []
            for _ in range(7):
                pg.wait_for_timeout(200); r = rect(pg, '#flyer'); xs.append((round(r['x'] + r['w']/2), round(r['y'] + r['h']/2), round(r['w'])))
            check('envelope travels up-left and grows', xs[-1][0] < home['x'] and xs[-1][1] < home['y'] and xs[-1][2] > 120, str(xs))
        wait_state(pg, 'open'); pg.wait_for_timeout(500)
        L = rect(pg, '#letter'); X = rect(pg, '#close')
        if n == 0:
            check('letter inside viewport', L['x'] >= 0 and L['y'] >= 0 and L['r'] <= w and L['b'] <= h, str({k: round(v) for k, v in L.items()}))
            check('letter sits toward upper-left', L['x'] <= w - L['r'] + 1 and L['y'] <= h - L['b'] + 1)
            check('placeholder shown', '[MARK — WRITE YOUR PERSONAL LETTER HERE]' in pg.inner_text('#letter-text'))
            check('X is upper-right and >=44px', X['w'] >= 44 and X['h'] >= 44 and X['x'] > L['x'] + L['w']/2 and X['y'] < L['y'] + 60)
            check('X is the topmost element at its centre', pg.evaluate(f"!!document.elementFromPoint({X['x']+X['w']/2},{X['y']+X['h']/2}).closest('#close')"))
            pg.mouse.click(w - 3, h - 3); pg.wait_for_timeout(300)
            check('background click keeps letter open', pg.evaluate('__gift.letter') == 'open')
            seen = []
            for _ in range(4): pg.keyboard.press('Tab'); seen.append(pg.evaluate('document.activeElement.id'))
            check('keyboard focus trapped in letter', set(seen) <= {'close', 'letter-body'}, str(seen))
        tap('#close'); pg.evaluate("document.getElementById('close').click()")
        wait_state(pg, 'closed'); pg.wait_for_timeout(100)
        back = rect(pg, '#envelope')
        check(f'round {n+1}: closed, same place, nothing left behind', abs(back['x']-home['x']) < .5 and abs(back['y']-home['y']) < .5 and vis(pg, '#envelope') and not pg.is_visible('#letter') and not pg.is_visible('#flyer') and not pg.is_visible('#veil'))
    check('float resumes', pg.eval_on_selector('#float', "e=>getComputedStyle(e).animationPlayState") == 'running')
    check('no leftover web animations', pg.evaluate("document.getAnimations().filter(a=>!(a instanceof CSSAnimation)&&!(a instanceof CSSTransition)).length") == 0)
    check('focus returns to envelope', pg.evaluate('document.activeElement.id') == 'envelope')
    pg.keyboard.press('Enter'); wait_state(pg, 'open'); pg.keyboard.press('Escape'); wait_state(pg, 'closed')
    check('keyboard: Enter opens, Escape closes', True)
    # long and multilingual letter
    pg.evaluate("document.getElementById('letter-text').textContent=('Long line of text. Բարև Կարինա։ Привет!\\n').repeat(80)+'x'.repeat(300)")
    tap('#envelope'); wait_state(pg, 'open'); pg.wait_for_timeout(500)
    s = pg.eval_on_selector('#letter-body', "e=>{e.scrollTop=0;const top=e.firstElementChild.getBoundingClientRect().top>=e.getBoundingClientRect().top;e.scrollTop=1e6;return [top,e.scrollHeight>e.clientHeight,e.scrollTop>0,e.scrollWidth<=e.clientWidth+1]}")
    check('long letter: top reachable, scrolls, no sideways overflow', all(s), str(s))
    tap('#close'); wait_state(pg, 'closed')
    # final surprise + restart, three times
    counts = []
    for n in range(3):
        tap('#surprise'); 
        if n == 0:
            for t in range(4): pg.wait_for_timeout(4000); counts.append(pg.evaluate('__gift.petals'))
            check('petal shower builds up gradually', counts[0] < counts[1] < counts[-1] and counts[-1] >= pg.evaluate('__gift.maxPetals') * .9, str(counts))
            check('petal pool is capped', max(counts) <= pg.evaluate('__gift.maxPetals'))
            check('envelope hidden during finale', not vis(pg, '#envelope'))
            check('music control still usable', vis(pg, '#music'))
        else: pg.wait_for_timeout(4200)
        pg.wait_for_selector('#restart', state='visible', timeout=20000); pg.wait_for_timeout(1500)
        tap('#restart'); pg.wait_for_timeout(250)
        if n == 0:
            cls = pg.evaluate("document.body.className")
            check('restart returns to the beginning', 'finale' not in cls and 'bud-up' not in cls and pg.evaluate('__gift.petals') == 0 and pg.evaluate('__gift.openness') == 0, cls)
        wait_ready(pg)
        check(f'restart {n+1}: whole story replays, controls back', vis(pg, '#envelope') and vis(pg, '#surprise') and not pg.is_visible('#restart') and pg.evaluate('__gift.openness') == 1)
    check('timer queue does not grow', pg.evaluate('__gift.queued') == 0)
    tap('#envelope'); wait_state(pg, 'open'); tap('#close'); wait_state(pg, 'closed'); check('letter still works after restarts', True)
    # resize / rotate while open and mid-animation
    tap('#envelope'); pg.wait_for_timeout(900); pg.set_viewport_size({'width': h, 'height': w}); wait_state(pg, 'open'); pg.wait_for_timeout(600)
    L = rect(pg, '#letter'); check('rotate mid-opening: letter fits', L['x'] >= 0 and L['y'] >= 0 and L['r'] <= h and L['b'] <= w, str({k: round(v) for k, v in L.items()}))
    pg.set_viewport_size({'width': w, 'height': h}); pg.wait_for_timeout(600); tap('#close'); pg.wait_for_timeout(900)
    pg.set_viewport_size({'width': w, 'height': h - 60}); wait_state(pg, 'closed'); check('resize mid-closing still completes', vis(pg, '#envelope'))
    pg.set_viewport_size({'width': w, 'height': h})
    # hidden tab
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(200)
    a = pg.evaluate("document.getElementById('fx-back').toDataURL()"); pg.wait_for_timeout(600)
    check('hidden tab: canvas and audio paused', a == pg.evaluate("document.getElementById('fx-back').toDataURL()") and pg.evaluate('__audio.paused'))
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(700)
    check('visible again: resumes', a != pg.evaluate("document.getElementById('fx-back').toDataURL()") and not pg.evaluate('__audio.paused'))
    check('no console errors/warnings or failed requests', not logs, str(logs[:5]))
    ctx.close()

with sync_playwright() as p:
    b = p.chromium.launch()
    full_journey(b, 'phone', 390, 844, True)
    full_journey(b, 'desktop', 1440, 900, False)

    print('\n=== layout matrix')
    for w, h in [(320, 568), (360, 640), (375, 667), (412, 915), (430, 932), (768, 1024), (1024, 768), (844, 390), (667, 375), (568, 320), (1920, 1080)]:
        ctx, pg, logs = open_page(b, w, h, w < 1100, reduced_motion='reduce'); wait_ready(pg)
        names = ['#envelope', '#hint', '#surprise', '.signature', '#music', '#greeting']
        rs = {s: rect(pg, s) for s in names}
        out = [s for s, r in rs.items() if r['x'] < -1 or r['y'] < -1 or r['r'] > w + 1 or r['b'] > h + 1]
        bad = [(a, c) for i, a in enumerate(names) for c in names[i+1:] if overlap(rs[a], rs[c])]
        head = pg.evaluate("(()=>{const r=document.getElementById('head').getBoundingClientRect();return [r.x+r.width*.158,r.y+r.height*.14,r.x+r.width*.816,r.y+r.height*.76]})()")
        crop = head[0] < -1 or head[1] < -1 or head[2] > w + 1 or head[3] > h + 1
        SHOTS and pg.screenshot(path=f'{SHOTS}/qa_{w}x{h}.png')
        pg.click('#envelope'); wait_state(pg, 'open'); L = rect(pg, '#letter'); fits = L['x'] >= 0 and L['y'] >= 0 and L['r'] <= w and L['b'] <= h
        body_h = pg.eval_on_selector('#letter-body', 'e=>e.clientHeight')
        pg.click('#close'); wait_state(pg, 'closed')
        check(f'{w}x{h}: layout, flower, letter', not out and not bad and not crop and fits and body_h > 120 and not logs, f'outside={out} overlap={bad} cropped={crop} letterFits={fits} textArea={body_h} {logs[:2]}')
        ctx.close()

    print('\n=== reduced motion')
    ctx, pg, logs = open_page(b, 390, 844, True, reduced_motion='reduce'); t = pg.evaluate('performance.now()'); wait_ready(pg)
    check('reduced: arrives quickly, rose open', pg.evaluate('__gift.openness') == 1)
    check('reduced: no float/sway/twinkle', pg.evaluate("['#float','.leaf-sway','.head-sway','.twinkle'].every(s=>getComputedStyle(document.querySelector(s)).animationName==='none')"))
    pg.tap('#envelope'); wait_state(pg, 'open', 2000); pg.tap('#close'); wait_state(pg, 'closed', 2500); check('reduced: letter opens and closes with short fade', True)
    pg.tap('#surprise'); pg.wait_for_timeout(12500); n = pg.evaluate('__gift.petals'); check('reduced: calmer finale', 0 < n <= pg.evaluate('__gift.maxPetals') * .35, str(n))
    pg.tap('#restart'); wait_ready(pg); check('reduced: restart works', not logs, str(logs)); ctx.close()

    print('\n=== missing assets')
    for missing in ['soft-piano.mp3', 'bloom/040.webp']:
        ctx = b.new_context(viewport={'width': 390, 'height': 844}); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.route('**/' + missing, lambda r: r.fulfill(status=404, body=''))
        pg.goto(URL); wait_ready(pg); pg.click('#music'); pg.wait_for_timeout(800)
        shown = pg.get_attribute('#music', 'aria-pressed') == 'false' and 'not available' in pg.inner_text('#toast'); pg.click('#envelope'); wait_state(pg, 'open'); pg.click('#close'); wait_state(pg, 'closed')
        extra = shown if 'mp3' in missing else True
        check(f'without {missing}: site still works', extra and not errs and vis(pg, '#surprise'), str(errs)); ctx.close()

    print('\n=== opened directly from disk (file://)')
    import pathlib
    ctx, pg, logs = open_page(b, 390, 844, url=(pathlib.Path(__file__).resolve().parent.parent / 'index.html').as_uri())
    wait_ready(pg); pg.click('#music'); pg.wait_for_timeout(2500)
    check('file://: loads, rose opens, music plays', pg.evaluate('__gift.openness') == 1 and pg.evaluate('!__audio.paused && __audio.currentTime>1'))
    pg.click('#envelope'); wait_state(pg, 'open'); pg.click('#close'); wait_state(pg, 'closed')
    check('file://: letter works, console clean', not logs, str(logs[:4])); ctx.close()
    b.close()
print(f'\n{sum(results)}/{len(results)} checks passed')
