# Sistem Mimarisi ve Veri Akışı — anlatım kılavuzu

> Diyagram: `docs/rapor/mimari-veri-akisi.svg`. Bu dosya **sunumda anlatman için** not; rapor metnini kendi cümlenle kur.

## Tek cümlelik özet
Sistem kapalı bir döngü: **ölçüm → analiz → karar → komut → yeni ölçüm.** Veriyi üreten/analiz eden katman ile kararı veren katman ayrıdır.

## Okları sırayla anlat (kutu = servis, ok = Kafka topic'i)
1. **sumo-bridge → `traffic-raw`**: SUMO'yu TraCI ile adımlar; her adım kavşak başına ölçümü (kuyruk, bekleme, hız, doluluk) yazar. TraCI'ye bağlanan tek servis budur.
2. **`traffic-raw` → spark (ANALİZ)**: Spark 24 sn'lik kayan pencerede göstergeleri hesaplar. **Karar vermez.**
3. **spark → `tls-metrics`** ve **spark → ClickHouse `tls_metrics`**: pencere göstergesini hem karar servisine yollar hem depolar.
4. **`tls-metrics` → decision-service (KARAR)**: eşik + histerezis + ardışık pencere + minimum kontrol aralığı kurallarıyla plan seçer (normal / ana öncelik / yan öncelik).
5. **decision-service → `signal-commands`** ve **decision-service → ClickHouse `decisions`**: komutu yayınlar, kararı kaydeder.
6. **`signal-commands` → sumo-bridge**: köprü yeni planı TraCI ile uygular.
7. **sumo-bridge → `control-applied` → spark → ClickHouse `control_applied`**: komutun uygulandığı an kaydedilir; uçtan uca gecikme buradan ölçülür.
8. **ClickHouse → Grafana**: canlı panolar depodan okur.

## Sunumda sorulursa — iki anahtar nokta
- **Neden analiz ve karar ayrı?** Ödev bu ayrımı istiyor: Spark yalnız hesaplar, kararı karar servisi verir. Eşiği/mantığı değiştirmek için Spark'a dokunmaya gerek yok.
- **`tls_metrics` neden ReplacingMergeTree?** Spark aynı pencereyi veri geldikçe birkaç kez yazar (`outputMode("update")`); tablo en son yazılanı tutar, sorguda `FINAL` bunun için.

## Nereye bakılır (kodda doğrula)
- `docker-compose.yml`: altı servis ve bağımlılıkları.
- `.env`: dört topic adı (`TOPIC_RAW/METRICS/COMMANDS/APPLIED`).
- `services/spark/metrics_job.py` baş kısmı: "Akış 1" ve "Akış 2" açıklaması.
- `services/decision/decision.py`: `TOPIC_METRICS` okur, `TOPIC_COMMANDS` yazar.
- `infra/clickhouse/init/01_schema.sql`: `tls_metrics` (ReplacingMergeTree), `decisions`, `control_applied`.
