# MAHJIQ

Ücretsiz, reklamsız, üyeliksiz bir **Mahjong Solitaire** oyunu.
Telefon, tablet ve tarayıcıda çalışır; ana ekrana eklenebilir (PWA) ve internet olmadan da açılır.

**Canlı adres (yayına alındığında):** https://ncg0659.github.io/mahjiq/

## Nasıl oynanır?

- Aynı iki taşa dokun → ikisi de kalkar.
- Bir taş ancak **üstünde taş yoksa** ve **sağ ya da sol yanı boşsa** seçilebilir.
- Çiçek taşları kendi aralarında, mevsim taşları kendi aralarında eşleşir.
- Bütün taşları kaldırınca kazanırsın.
- Taşların sol üst köşesindeki küçük işaret taşı tanımayı kolaylaştırır
  (rakam; rüzgârlarda D/G/B/K = Doğu/Güney/Batı/Kuzey).

## Durum

**Aşama 1 — Temel oyun** (tamamlandı, yayında)

- Klasik 144 taşlık Kaplumbağa dizilimi
- Standart taş dağılımı (bambu, daire, karakter, rüzgâr, ejderha, çiçek, mevsim)
- Her dağıtım **çözülebilir**: üretici bir çözüm yolu bulur ve bu yolu oyun kurallarıyla baştan oynatarak doğrular
- Yeni Oyun, Kalan Taş, Kullanılabilir Eşleşme sayısı, Kazanma ekranı, Hamle Kalmadı uyarısı

**Aşama 2 — Görsel kalite: Koyu Ceviz Masa** (tamamlandı, yayında)

- Gerçekçi ceviz masa arka planları (ana menü, oyun, kazanma) — `assets/bg/`
- Fildişi/seramik taşlar, yeşil taban, sol üstten gelen ışıkla tutarlı gölgeler
- Ana menü: MAHJIQ logosu, kırmızı Oyna düğmesi, "Nasıl Oynanır?" penceresi
- Kazanma ekranı: krem panel, üç taş, Tebrikler!, kırmızı Yeni Oyun
- Seçim, eşleşme ve kazanma animasyonları; "Hareketi Azalt" ayarına uyum
- Taş boyutları ve dokunma alanları Aşama 1 ile birebir aynı (testle korunuyor)

**Aşama 3.2 — Aydınlık görünüm ve tablet performansı** (ilk taslak, onay bekliyor)

- Koyu ceviz masa ve arka plan fotoğrafları kaldırıldı; açık krem, ferah, yüksek kontrastlı görünüm
- Eski tabletler için: oyun masasında bulanık gölge ve filtre yok, taş yüzleri önbellekli görsel,
  Yeni Oyun'da taşlar yeniden yaratılmıyor, dokunuşta zorla yeniden ölçme (reflow) yok
- Gizli hız ölçer: adresin sonuna `?hiz` ekleyin (dokunma gecikmesi, yeni oyun süresi, kare hızı)

**Aşama 3.1 — İpucu** (önizlemede, onay bekliyor)

- Üst çubukta İpucu düğmesi: eşleşebilecek iki serbest taş ~2 saniye altın çerçeveyle gösterilir
- İpucu oyunu değiştirmez (taş kaldırmaz, sayaçlara dokunmaz); sınırsız ve ücretsiz
- Algoritma oyunun sonuna kadar bir çözüm yolu arar; bulursa ilk hamlesini gösterir (çözüm garantili),
  bulamazsa geçerli bir çift gösterir ama garanti iddia etmez — ayrıntı: `src/engine/hint.js`

## Proje yapısı

```
index.html              Oyun sayfası
css/style.css           Görünüm
src/main.js             Uygulama girişi (motoru ve arayüzü bağlar)
src/engine/             Oyun motoru — DOM'dan bağımsız, saf JavaScript
  tiles.js              Taş seti ve eşleşme kuralı
  layouts/turtle.js     Kaplumbağa dizilimi (koordinat + katman)
  board.js              Serbestlik ve eşleşme hesapları
  generator.js          Çözülebilir dağıtım üretici + doğrulayıcı
  hint.js               İpucu: geçerli çift + sınırlı çözüm araması
  game.js               Merkezi oyun durumu
  rng.js                Tohumlu rastgele sayı üreteci
src/ui/                 Arayüz
  boardView.js          Masa çizimi, ölçekleme, dokunma
  faces.js              Taş yüzleri (özgün SVG çizimler)
assets/brand/original/  Orijinal marka görselleri (değiştirilmez)
assets/icons/           Uygulama ikonları (orijinalden boyutlandırılmış)
tools/make_icons.py     İkonları orijinalden yeniden üretir
manifest.webmanifest    PWA bilgileri
sw.js                   Çevrimdışı çalışma
tests/                  Otomatik testler
```

Dış kütüphane, derleme adımı veya font dosyası yoktur. Çince karakterler cihazın kendi sistem fontuyla gösterilir.

## Yerelde çalıştırma

```bash
python3 -m http.server 8080
# Tarayıcıda: http://localhost:8080
```

(Dosyayı doğrudan çift tıklayarak açmak çalışmaz; tarayıcılar modülleri yerel sunucu üzerinden yükler.)

## Testler

```bash
npm test                     # Oyun motoru testleri (Node 20+, bağımlılık yok)
python3 tests/ui/test_ui.py  # Tarayıcı testleri (sunucu açıkken; Python Playwright gerekir)
```

Her `main` güncellemesinde GitHub Actions iki test grubunu da otomatik çalıştırır.

## Lisans

Lisans henüz belirlenmedi. Bu yüzden şimdilik tüm hakları saklıdır.
