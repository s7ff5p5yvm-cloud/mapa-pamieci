from playwright.sync_api import sync_playwright, expect
import re
from PIL import Image
from pathlib import Path
import tempfile, http.server, threading, functools, json, os, time
root=Path(__file__).resolve().parents[1]
web=root/'www' if (root/'www').is_dir() else root
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(web)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(args=['--no-sandbox'],executable_path=os.environ.get('CHROMIUM_PATH'))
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
        expect(p.locator("#coordStatus")).to_contain_text("50.064700")
        p.get_by_role('button',name='Wpisz współrzędne').click()
        p.locator('#lat').fill('50,0650');p.locator('#lon').fill('19,9450')
        p.get_by_role('button',name='Zapisz pozycję').click()
        p.get_by_role('button',name='Zapisz grób').click()
        p.get_by_role('heading',name='Jan <Test> Kowalski · Maria Testowa').wait_for()
        assert p.locator('.hero').get_attribute('src').startswith('data:image/jpeg')
        p.screenshot(path=str(root/'tests'/'detail.png'),full_page=True)
        p.get_by_role('button',name='Prowadź do grobu').click()
        p.get_by_role('heading',name='Prowadzenie').wait_for()
        expect(p.locator("#distance")).to_have_text("33 m", timeout=15000)
        assert '± 5 m' in p.locator('#gpsStatus').inner_text()
        p.screenshot(path=str(root/'tests'/'navigation.png'),full_page=True)
        p.get_by_role('button',name='Zakończ').click()
        p.get_by_role('button',name='Groby',exact=True).click()
        p.locator('#search').fill('Maria');assert p.locator('.grave-row').count()==1
        p.locator('#search').fill('zzz');assert p.locator('.grave-row').count()==0
        p.locator('#search').fill('')
        p.screenshot(path=str(root/'tests'/'list.png'))
        p.get_by_role('button',name='Ustawienia').click()
        expect(p.locator("#swStatus")).to_have_text("Gotowy",timeout=15000)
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
        expect(p.locator("#distance")).to_have_text("33 m", timeout=15000)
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
        legacy=Path(td)/'legacy.json'; old=json.loads(save.read_text()); [x.pop('sourceUrl',None) for x in old['graves']]; legacy.write_text(json.dumps(old))
        p2.locator('#importfile').set_input_files(str(legacy))
        p2.get_by_text('Wczytano 1 grobów', exact=True).wait_for()
        p2.get_by_role('button',name='Groby',exact=True).click()
        p2.get_by_role('button',name='Jan <Test> Kowalski · Maria Testowa',exact=False).click()
        p2.get_by_text('Offline – nowa notatka').wait_for()
        assert p2.locator('.hero').get_attribute('src').startswith('data:image/jpeg')
        p2.get_by_role('button',name='Usuń grób').click()
        p2.get_by_role('heading',name='Moje groby').wait_for()
        assert p2.locator('.grave-row').count()==0
        # Nationwide lookup screen, copied record -> editable form, locally saved after confirmation.
        p2.get_by_role('button',name='Szukaj grobu w internecie').click()
        p2.get_by_role('heading',name='Szukaj grobu').wait_for()
        assert p2.get_by_role('link',name='Formularz Grobonet').get_attribute('href')=='https://www.grobonet.com/'
        assert p2.get_by_role('link',name='Formularz eCmentarze').get_attribute('href')=='https://www.ecmentarze.pl/wyszukaj-pochowanego'
        # Intercept the new-tab opening only; assert outgoing URLs from the actual UI.
        p2.evaluate("window.open = (url) => { window.lastSearchUrl = url; return null }")
        p2.locator('#online-first').fill('Jan')
        p2.locator('#online-last').fill('Testowy')
        p2.locator('#online-town').fill('Batowice')
        assert p2.locator('#online-zck').input_value()=='12'
        p2.get_by_role('button',name='Szukaj w ZCK Kraków').click()
        assert p2.evaluate("window.lastSearchUrl")=='https://www.zck-krakow.pl/locator/12?name=Jan&sname=Testowy&dyear='
        p2.locator('#online-town').fill('Grebalow')
        assert p2.locator('#online-zck').input_value()=='13'
        p2.locator('#online-first').fill('Łucja')
        p2.locator('#online-last').fill('Testowa')
        p2.get_by_role('button',name='Szukaj w ZCK Kraków').click()
        assert p2.evaluate("new URL(window.lastSearchUrl).searchParams.get('name')")=='Łucja'
        p2.locator('#online-town').fill('Warszawa')
        p2.get_by_role('button',name='Grobonet – cała Polska').click()
        assert p2.evaluate("new URL(window.lastSearchUrl).hostname")=='grobonet.com'
        assert p2.evaluate("new URL(window.lastSearchUrl).searchParams.get('miasto')")=='Warszawa'
        assert p2.evaluate("new URL(window.lastSearchUrl).searchParams.get('nazw')")=='Testowa'
        p2.get_by_role('button',name='eCmentarze – cała Polska').click()
        assert p2.evaluate("window.lastSearchUrl")=='https://www.ecmentarze.pl/wyszukaj-pochowanego'
        p2.locator('#online-town').fill('Batowice')
        p2.locator('#online-first').fill('Łucja')
        p2.locator('#online-last').fill('Testowa')
        p2.get_by_role('button',name='Szukaj w ZCK Kraków').click()
        # Verify the automatic query link and persistence across a page reload.
        assert 'locator/12?' in p2.locator('#online-source').input_value()
        p2.reload()
        p2.get_by_role('button',name='Szukaj grobu w internecie').click()
        assert p2.locator('#online-first').input_value()=='Łucja'
        assert p2.locator('#online-zck').input_value()=='12'
        from PIL import ImageDraw, ImageFont
        shot=Image.new('RGB',(960,1060),'#e9eced')
        draw=ImageDraw.Draw(shot); font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',48)
        bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',52)
        draw.text((40,80),'ŁUCJA TESTOWA',font=bold,fill='black')
        draw.text((40,220),'(02.03.1941 - 04.05.2022)',font=font,fill='black')
        draw.text((40,370),'Kwatera: LXV A',font=font,fill='black')
        draw.text((40,520),'Rząd: 4',font=font,fill='black')
        draw.text((40,670),'Miejsce: 18',font=font,fill='black')
        screenshot=Path(td)/'test-screenshot.png';shot.save(screenshot)
        p2.locator('#ocr-file').set_input_files(str(screenshot))
        p2.get_by_role('button',name='Użyj tego wyniku').wait_for(timeout=115000)
        p2.get_by_role('button',name='Użyj tego wyniku').click()
        assert p2.locator('#person-0-name').input_value()=='Łucja Testowa'
        assert p2.locator('#person-0-birth').input_value()=='1941-03-02'
        assert p2.locator('#person-0-death').input_value()=='2022-05-04'
        assert p2.locator('#cemetery').input_value()=='Prądnik Czerwony (Batowice)'
        assert p2.locator('#sector').input_value()=='LXV A'
        assert p2.locator('#row').input_value()=='4'
        assert p2.locator('#number').input_value()=='18'
        p2.get_by_role('button',name='Zapisz grób').click()
        p2.get_by_role('heading',name='Łucja Testowa').wait_for()
        p2.get_by_role('button',name='Groby',exact=True).click()
        p2.get_by_role('button',name='Szukaj grobu w internecie').click()
        p2.evaluate("window.open = (url) => { window.lastSearchUrl = url; return null }")
        p2.locator('#online-first').fill('Jan')
        p2.locator('#online-last').fill('Testowy')
        p2.get_by_role('button',name='Szukaj dodatkowo w Google').click()
        assert p2.evaluate("new URL(window.lastSearchUrl).hostname")=='www.google.com'
        p2.locator('#online-town').fill('')
        p2.locator('#online-zck').select_option('')
        p2.locator('#online-first').fill('Anna')
        p2.locator('#online-last').fill('Testowa')
        p2.locator('#online-text').fill('Imię i nazwisko: Anna Testowa\nData urodzenia: 01.01.1950\nData śmierci: 05.02.2020\nCmentarz: Cmentarz Testowy\nSektor: 3 · Rząd: 2 · Grób: 7')
        p2.locator('#online-source').fill('https://example.com/grave')
        p2.locator('#online-mapLink').fill('https://maps.apple.com/?daddr=50.065,19.945')
        p2.get_by_role('button',name='Przygotuj grób do zapisania').click()
        assert p2.locator('#person-0-name').input_value()=='Anna Testowa'
        assert p2.locator('#person-0-birth').input_value()=='1950-01-01'
        assert p2.locator('#sector').input_value()=='3'
        assert p2.locator('#row').input_value()=='2'
        assert p2.locator('#number').input_value()=='7'
        expect(p2.locator('#coordStatus')).to_contain_text('50.065000')
        p2.get_by_role('button',name='Zapisz grób').click()
        p2.get_by_role('heading',name='Anna Testowa').wait_for()
        assert p2.get_by_role('link',name='Otwórz kartę grobu w internecie').get_attribute('href')=='https://example.com/grave'
        p2.reload()
        p2.get_by_role('button',name='Anna Testowa',exact=False).click()
        p2.get_by_text('50.065000, 19.945000').wait_for()
        ctx2.close()
    assert not errors,errors
    browser.close()
server.shutdown()
print('PASS: nationwide search/import, legacy backup, add, multi-person, photo, GPS, manual coordinates, navigation, search, backup, import, offline reload/edit, restore fresh browser, delete; no JS errors.')
