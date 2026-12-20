"""MAHJIQ — Tarayıcı testleri (dokunmatik + ekran boyutları)

Gerçek bir Chromium tarayıcıda, mobil cihaz öykünmesiyle çalışır.
Kullanım (proje kökünden):
    python3 -m http.server 8080 &      # oyunu yerel olarak yayınla
    python3 tests/ui/test_ui.py         # testleri çalıştır
Gereken: Python Playwright (pip install playwright && playwright install chromium)
Ekran görüntüleri: tests/ui/screens/
"""
import os
import sys
from playwright.sync_api import sync_playwright

URL = os.environ.get('MAHJIQ_URL', 'http://localhost:8080/index.html')
OUT = os.path.join(os.path.dirname(__file__), 'screens')
os.makedirs(OUT, exist_ok=True)

DEVICES = [
    # ad, genişlik, yükseklik, dokunmatik, ölçek
    ('iPhone-SE-dikey', 375, 667, True, 2),
    ('iPhone-15-dikey', 393, 852, True, 3),
    ('iPhone-15-yatay', 852, 393, True, 3),
    ('iPhone-15-ProMax-yatay', 932, 430, True, 3),
    ('iPad-dikey', 820, 1180, True, 2),
    ('iPad-yatay', 1180, 820, True, 2),
    ('Android-telefon-dikey', 412, 915, True, 2.6),
    ('Android-telefon-yatay', 915, 412, True, 2.6),
    ('Android-tablet-yatay', 1280, 800, True, 2),
    ('Masaustu', 1440, 900, False, 1),
]

# Aşama 1'de kullanıcı testinde "yeterli" bulunan taş boyutları (genişlik×yükseklik, px).
# Görsel değişiklikler bu ölçüleri değiştirmemeli.
BASELINE_TILE = {
    'iPhone-SE-dikey': '23×30', 'iPhone-15-dikey': '24×32', 'iPhone-15-yatay': '31×40',
    'iPhone-15-ProMax-yatay': '34×44', 'iPad-dikey': '52×67', 'iPad-yatay': '68×89',
    'Android-telefon-dikey': '26×33', 'Android-telefon-yatay': '32×42',
    'Android-tablet-yatay': '67×87', 'Masaustu': '76×99',
}

results = []


def check(name, ok, detail=''):
    results.append((name, ok, detail))
    print(('  OK  ' if ok else '  HATA') + f' {name}' + (f' — {detail}' if detail else ''))


def free_tile_center(page, exclude=()):
    """Serbest ve ekranda gerçekten dokunulabilir bir taşın merkezini bulur."""
    return page.evaluate(
        """(exclude) => {
        const { game } = window.__mahjiq;
        for (const t of game.tiles) {
          if (t.removed || exclude.includes(t.id) || !game.isFree(t.id)) continue;
          const el = document.querySelector(`.tile[data-id="${t.id}"]`);
          const r = el.getBoundingClientRect();
          const x = r.left + r.width / 2, y = r.top + r.height / 2;
          const hit = document.elementFromPoint(x, y)?.closest('.tile');
          if (hit === el) return { id: t.id, x, y, key: t.face.matchKey };
        }
        return null;
      }""",
        list(exclude),
    )


