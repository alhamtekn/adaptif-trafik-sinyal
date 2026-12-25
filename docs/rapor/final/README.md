# Final raporu

Teslim edilecek dosya: [final-rapor.pdf](final-rapor.pdf)

Metin `sablon.html` içindedir. Karşılaştırma tabloları `../22-aralik`, `../yon-histerezisi`, `../arac-uyarmali` ve bu klasördeki `gercek-kosular.csv` dosyalarından okunur; tabloları elle değiştirmeyin.

Bütün deney tabloları tek sayfada: [sonuclar.html](sonuclar.html). `gercek-kosular.csv` son sürümün, `gercek-kosular-k3-64.csv` önceki sınırın gerçek koşularıdır; `sinama-k3.csv` tohum 14–23 benzetimidir. Gerçek koşular SUMO çıktılarından `gercek_ozet.py` ile hesaplanır.

Yeniden üretmek için depo kökünde:

```
python docs/rapor/final/uret.py
```

Sonra oluşan `final-rapor.html` dosyasını Chrome'da açıp üstbilgi ve altbilgi kapalı olarak PDF'e yazdırın.
