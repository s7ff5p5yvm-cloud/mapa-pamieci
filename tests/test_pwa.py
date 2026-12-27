from playwright.sync_api import sync_playwright
from PIL import Image
from pathlib import Path
import tempfile, http.server, threading, functools, json, os, time
root=Path(__file__).resolve().parents[1]
web=root/'www' if (root/'www').is_dir() else root
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(web)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':393,'height':852},device_scale_factor=2,geolocation={'latitude':50.0647,'longitude':19.945,'accuracy':5},permissions=['geolocation'],is_mobile=True,has_touch=True,accept_downloads=True)
    p=ctx.new_page()
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('dialog',lambda d:d.accept())
    p.goto(url)
    p.get_by_role('heading',name='Moje groby').wait_for()
    p.get_by_role('button',name='Dodaj grób').click()
    p.locator('#person-0-name').fill('Jan <Test> Kowalski')
    p.locator('#person-0-birth').fill('1948-05-12')
    p.locator('#person-0-death').fill('2021-09-08')
    p.locator('#cemetery').fill('Cmentarz testowy')
    p.locator('#sector').fill('12')
    p.locator('#row').fill('4')
    p.locator('#number').fill('8')
    p.locator('#notes').fill('Przy głównej alejce.')
    p.get_by_role('button',name='Dodaj kolejną osobę').click()
    p.locator('#person-1-name').fill('Maria Testowa')
    with tempfile.TemporaryDirectory() as td:
        img=Path(td)/'sample.png';Image.new('RGB',(800,600),'#b2b9a2').save(img)
        p.locator('#photos').set_input_files(str(img))
        p.locator('.photo-tile').wait_for()
        p.get_by_role('button',name='Zapisz obecną pozycję GPS').click()
        p.wait_for_function("document.querySelector('#coordStatus').textContent.includes('50.064700')")
        p.get_by_role('button',name='Wpisz współrzędne').click()
        p.locator('#lat').fill('50,0650');p.locator('#lon').fill('19,9450')
        p.get_by_role('button',name='Zapisz pozycję').click()
        p.get_by_role('button',name='Zapisz grób').click()
        p.get_by_role('heading',name='Jan <Test> Kowalski · Maria Testowa').wait_for()
        assert p.locator('.hero').get_attribute('src').startswith('data:image/jpeg')
        p.screenshot(path=str(root/'tests'/'detail.png'),full_page=True)
        p.get_by_role('button',name='Prowadź do grobu').click()
        p.get_by_role('heading',name='Prowadzenie').wait_for()
        p.wait_for_function("document.querySelector('#distance').textContent==='33 m'")
        assert '± 5 m' in p.locator('#gpsStatus').inner_text()
        p.screenshot(path=str(root/'tests'/'navigation.png'),full_page=True)
        p.get_by_role('button',name='Zakończ').click()
        p.get_by_role('button',name='Groby',exact=True).click()
        p.locator('#search').fill('Maria');assert p.locator('.grave-row').count()==1
        p.locator('#search').fill('zzz');assert p.locator('.grave-row').count()==0
        p.locator('#search').fill('')
        p.screenshot(path=str(root/'tests'/'list.png'))
        p.get_by_role('button',name='Ustawienia').click()
        p.wait_for_function("document.querySelector('#swStatus').textContent==='Gotowy'",timeout=15000)
        with p.expect_download() as dl:
            p.get_by_role('button',name='Zapisz kopię zapasową').click()
        path=Path(td)/'backup.json';dl.value.save_as(path)
        payload=json.loads(path.read_text())
        assert len(payload['graves'])==1 and len(payload['graves'][0]['people'])==2 and len(payload['graves'][0]['photos'])==1
        p.locator('#importfile').set_input_files(str(path));p.wait_for_timeout(500)
        assert p.get_by_text('Zapisane groby').count()==1
        # Offline reload and read + edits in same browser origin.
        ctx.set_offline(True)
        p.reload();p.get_by_role('heading',name='Moje groby').wait_for()
        p.get_by_role('button',name='Jan <Test> Kowalski · Maria Testowa',exact=False).click()
        p.get_by_role('button',name='Prowadź do grobu').click()
        p.wait_for_function("document.querySelector('#distance').textContent==='33 m'")
        p.get_by_role('button',name='Zakończ').click()
        p.get_by_role('button',name='Edytuj').click()
        p.locator('#notes').fill('Offline – nowa notatka')
        p.get_by_role('button',name='Zapisz grób').click()
        p.get_by_text('Offline – nowa notatka').wait_for()
        p.get_by_role('button',name='Ustawienia').click()
        with p.expect_download() as dl2:
            p.get_by_role('button',name='Zapisz kopię zapasową').click()
        save=Path(td)/'backup2.json';dl2.value.save_as(save)
        assert json.loads(save.read_text())['graves'][0]['notes']=='Offline – nowa notatka'
        # Restore to fresh context online.
        ctx2=browser.new_context(accept_downloads=True)
        p2=ctx2.new_page();p2.on('dialog',lambda d:d.accept());p2.goto(url)
        p2.get_by_role('button',name='Ustawienia').click()
        p2.locator('#importfile').set_input_files(str(save))
        p2.get_by_text('Wczytano 1 grobów', exact=True).wait_for()
        p2.get_by_role('button',name='Groby',exact=True).click()
        p2.get_by_role('button',name='Jan <Test> Kowalski · Maria Testowa',exact=False).click()
        p2.get_by_text('Offline – nowa notatka').wait_for()
        assert p2.locator('.hero').get_attribute('src').startswith('data:image/jpeg')
        p2.get_by_role('button',name='Usuń grób').click()
        p2.get_by_role('heading',name='Moje groby').wait_for()
        assert p2.locator('.grave-row').count()==0
        ctx2.close()
    assert not errors,errors
    browser.close()
server.shutdown()
print('PASS: add, multi-person, photo, GPS, manual coordinates, navigation, search, backup, import, offline reload/edit, restore fresh browser, delete; no JS errors.')