def tile_center(page, tid):
    return page.evaluate(
        """(id) => { const r = document.querySelector(`.tile[data-id="${id}"]`).getBoundingClientRect();
                   return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }""",
        tid,
    )


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROME_PATH') or None)

        # ---------- 14. Ekran boyutları ----------
        print('\n14. Oyun ekranı farklı cihaz boyutlarına uyum sağlıyor')
        for name, w, h, touch, scale in DEVICES:
            ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=scale,
                                      has_touch=touch, is_mobile=touch)
            page = ctx.new_page()
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(URL)
            page.click('#btn-play') if not touch else page.tap('#btn-play')
            page.wait_for_function('document.querySelectorAll(".tile").length === 144')
            m = page.evaluate("""() => {
                const b = document.querySelector('.board').getBoundingClientRect();
                const tiles = [...document.querySelectorAll('.tile')].map(e => e.getBoundingClientRect());
                const minX = Math.min(...tiles.map(r => r.left)), maxX = Math.max(...tiles.map(r => r.right));
                const minY = Math.min(...tiles.map(r => r.top)), maxY = Math.max(...tiles.map(r => r.bottom));
                return { vw: innerWidth, vh: innerHeight,
                         sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight,
                         minX, maxX, minY, maxY, tw: tiles[0].width, th: tiles[0].height };
            }""")
            fits = m['minX'] >= 0 and m['maxX'] <= m['vw'] + 0.5 and m['minY'] >= 0 and m['maxY'] <= m['vh'] + 0.5
            no_scroll = m['sw'] <= m['vw'] and m['sh'] <= m['vh']
            size = f"{m['tw']:.0f}×{m['th']:.0f}"
            check(f'{name} ({w}×{h}) masa ekrana sığıyor, kaydırma yok', fits and no_scroll and not errors,
                  f'taş {size} px' + (f' hata: {errors}' if errors else ''))
            check(f'{name} taş boyutu Aşama 1 ile aynı', size == BASELINE_TILE[name],
                  f'şimdi {size}, Aşama 1 {BASELINE_TILE[name]}')
            page.screenshot(path=os.path.join(OUT, f'{name}.png'))
            ctx.close()

        # ---------- 13. Dokunmatik kontroller ----------
        print('\n13. Mobil dokunmatik kontroller çalışıyor (iPhone 15 yatay, gerçek dokunma olayları)')
        ctx = browser.new_context(viewport={'width': 852, 'height': 393}, device_scale_factor=3,
                                  has_touch=True, is_mobile=True)
        page = ctx.new_page()
        page.goto(URL)
        page.tap('#btn-play')
        page.wait_for_function('document.querySelectorAll(".tile").length === 144')

        # Kapalı taşa dokun → seçilmemeli
        blocked = page.evaluate("""() => { const { game } = window.__mahjiq;
            const t = game.tiles.find(t => !game.isFree(t.id) && t.z === 0 && t.row === 6 && t.col === 2);
            return t.id; }""")
        c = tile_center(page, blocked)
        # Kapalı taşın görünen kısmı (üstü açıksa) — sol üst köşeye yakın dokun
        page.touchscreen.tap(c['x'], c['y'])
        sel = page.evaluate('window.__mahjiq.game.selected')
        check('Kapalı taşa dokunma seçim yapmıyor', sel is None)

        # Bir serbest taşa dokun → seçili olmalı (görsel sınıf dahil)
        a = free_tile_center(page)
        page.touchscreen.tap(a['x'], a['y'])
        has_cls = page.evaluate(f'document.querySelector(\'.tile[data-id="{a["id"]}"]\').classList.contains("selected")')
        check('Serbest taşa dokunma onu seçiyor ve vurguluyor', page.evaluate('window.__mahjiq.game.selected') == a['id'] and has_cls)
        page.screenshot(path=os.path.join(OUT, 'dokunma-secili.png'))

        # Seçiliye tekrar dokun → seçim kalkar
        page.touchscreen.tap(a['x'], a['y'])
        check('Seçili taşa tekrar dokunma seçimi kaldırıyor', page.evaluate('window.__mahjiq.game.selected') is None)

        # Eşleşen bir çifti dokunarak kaldır
        pair = page.evaluate("""() => { const { game } = window.__mahjiq;
            const free = game.tiles.filter(t => !t.removed && game.isFree(t.id));
            for (const x of free) for (const y of free)
              if (x.id < y.id && x.face.matchKey === y.face.matchKey) return [x.id, y.id];
            return null; }""")
        before = page.evaluate('window.__mahjiq.game.remaining')
        for tid in pair:
            cc = tile_center(page, tid)
            page.touchscreen.tap(cc['x'], cc['y'])
        page.wait_for_timeout(350)
        after = page.evaluate('window.__mahjiq.game.remaining')
        shown = page.text_content('#stat-remaining')
        check('Dokunarak eşleştirme taşları kaldırıyor ve sayaç güncelleniyor',
              after == before - 2 and shown == str(after), f'{before} → {after}, ekranda {shown}')

        # Yanlış eşleşme dokunuşla: farklı iki serbest taş
        wrong = page.evaluate("""() => { const { game } = window.__mahjiq;
            const free = game.tiles.filter(t => !t.removed && game.isFree(t.id));
            for (const x of free) for (const y of free)
              if (x.id !== y.id && x.face.matchKey !== y.face.matchKey) return [x.id, y.id];
            return null; }""")
        rem = page.evaluate('window.__mahjiq.game.remaining')
        for tid in wrong:
            cc = tile_center(page, tid)
            page.touchscreen.tap(cc['x'], cc['y'])
        check('Yanlış eşleşmede taş kaldırılmıyor, son dokunulan seçili kalıyor',
              page.evaluate('window.__mahjiq.game.remaining') == rem and page.evaluate('window.__mahjiq.game.selected') == wrong[1])

        # Yeni Oyun → onay penceresi → Evet → sıfırlanır
        page.tap('#btn-new')
        visible = page.is_visible('#confirm-new')
        page.tap('#confirm-yes')
        page.wait_for_timeout(100)
        check('Yeni Oyun onay soruyor ve oyunu sıfırlıyor',
              visible and page.text_content('#stat-remaining') == '144' and page.evaluate('window.__mahjiq.game.selected') is None)

        # ---------- 10. Kazanma ekranı (çözüm yolunu dokunarak oyna) ----------
        sol = page.evaluate('window.__mahjiq.game.solution')
        for a_id, b_id in sol:
            for tid in (a_id, b_id):
                cc = tile_center(page, tid)
                page.touchscreen.tap(cc['x'], cc['y'])
        page.wait_for_selector('#win:not([hidden])', timeout=3000)
        check('Bütün taşlar dokunarak kaldırılınca Kazanma ekranı açılıyor', page.is_visible('#win'))
        page.screenshot(path=os.path.join(OUT, 'kazanma.png'))

        # ---------- 11. Hamle kalmadı uyarısı ----------
        page.tap('#win-new')
        page.evaluate("""() => { const { game } = window.__mahjiq;
            const F = (k, v) => ({ kind: k, value: v, matchKey: k + '-' + v, label: k + v });
            game.loadTiles([
              { col: 10, row: 6, z: 0, face: F('dots', 1) }, { col: 10, row: 6, z: 1, face: F('dots', 1) },
              { col: 16, row: 6, z: 0, face: F('bamboo', 2) }, { col: 20, row: 6, z: 0, face: F('bamboo', 2) },
            ]); }""")
        for tid in (2, 3):
            cc = tile_center(page, tid)
            page.touchscreen.tap(cc['x'], cc['y'])
        page.wait_for_selector('#stuck:not([hidden])', timeout=3000)
        check('Hamle kalmadığında uyarı çıkıyor', page.is_visible('#stuck') and page.text_content('#stuck-left') == '2')
        page.screenshot(path=os.path.join(OUT, 'hamle-kalmadi.png'))
        ctx.close()

        run_stage2(browser)
        run_walnut(browser)
        run_stage21(browser)
        run_hint(browser)
        run_light(browser)
        browser.close()

    failed = [r for r in results if not r[1]]
    print(f'\nSonuç: {len(results) - len(failed)}/{len(results)} başarılı')
    return 1 if failed else 0


