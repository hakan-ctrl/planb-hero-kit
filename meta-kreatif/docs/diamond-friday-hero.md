# Zen Diamond Friday hero — reçete eki (bkz. kasim-1-11-packshot.md)

## Zen Diamond Friday hero (12 Kas 2026)
- Kaynak: Sahip'in "Diamond_Friday_Hero.xlsx" dosyasındaki "Seçilen ürünler" sayfası (6 ürün): 3000954669 Safir Sonsuzluk Kolye, 3000954677 Safir Küpe, 3002127334 Su Yolu Bileklik, 3000756508 Tektaş Kolye, 3000954646 Safir Yüzük, 3001240190 Baget Kolye.
- Sahip: "1-11 badge i olmayacak. son 30 günün en düşük fiyatı yazsın bantta" → Zen Kasım packshot şablonu (bordo saten plaka), 1-11 badge'i yok, `rozet: son30`. Fiyat/eski fiyat sitedeki ürün bloğundan (12 Kas).
- Container sıfırlanmıştı: kit Diamond Generator `sistem/kit` parçalarından + `kasim_packshot` ekinden geri kuruldu (asset id'leri `Artifact read path=<id>` ile tek tek iner).
- Kolye zinciri: `kolye_zincir_uzat.py <is_klasoru> <ad>` (yeni yazıldı; Kasım'daki kural): zincir ürün kutusundan kadraj tepesine kolların eğimiyle uzar, tepede %18'e silikleşir, yazı satırlarında ek %35 kısılır, yazı piksellerinin altında kalır; aynı katman videolara ffmpeg overlay ile basılır. Orijinaller `teslim/df/<kod>/_orj/`.
- Videolarda piksel oranı 1:1 kontrol edildi (Kasım Zen videolarındaki 47:40 / 175:134 SAR hatası bu üretimde yok).
- Teslim: sohbette ürün ürün + `ZEN_DiamondFriday_Hero_2026-11-12.zip` (ürün klasörü > statik/ + video/).
