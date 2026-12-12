"""Test Anthronomics introduction with Chromium and Playwright."""
import functools
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=os.getenv('ANTH_INTRO_URL',f'http://127.0.0.1:{server.server_port}')
proxy=os.getenv('ANTH_INTRO_PROXY')
expected=["Will humanity survive","Right now, the gains","Put a floor","Helping each other","With a floor","We have the solution"]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--no-sandbox'],proxy={'server':proxy} if proxy else None)
    for viewport in ({'width':390,'height':740},{'width':1360,'height':820},{'width':320,'height':568}):
        page=browser.new_page(viewport=viewport,ignore_https_errors=bool(proxy))
        page.clock.install()
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(base+'/',wait_until='domcontentloaded')
        dialog=page.get_by_role('dialog')
        expect(dialog).to_be_visible()
        geometry=dialog.bounding_box()
        assert geometry['x']==0 and geometry['y']==0 and geometry['width']==viewport['width'] and geometry['height']==viewport['height'],geometry
        assert dialog.locator('.intro-shell').evaluate("(e)=>getComputedStyle(e,'::before').backgroundImage.includes('01.webp')")
        assert dialog.locator('.intro-frame:not([hidden]) .intro-caption').evaluate('(e)=>getComputedStyle(e).backgroundColor')=='rgba(4, 11, 17, 0.5)'
        dialog.get_by_role('button',name='Pause carousel').click()
        for i,txt in enumerate(expected,1):
            expect(dialog.get_by_role('heading',name=txt,exact=False)).to_be_visible()
            expect(dialog.get_by_text(f'Slide {i} of 6')).to_be_visible()
            expect(dialog.get_by_role('button',name='Skip intro')).to_be_visible()
            img=dialog.locator('.intro-frame:not([hidden]) img')
            expect(img).to_have_js_property('complete',True,timeout=12000)
            assert img.evaluate('(img)=>img.naturalWidth')>0
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            if i<6:dialog.get_by_role('button',name='Next').click()
        expect(dialog.get_by_role('button',name='Enter Anthronomics')).to_have_count(0)
        dialog.get_by_role('button',name='Play carousel').click()
        page.clock.fast_forward(11050)
        expect(dialog).not_to_be_visible()
        expect(page.get_by_role('heading',name='The economy should serve humanity.')).to_be_visible()
        page.reload(wait_until='domcontentloaded')
        expect(dialog.get_by_text('Slide 1 of 6')).to_be_visible()
        dialog.get_by_role('button',name='Skip intro').click()
        expect(dialog).not_to_be_visible()
        page.get_by_role('button',name='Watch the introduction').click()
        dialog.get_by_role('heading',name=expected[0],exact=False).press('ArrowRight')
        expect(dialog.get_by_text('Slide 2 of 6')).to_be_visible()
        dialog.get_by_role('button',name='Back').click()
        expect(dialog.get_by_text('Slide 1 of 6')).to_be_visible()
        dialog.get_by_role('button',name='Skip intro').click()
        expect(dialog).not_to_be_visible()
        assert not errors,errors
        page.close()
    page=browser.new_page(ignore_https_errors=bool(proxy))
    page.clock.install()
    page.goto(base+'/',wait_until='domcontentloaded')
    dialog=page.get_by_role('dialog')
    expect(dialog.get_by_role('button',name='Pause carousel')).to_be_visible()
    page.clock.fast_forward(11050)
    expect(dialog.get_by_text('Slide 2 of 6')).to_be_visible()
    title=dialog.get_by_role('heading')
    stage=dialog.locator('.intro-frame:not([hidden])')
    initial=title.evaluate('(e)=>({opacity:Number(getComputedStyle(e).opacity),x:new DOMMatrixReadOnly(getComputedStyle(e).transform).m41})')
    assert initial['opacity']<.6 and initial['x']>10,initial
    assert stage.locator('.intro-body').evaluate('(e)=>e.getAnimations()[0].effect.getTiming().delay')==1090
    page.wait_for_function('()=>{ const e=document.querySelector(".intro-frame:not([hidden]) h1");return Number(getComputedStyle(e).opacity)>.85 && new DOMMatrixReadOnly(getComputedStyle(e).transform).m41 < 8; }',timeout=4500)
    assert stage.locator('.intro-body').evaluate('(e)=>e.getAnimations().length')==1
    dialog.get_by_role('button',name='Pause carousel').click()
    page.clock.fast_forward(22000)
    expect(dialog.get_by_text('Slide 2 of 6')).to_be_visible()
    dialog.get_by_role('button',name='Play carousel').click()
    page.clock.fast_forward(11050)
    expect(dialog.get_by_text('Slide 3 of 6')).to_be_visible()
    page.close()
    page=browser.new_page(reduced_motion='reduce',ignore_https_errors=bool(proxy))
    page.goto(base+'/?intro=1')
    expect(page.get_by_role('button',name='Play carousel')).to_be_visible()
    title=page.get_by_role('dialog').get_by_role('heading')
    assert title.evaluate('(x)=>x.getAnimations().length')==0
    page.get_by_role('button',name='Animate text').click()
    assert title.evaluate('(x)=>x.getAnimations().length')==1
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).not_to_be_visible()
    page.close()
    page=browser.new_page(ignore_https_errors=bool(proxy))
    page.goto(base+'/#research')
    expect(page.get_by_role('dialog')).not_to_be_visible()
print('Verified all six slides, all Skip controls, full viewport, automatic finish, timed advance, staggered entry, pause and resume, phone and desktop, keyboard and reduced motion.')