def run_stage2(browser):
    """Aşama 2: açılış/ana menü, animasyonlar ve hareket azaltma tercihi."""
    print('\nAşama 2 — Açılış ekranı ve ana menü')
    for name, w, h in [('iPhone yatay', 852, 393), ('iPhone dikey', 393, 852), ('iPad', 820, 1180)]:
        ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True)
        page = ctx.new_page()
        page.goto(URL)
        page.wait_for_function("document.querySelector('.splash-logo').complete")
        info = page.evaluate("""() => {
            const logo = document.querySelector('.splash-logo').getBoundingClientRect();
            const btn = document.querySelector('#btn-play').getBoundingClientRect();
            const img = document.querySelector('.splash-logo');
            return { visible: !document.querySelector('#splash').hidden, logoOk: img.naturalWidth > 0,
                     logoInView: logo.top >= 0 && logo.bottom <= innerHeight && logo.left >= 0 && logo.right <= innerWidth,
                     btnInView: btn.top >= 0 && btn.bottom <= innerHeight, btnH: btn.height, btnW: btn.width,
                     overflow: document.documentElement.scrollWidth > innerWidth };
        }""")
        check(f'{name}: açılışta MAHJIQ logosu ve Oyna düğmesi ekranda',
              info['visible'] and info['logoOk'] and info['logoInView'] and info['btnInView'] and not info['overflow'],
              f"Oyna {info['btnW']:.0f}×{info['btnH']:.0f} px")
        check(f'{name}: Oyna düğmesi büyük (en az 54 px yüksek, 200 px geniş)', info['btnH'] >= 54 and info['btnW'] >= 200)
        page.tap('#btn-play')
        page.wait_for_timeout(100)
        check(f'{name}: Oyna tek dokunuşla oyun masasına geçiyor',
              page.is_hidden('#splash') and page.evaluate("document.querySelectorAll('.tile').length") == 144)
        ctx.close()

    print('\nAşama 2 — Animasyonlar')
    ctx = browser.new_context(viewport={'width': 852, 'height': 393}, device_scale_factor=2, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(URL)
    page.tap('#btn-play')
    a = free_tile_center(page)
    page.touchscreen.tap(a['x'], a['y'])
    anim = page.evaluate(f"getComputedStyle(document.querySelector('.tile[data-id=\"{a['id']}\"]')).animationName")
    check('Seçilen taşta kısa vurgu animasyonu (pop) çalışıyor', anim == 'pop', anim)
    page.touchscreen.tap(a['x'], a['y'])
    pair = page.evaluate("""() => { const { game } = window.__mahjiq;
        const free = game.tiles.filter(t => !t.removed && game.isFree(t.id));
        for (const x of free) for (const y of free)
          if (x.id < y.id && x.face.matchKey === y.face.matchKey) return [x.id, y.id];
        return null; }""")
    for tid in pair:
        cc = tile_center(page, tid)
        page.touchscreen.tap(cc['x'], cc['y'])
    st = page.evaluate(f"""() => {{ const el = document.querySelector('.tile[data-id="{pair[0]}"]');
        const cs = getComputedStyle(el);
        return {{ sparks: document.querySelectorAll('.spark').length, pe: cs.pointerEvents,
                 dur: cs.transitionDuration }}; }}""")
    check('Eşleşmede yumuşak kaybolma efekti ve altın halka var; kaybolan taş dokunmayı engellemiyor',
          st['sparks'] == 2 and st['pe'] == 'none' and any(x.strip() not in ('0s', '') for x in st['dur'].split(',')), str(st))
    page.wait_for_timeout(600)
    check('Altın halka efektleri kendiliğinden temizleniyor', page.evaluate("document.querySelectorAll('.spark').length") == 0)
    # Animasyon sürerken hızlı oynama: 6 eşleşme art arda, hepsi kabul edilmeli
    before = page.evaluate('window.__mahjiq.game.remaining')
    for _ in range(6):
        pr = page.evaluate("""() => { const { game } = window.__mahjiq;
            const free = game.tiles.filter(t => !t.removed && game.isFree(t.id));
            for (const x of free) for (const y of free)
              if (x.id < y.id && x.face.matchKey === y.face.matchKey) return [x.id, y.id];
            return null; }""")
        if not pr:
            break
        for tid in pr:
            cc = tile_center(page, tid)
            page.touchscreen.tap(cc['x'], cc['y'])
    after = page.evaluate('window.__mahjiq.game.remaining')
    check('Animasyonlar hızlı dokunmayı yavaşlatmıyor (art arda eşleşmeler)', before - after >= 10, f'{before} → {after}')
    # Kazanma kutlaması
    page.tap('#btn-new')
    page.tap('#confirm-yes')
    page.evaluate("""() => { const g = window.__mahjiq.game; for (const [a, b] of g.solution) { g.tap(a); g.tap(b); } }""")
    page.wait_for_selector('#win:not([hidden])', timeout=3000)
    page.wait_for_timeout(200)
    conf = page.evaluate("""() => { const c = document.querySelector('#win .confetti');
        const p = document.querySelector('#win .panel');
        return { pieces: c ? c.children.length : 0, behindPanel: c ? (+getComputedStyle(c).zIndex < +getComputedStyle(p).zIndex) : false,
                 btn: document.elementFromPoint(...(r => [r.left + r.width / 2, r.top + r.height / 2])(document.querySelector('#win-new').getBoundingClientRect())).closest('button')?.id }; }""")
    check('Kazanınca sade konfeti kutlaması var, panelin arkasında kalıyor', conf['pieces'] > 0 and conf['behindPanel'], str(conf))
    check('Kutlama sırasında Yeni Oyun düğmesine dokunulabiliyor', conf['btn'] == 'win-new')
    page.wait_for_timeout(3700)
    check('Konfeti 4 saniye içinde temizleniyor', page.evaluate("document.querySelectorAll('.confetti').length") == 0)
    ctx.close()

    print('\nAşama 2 — Hareket azaltma tercihi (iPhone: Ayarlar › Erişilebilirlik › Hareket)')
    ctx = browser.new_context(viewport={'width': 852, 'height': 393}, device_scale_factor=2, has_touch=True,
                              is_mobile=True, reduced_motion='reduce')
    page = ctx.new_page()
    page.goto(URL)
    page.tap('#btn-play')
    a = free_tile_center(page)
    page.touchscreen.tap(a['x'], a['y'])
    rm = page.evaluate(f"""() => {{ const cs = getComputedStyle(document.querySelector('.tile[data-id="{a['id']}"]'));
        return {{ anim: cs.animationName, trans: cs.transitionDuration }}; }}""")
    check('Hareket azaltmada seçim animasyonu ve geçişler kapalı', rm['anim'] == 'none' and set(rm['trans'].replace(' ', '').split(',')) == {'0s'}, str(rm))
    check('Hareket azaltmada seçim vurgusu yine görünüyor', page.evaluate(f"document.querySelector('.tile[data-id=\"{a['id']}\"]').classList.contains('selected')"))
    page.touchscreen.tap(a['x'], a['y'])  # seçimi kaldır: çözüm yolu temiz başlasın
    page.evaluate("""() => { const g = window.__mahjiq.game; for (const [a, b] of g.solution) { g.tap(a); g.tap(b); } }""")
    page.wait_for_selector('#win:not([hidden])', timeout=3000)
    page.wait_for_timeout(200)
    check('Hareket azaltmada konfeti ve altın halka oluşturulmuyor',
          page.evaluate("document.querySelectorAll('.confetti, .spark').length") == 0 and page.is_visible('#win'))
    ctx.close()


def run_walnut(browser):
    """Aşama 2 revizyonu: Koyu Ceviz Masa — arka planlar, Bilgi penceresi, kazanma paneli."""
    print('\nAşama 3.2 — Aydınlık zemin (fotoğraf yok)')
    ctx = browser.new_context(viewport={'width': 852, 'height': 393}, device_scale_factor=2, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    images = []
    page.on('request', lambda r: images.append(r.url) if r.resource_type == 'image' else None)
    page.goto(URL)
    page.wait_for_timeout(500)
    info = page.evaluate("""async () => {
        const bgs = ['menu', 'game', 'victory'].map(n => getComputedStyle(document.querySelector('.bg-' + n)).backgroundImage);
        const sw = await fetch('sw.js').then(r => r.text());
        return { anyPhoto: bgs.some(b => b.includes('url(')), swHasBg: sw.includes('assets/bg/') }; }""")
    check('Ceviz fotoğrafları kaldırıldı: zeminler görsel dosyası yüklemiyor, önbellekte de yok',
          not info['anyPhoto'] and not info['swHasBg'] and not any('/assets/bg/' in u for u in images), str(info))
    print('\nAşama 2 (Ceviz) — Ana menü ve Nasıl Oynanır?')
    for name, w, h in [('iPhone yatay', 852, 393), ('iPad yatay', 1180, 820), ('iPad dikey', 820, 1180), ('iPhone dikey', 393, 852)]:
        c = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = c.new_page()
        pg.goto(URL)
        pg.wait_for_function("document.querySelector('.splash-logo').complete")
        r = pg.evaluate("""() => {
            const R = s => document.querySelector(s).getBoundingClientRect();
            const inView = b => b.left >= 0 && b.top >= 0 && b.right <= innerWidth && b.bottom <= innerHeight;
            const over = (a, b) => !(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top);
            const logo = R('.splash-logo'), play = R('#btn-play'), info = R('#btn-info');
            return { allIn: [logo, play, info].every(inView), noOverlap: !over(logo, play) && !over(play, info),
                     infoH: info.height, settings: !!document.querySelector('[aria-label*="Ayar"], #btn-settings') };
        }""")
        check(f'{name}: logo, Oyna ve Nasıl Oynanır? ekranda, birbirinin üstüne binmiyor',
              r['allIn'] and r['noOverlap'] and r['infoH'] >= 40, str(r))
        check(f'{name}: işlevsiz Ayarlar düğmesi yok', not r['settings'])
        c.close()
    page.tap('#btn-info')
    page.wait_for_timeout(100)
    txt = page.text_content('#info')
    check('Nasıl Oynanır? penceresi açılıyor, kurallar Türkçe',
          page.is_visible('#info') and 'Nasıl Oynanır?' in txt and 'sağ ya da sol yanı boşsa' in txt)
    page.tap('#info-close')
    page.wait_for_timeout(100)
    check('Tamam ile pencere kapanıyor, menü yerinde', page.is_hidden('#info') and page.is_visible('#splash'))

    print('\nAşama 2 (Ceviz) — Kazanma ekranı')
    for name, w, h in [('iPhone yatay', 852, 393), ('iPad yatay', 1180, 820), ('iPhone dikey', 393, 852)]:
        c = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True,
                                reduced_motion='reduce')
        pg = c.new_page()
        pg.goto(URL)
        pg.tap('#btn-play')
        pg.evaluate("""() => { const g = window.__mahjiq.game; for (const [a, b] of g.solution) { g.tap(a); g.tap(b); } }""")
        pg.wait_for_selector('#win:not([hidden])', timeout=3000)
        r = pg.evaluate("""() => {
            const p = document.querySelector('#win .panel');
            const tiles = [...p.querySelectorAll('.win-tiles .deco-tile')].map(e => e.getBoundingClientRect());
            const title = p.querySelector('.win-title').getBoundingClientRect();
            const all = [...tiles, title, p.getBoundingClientRect(), document.querySelector('#win-new').getBoundingClientRect()];
            return { tiles: tiles.length, title: p.querySelector('.win-title').textContent.trim(),
                     msg: p.querySelector('p').textContent.trim(), buttons: p.querySelectorAll('button').length,
                     clear: Math.max(...tiles.map(t => t.bottom)) <= title.top + 2,
                     inView: all.every(b => b.top >= 0 && b.bottom <= innerHeight && b.left >= 0 && b.right <= innerWidth) };
        }""")
        check(f'{name}: panelde üç taş, Tebrikler! ve mesaj; tek düğme (Yeni Oyun)',
              r['tiles'] == 3 and r['title'] == 'Tebrikler!' and r['msg'] == 'Bütün taşları kaldırdın.' and r['buttons'] == 1, str(r))
        check(f'{name}: taşlar başlığın üstüne binmiyor ve panel ekranda', r['clear'] and r['inView'], str(r))
        c.close()
    ctx.close()


def run_stage21(browser):
    """Aşama 2.1 rötuşları: menü boşluğu, oyun ekranı logosu, kazanma taşları."""
    print('\nAşama 2.1 — Rötuşlar')
    for name, w, h, logo in [('iPhone yatay', 852, 393, 38), ('iPad yatay', 1180, 820, 50), ('Android yatay', 915, 412, 38), ('iPhone dikey', 393, 852, 42)]:
        c = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = c.new_page()
        pg.goto(URL)
        pg.wait_for_function("document.querySelector('.splash-logo').complete")
        pg.wait_for_timeout(800)  # logonun 0,6 sn'lik açılış animasyonu bitsin
        m = pg.evaluate("""() => { const R = s => document.querySelector(s).getBoundingClientRect();
            const l = R('.splash-logo'), p = R('#btn-play'), i = R('#btn-info');
            return { logoPlay: p.top - l.bottom, playInfo: i.top - p.bottom,
                     centered: Math.abs((l.left + l.right) / 2 - innerWidth / 2) < 2 && Math.abs((p.left + p.right) / 2 - innerWidth / 2) < 2 }; }""")
        check(f'{name}: menüde logo ile Oyna arası daraldı (≤ 14 px), Oyna–Nasıl Oynanır? arası korundu, ortalı',
              0 <= m['logoPlay'] <= 14 and m['playInfo'] >= 12 and m['centered'], str({k: round(v) if isinstance(v, float) else v for k, v in m.items()}))
        pg.tap('#btn-play')
        g = pg.evaluate("""() => { const R = s => document.querySelector(s).getBoundingClientRect();
            const b = R('.brand'), st = R('.stat'), tb = R('.topbar');
            const tiles = [...document.querySelectorAll('.tile')].map(e => e.getBoundingClientRect());
            const over = (a, c) => !(a.right <= c.left || c.right <= a.left || a.bottom <= c.top || c.bottom <= a.top);
            return { size: Math.round(b.width), ratio: b.width / b.height, top: b.top, left: b.left, gapToStat: st.left - b.right,
                     bottomInBar: b.bottom <= tb.bottom + 0.5, hitsTile: tiles.some(t => over(b, t)) }; }""")
        check(f'{name}: oyun ekranı logosu {logo} px, oranı korunmuş, kenarlardan boşluklu',
              g['size'] == logo and abs(g['ratio'] - 1) < 0.01 and g['top'] >= 6 and g['left'] >= 10, str(g))
        check(f'{name}: logo sayaçlarla ve taşlarla çakışmıyor, üst çubuk dışına taşmıyor',
              g['gapToStat'] >= 8 and g['bottomInBar'] and not g['hitsTile'], str(g))
        c.close()

    for name, w, h in [('iPhone yatay', 852, 393), ('iPad yatay', 1180, 820)]:
        c = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True, reduced_motion='reduce')
        pg = c.new_page()
        pg.goto(URL)
        pg.tap('#btn-play')
        pg.evaluate("""() => { const g = window.__mahjiq.game; for (const [a, b] of g.solution) { g.tap(a); g.tap(b); } }""")
        pg.wait_for_selector('#win:not([hidden])', timeout=3000)
        r = pg.evaluate("""() => {
            const p = document.querySelector('#win .panel').getBoundingClientRect();
            const ts = [...document.querySelectorAll('.win-tiles .deco-tile')];
            const rs = ts.map(e => e.getBoundingClientRect());
            const shadow = getComputedStyle(document.querySelector('.win-tiles'), '::before');
            const z = ts.map(e => +getComputedStyle(e).zIndex);
            return { onEdge: rs.every(t => t.top < p.top && t.bottom > p.top),
                     overlap: rs[0].right > rs[1].left && rs[2].left < rs[1].right,
                     centerOnTop: z[1] > z[0] && z[1] > z[2],
                     contactShadow: shadow.content !== 'none' && shadow.backgroundImage.includes('radial-gradient') };
        }""")
        check(f'{name}: kazanma taşları panelin üst kenarına oturuyor, ortadaki üstte, temas gölgesi var',
              r['onEdge'] and r['overlap'] and r['centerOnTop'] and r['contactShadow'], str(r))
        pg.tap('#win-new')
        pg.wait_for_timeout(100)
        check(f'{name}: kazanma ekranındaki Yeni Oyun düğmesi çalışıyor',
              pg.is_hidden('#win') and pg.evaluate('window.__mahjiq.game.remaining') == 144)
        c.close()


