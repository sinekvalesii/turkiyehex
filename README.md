# Türkiye Hex

Gerçek kamu verileriyle kurulmuş, tarayıcıda çalışan Türkiye strateji ve şehir kurma oyunu.

**Oyna:** https://sinekvalesii.github.io/turkiyehex/

Yapımcı: **selcukyus** (M. Selçuk)

## Oyun

- 5.098 altıgenlik Türkiye haritası, 2D ve 3D görünüm
- Bir ilin valisi olarak başla; ekipleri yürüt, proje kur, yılı bitir
- Şehir modu: yol, köprü, tünel, imar (konut, ticaret, sanayi), hizmetler, metro, trafik
- 4 rakip vali; komşu illeri ekonomik etki, halk oylaması, diplomasi veya hafif savaşla kat
- Gerçek verilere bağlı olay kartları: deprem, kuraklık, sel, orman yangını, göç
- Danışman önerileri, görev rehberi, hazır bütçe planları, geri alma
- Sentezlenmiş ses efektleri ve ortam sesi (sağ üstteki 🔊 ile kapatılır)
- 2026'dan başlar, 2076 sonrası sınırsız devam eder
- Telefon ve bilgisayarda çalışır, kurulum gerekmez

## Veri kaynakları

| Veri | Kaynak | Yıl |
|---|---|---|
| İl nüfusu | TÜİK ADNKS | 2025 |
| Kişi başı GSYH | TÜİK il bazında GSYH | 2024 |
| Rakım | NOAA ETOPO1, 10 açı-dakika (fatiando-data) | 2009 |
| Kıyı, göl, nehir, yol, il merkezi | Natural Earth 1:10m | 5.x |
| Diri faylar ve kayma hızı | GEM Global Active Faults Database | 2019 |
| Enerji santralleri | WRI Global Power Plant Database (Türkiye kapsamı kısmi) | 2021 |
| Havalimanları | OurAirports | 2026 |
| Üniversite sayıları | YÖK listesi (univeriler.com derlemesi) | 2025 |
| İl sınırları | cihadturhan/tr-geojson | — |

Deprem tehlikesi, fay verisinden türetilmiş bir oyun göstergesidir; resmî AFAD tehlike haritası değildir. Şehir haritalarındaki kıyı çizgileri yaklaşık 1 km hassasiyettedir, tepeler temsilidir.

## Dosyalar

- `index.html` — oyunun tamamı (tek dosya)
- `kaynak/sablon.html` — oyun kodu (veri yer tutucularıyla)
- `kaynak/veri/` — hazırlanmış harita ve şehir verisi
- `kaynak/arac/` — veriyi üreten Python betikleri

Üçüncü taraf: [three.js](https://threejs.org) (MIT lisansı) dosyaya gömülüdür.
