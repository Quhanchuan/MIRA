import sys,base64,io
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parents[1]
out=root/'evidence/stage5'
errors=[]
def check(page,name,mode):
    page.click('#imageMode' if mode=='image' else '#textMode')
    page.select_option('#k','12')
    if mode=='image':
        page.set_input_files('#file',root/'database/images/63.jpg')
        page.wait_for_selector('#preview')
        page.click('#go')
    else:
        page.fill('#query','a cup of coffee')
        page.press('#query','Enter')
    page.wait_for_selector('#results:visible')
    page.wait_for_function("document.querySelector('#plot').naturalWidth>0 && [...document.querySelectorAll('.frame img')].every(i=>i.naturalWidth>0)")
    page.wait_for_timeout(1100)
    assert page.evaluate('Math.abs(document.querySelector("#results").getBoundingClientRect().top)<2')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert page.locator('.card').count()==12
    assert page.locator('.chart').evaluate("e=>e.scrollWidth<=e.clientWidth")
    columns=len(page.locator('#grid').evaluate("e=>getComputedStyle(e).gridTemplateColumns").split())
    width=page.viewport_size['width']
    assert columns==(3 if width>900 else 2 if width>620 else 1)
    score=[float(v) for v in page.locator('.card em').all_inner_texts()]
    assert score==sorted(score,reverse=True)
    raw=page.locator('#plot').get_attribute('src').split(',')[1]
    pix=np.asarray(Image.open(io.BytesIO(base64.b64decode(raw))))
    assert pix[0,0,3]==0
    for color,count in zip([(166,80,24),(197,141,86),(223,197,165)],[1,11,88]):
        mask=(pix[:,:,:3]==color).all(axis=2).any(axis=0)
        assert np.count_nonzero(np.diff(mask.astype(int))==1)==count
    page.screenshot(path=out/f'{name}-{width}-{mode}.png')
    if width==1440:page.locator('#results').screenshot(path=out/f'{name}-{mode}-12.png')
    page.locator('.card').last.click()
    page.wait_for_selector('dialog[open]')
    assert page.inner_text('#desc') and page.inner_text('dialog h3')
    page.keyboard.press('Escape')
    page.click('[href="#home"]')
    page.wait_for_timeout(1100)
    assert page.evaluate('scrollY')==0
    print(name,width,mode,'12 cards',columns,'columns 100 bars PASS')

with sync_playwright() as p:
    for name in ['chrome','msedge']:
        b=p.chromium.launch(channel=name,headless=True)
        print(name,b.version)
        for w,h in [(1440,900),(800,1000),(390,844)]:
            page=b.new_page(viewport=dict(width=w,height=h))
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.goto('http://127.0.0.1:8000/')
            page.click('#go')
            assert '请输入' in page.inner_text('#status')
            for mode in ['text','image']:check(page,name,mode)
            page.close()
        b.close()
assert not errors,errors
print('PASS')