def run_hint(browser):
    """Aşama 3.1 — İpucu sistemi arayüz testleri."""
    print('\nAşama 3.1 — İpucu')
    ctx = browser.new_context(viewport={'width': 852, 'height': 393}, device_scale_factor=2, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)
    page.tap('#btn-play')
    state = "() => { const g = window.__mahjiq.game; return JSON.stringify({ r: g.tiles.map(t => t.removed), s: g.selected, st: g.status, k: document.querySelector('#stat-remaining').textContent, m: document.querySelector('#stat-matches').textContent }); }"
    rings = """() => { const { game } = window.__mahjiq;
        const ids = [...document.querySelectorAll('.hint-ring')].map(r => +r.dataset.for);
        return { ids, free: ids.every(i => game.isFree(i)), same: ids.length === 2 && game.tiles[ids[0]].face.matchKey === game.tiles[ids[1]].face.matchKey,
                 anim: ids.length ? getComputedStyle(document.querySelector('.hint-ring')).animationName : null }; }"""
    before = page.evaluate(state)
    page.tap('#btn-hint')
    r = page.evaluate(rings)
    check('İpucu 1-3: yeni oyunda İpucu iki taşı vurguluyor; ikisi de serbest ve aynı türden', len(r['ids']) == 2 and r['free'] and r['same'], str(r))
    check('İpucu: vurgu yumuşak parlama animasyonuyla gösteriliyor, taşlar yerinden oynamıyor',
          r['anim'] == 'hint-pulse' and page.evaluate("""() => [...document.querySelectorAll('.hint-ring')].every(g => {
              const t = document.querySelector(`.tile[data-id="${g.dataset.for}"]`);
              return g.style.left === t.style.left && g.style.top === t.style.top && getComputedStyle(t).transform === 'none'; })"""))
    check('İpucu 5-6: ipucu taş sayısını, sayaçları, seçimi ve oyun durumunu değiştirmiyor', page.evaluate(state) == before)
    page.tap('#btn-hint')
    r2 = page.evaluate(rings)
    check('İpucu 7: aynı durumda tekrar basınca aynı çift', sorted(r2['ids']) == sorted(r['ids']), f"{r['ids']} / {r2['ids']}")
    page.wait_for_timeout(2300)
    check('İpucu 9: yaklaşık 2 saniye sonra vurgu kendiliğinden kalkıyor',
          page.evaluate("document.querySelectorAll('.hint-ring, .tile.hinted').length") == 0)
    # Seçim yapınca vurgu temizlenir
    page.tap('#btn-hint')
    a = free_tile_center(page)
    page.touchscreen.tap(a['x'], a['y'])
    check('İpucu 8: taş seçilince ipucu vurgusu hemen temizleniyor ve seçim normal çalışıyor',
          page.evaluate("document.querySelectorAll('.hint-ring').length") == 0 and page.evaluate('window.__mahjiq.game.selected') == a['id'])
    page.touchscreen.tap(a['x'], a['y'])  # seçimi kaldır
    # İpucunu izleyerek oyunu bitir (dokunarak), sonra kazanma ve Yeni Oyun
    for _ in range(80):
        page.tap('#btn-hint')
        ids = page.evaluate("[...document.querySelectorAll('.hint-ring')].map(r => +r.dataset.for)")
        if len(ids) != 2:
            break
        for tid in ids:
            c = tile_center(page, tid)
            page.touchscreen.tap(c['x'], c['y'])
    page.wait_for_selector('#win:not([hidden])', timeout=3000)
    check('İpucu 16: yalnızca ipuçlarını izleyerek (dokunarak) oyun kazanılıyor, kazanma ekranı açılıyor',
          page.evaluate('window.__mahjiq.game.remaining') == 0 and page.is_visible('#win'))
    page.evaluate("document.querySelector('#btn-hint').click()")
    check('İpucu 12: oyun bitince İpucu yeni hamle üretmiyor, mesaj da çıkmıyor',
          page.evaluate("document.querySelectorAll('.hint-ring').length") == 0 and page.is_hidden('#toast'))
    page.tap('#win-new')
    page.wait_for_timeout(100)
    page.tap('#btn-hint')
    check('İpucu 16: kazanmadan sonra Yeni Oyun çalışıyor, yeni oyunda ipucu yine çalışıyor',
          page.evaluate('window.__mahjiq.game.remaining') == 144 and page.evaluate("document.querySelectorAll('.hint-ring').length") == 2)
    # Hamle yokken
    page.evaluate("""() => { const g = window.__mahjiq.game; const F = (k, v) => ({ kind: k, value: v, matchKey: k + '-' + v, label: k + v });
        g.loadTiles([{ col: 10, row: 6, z: 0, face: F('dots', 1) }, { col: 10, row: 6, z: 1, face: F('dots', 1) }]); }""")
    page.tap('#btn-hint')
    page.wait_for_timeout(100)
    check('İpucu 11: hiç hamle yokken hata yok, Türkçe bilgi mesajı çıkıyor',
          page.is_visible('#toast') and page.text_content('#toast') == 'Şu anda eşleştirilebilecek taş bulunmuyor.' and not errors, str(errors))
    page.wait_for_timeout(2800)
    check('İpucu 11: bilgi mesajı birkaç saniye sonra kendiliğinden kapanıyor', page.is_hidden('#toast'))
    ctx.close()

    # Hareketi Azalt
    ctx = browser.new_context(viewport={'width': 852, 'height': 393}, device_scale_factor=2, has_touch=True, is_mobile=True, reduced_motion='reduce')
    page = ctx.new_page()
    page.goto(URL)
    page.tap('#btn-play')
    page.tap('#btn-hint')
    r = page.evaluate("""() => { const g = document.querySelector('.hint-ring'); return { n: document.querySelectorAll('.hint-ring').length, anim: g && getComputedStyle(g).animationName, op: g && getComputedStyle(g).opacity }; }""")
    check('İpucu 10: Hareketi Azalt açıkken vurgu animasyonsuz, sabit', r['n'] == 2 and r['anim'] == 'none' and r['op'] == '1', str(r))
    page.wait_for_timeout(2300)
    check('İpucu 10: Hareketi Azalt açıkken de vurgu ~2 sn sonra kalkıyor', page.evaluate("document.querySelectorAll('.hint-ring').length") == 0)
    ctx.close()

    # Yerleşim
    for name, w, h in [('iPhone yatay', 852, 393), ('iPad yatay', 1180, 820), ('Android yatay', 915, 412), ('iPhone dikey', 393, 852), ('iPhone SE dikey', 375, 667)]:
        c = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = c.new_page()
        pg.goto(URL)
        pg.tap('#btn-play')
        m = pg.evaluate("""() => {
            const els = ['.brand', '.stat:nth-child(1)', '.stat:nth-child(2)', '#btn-hint', '#btn-new'].map(s => document.querySelector(s).getBoundingClientRect());
            const over = (a, b) => !(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top);
            let ov = false; for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) if (over(els[i], els[j])) ov = true;
            const hb = els[3], nb = els[4];
            return { overlap: ov, inView: els.every(b => b.left >= 0 && b.right <= innerWidth && b.top >= 0),
                     hint: [Math.round(hb.width), Math.round(hb.height)], newBtn: [Math.round(nb.width), Math.round(nb.height)],
                     text: document.querySelector('#btn-hint').textContent.trim() }; }""")
        minh = 38 if h <= 480 else 44
        check(f'İpucu 13-14: {name} — İpucu, Yeni Oyun, sayaçlar ve logo çakışmıyor, hepsi ekranda',
              not m['overlap'] and m['inView'] and m['hint'][1] >= minh and m['newBtn'][1] >= minh and m['text'] == 'İpucu', str(m))
        c.close()

    # Çevrimdışı
    ctx = browser.new_context(viewport={'width': 852, 'height': 393}, device_scale_factor=2, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(URL)
    page.evaluate("async () => { await navigator.serviceWorker.ready; await new Promise(r => setTimeout(r, 800)); }")
    inCache = page.evaluate("async () => { const k = await caches.keys(); const c = await caches.open(k[0]); return !!(await c.match(new URL('src/engine/hint.js', location.href))); }")
    ctx.set_offline(True)
    page.reload()
    page.tap('#btn-play')
    page.tap('#btn-hint')
    check('İpucu 15: internet yokken (service worker önbelleğinden) İpucu çalışıyor',
          inCache and page.evaluate("document.querySelectorAll('.hint-ring').length") == 2)
    ctx.close()


def run_light(browser):
    """Aşama 3.2 — Aydınlık görünüm ve eski tablette akıcılık kuralları."""
    print('\nAşama 3.2 — Performans kuralları')
    ctx = browser.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1.5, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(URL)
    page.tap('#btn-play')
    r = page.evaluate("""() => {
        const blurOf = (sh) => (sh.match(/-?[\\d.]+px/g) || []).length;  // yardımcı (kullanılmıyor)
        const blurs = (sh) => sh === 'none' ? [] : sh.split(/,(?![^(]*\\))/).map(p => {
            const n = p.replace(/rgba?\\([^)]*\\)|#[0-9a-f]+/gi, '').trim().split(/\\s+/).filter(x => x.endsWith('px')).map(parseFloat);
            return n.length >= 3 ? n[2] : 0; });
        const tile = document.querySelector('.tile');
        const cs = getComputedStyle(tile);
        const after = getComputedStyle(tile, '::after');
        const face = getComputedStyle(tile.querySelector('.face'));
        return { tileBlur: Math.max(0, ...blurs(cs.boxShadow)), afterBlur: Math.max(0, ...blurs(after.boxShadow)),
                 faceIsImage: face.backgroundImage.startsWith('url("data:image/svg+xml'), svgInTiles: document.querySelectorAll('.tile svg').length,
                 filter: cs.filter }; }""")
    check('Oyun masasında bulanık gölge yok (taş ve seçim çerçevesi keskin kenarlı)', r['tileBlur'] == 0 and r['afterBlur'] == 0 and r['filter'] == 'none', str(r))
    check('Taş yüzleri hazır (önbellekli) görsel; taşların içinde SVG ağacı kurulmuyor', r['faceIsImage'] and r['svgInTiles'] == 0, str(r))
    same = page.evaluate("""() => { const before = [...document.querySelectorAll('.tile')];
        const keyOf = () => window.__mahjiq.game.tiles.map(t => t.face.matchKey).join();
        const k1 = keyOf(); window.__mahjiq.game.newGame(); const after = [...document.querySelectorAll('.tile')];
        return { reused: before.length === 144 && before.every((el, i) => el === after[i]), changed: keyOf() !== k1,
                 faces: after.every((el, i) => el.querySelector('.face').style.backgroundImage.length > 20),
                 allVisible: after.every(el => el.className === 'tile') }; }""")
    check('Yeni Oyun taşları yeniden yaratmıyor, mevcutları güncelliyor (yüzler ve durum doğru)',
          same['reused'] and same['changed'] and same['faces'] and same['allVisible'], str(same))
    # Yeni oyundan sonra da oyun doğru oynanıyor: çözüm yolu dokunarak oynanır
    sol = page.evaluate('window.__mahjiq.game.solution')
    for a_id, b_id in sol[:6]:
        for tid in (a_id, b_id):
            c = tile_center(page, tid)
            page.touchscreen.tap(c['x'], c['y'])
    page.wait_for_timeout(350)
    check('Yeniden kullanılan taşlarla dokunarak oynama doğru çalışıyor', page.evaluate('window.__mahjiq.game.remaining') == 132)
    check('Hız ölçer normalde görünmüyor', page.evaluate("document.querySelectorAll('.perf-meter').length") == 0)
    ctx.close()

    ctx = browser.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1.5, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(URL.replace('index.html', 'index.html?hiz'))
    page.tap('#btn-play')
    a = free_tile_center(page)
    page.touchscreen.tap(a['x'], a['y'])
    page.evaluate('window.__mahjiq.game.newGame()')
    page.wait_for_timeout(1300)
    txt = page.text_content('.perf-meter') or ''
    import re
    nums = re.findall(r'(\d+) ms', txt)
    check('?hiz ile hız ölçer açılıyor: dokunma, yeni oyun ve kare hızı ölçülüyor',
          'Dokunma:' in txt and 'Yeni oyun:' in txt and 'fps' in txt and len(nums) >= 3 and '–' not in txt.split('Kare')[0], txt.replace('\n', ' | '))
    ctx.close()


if __name__ == '__main__':
    sys.exit(run())
