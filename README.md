# Gerçek Zamanlı Büyük Veri Tabanlı Adaptif Trafik Sinyal Kontrol Sistemi

SUMO ile simüle edilen, birbirine bağlı 3 sinyalize kavşaktan gelen veriyi Kafka ve Spark Structured Streaming ile gerçek zamanlı işleyen bir sistem. Kavşaklardaki yoğunluk eşikleri aştığında sinyal planını otomatik olarak değiştirir. Sabit zamanlı kontrol ile adaptif kontrol aynı koşullarda karşılaştırılır.

## Mimari

```
sumo-bridge ──► [traffic-raw] ──► spark ──► ClickHouse ◄── Grafana
     ▲                              │
     │                              └──► [tls-metrics] ──► decision-service
     └──────────── [signal-commands] ◄──────────────────────────┘
                   [control-applied] ──► spark ──► ClickHouse (gecikme kayıtları)
```

| Servis | Görev |
|---|---|
| `sumo-bridge` | SUMO'yu TraCI ile adım adım çalıştırır, ölçümleri Kafka'ya yazar, gelen plan komutlarını uygular. TraCI'ye bağlanan tek servis budur. |
| `spark` | Pencere bazlı kavşak göstergelerini hesaplar: kuyruk, bekleme, hız, doluluk. Kontrol kararı vermez. |
| `decision-service` | Eşik, histerezis, ardışık pencere ve minimum kontrol aralığı kurallarına göre plan seçer. |
| `clickhouse` | Göstergeleri, kararları ve gecikme kayıtlarını saklar. |
| `grafana` | Canlı dashboard. |
| `kafka` | Servisler arası mesaj akışı (KRaft modu, tek düğüm). |

## Gereksinimler

- Docker Desktop (Windows'ta WSL 2 altyapısıyla). Bellek ayarı için `docs/RAM.md` dosyasına bakın.
- En az 8 GB RAM'in Docker'a ayrılabilmesi önerilir. Servislerin toplam bellek üst sınırı yaklaşık 5 GB.
- Deney analizi için Python 3.11+ ve `pip install sumolib pandas matplotlib`.

## Hızlı başlangıç

```bash
cp .env.example .env
docker compose up -d --build
```

- Grafana: http://localhost:3000 (kullanıcı/şifre: `admin` / `admin`)
- ClickHouse sorgu ekranı: http://localhost:8123/play (kullanıcı/şifre: `traffic` / `traffic`)
- Bilgisayardan Kafka'ya bağlanmak için: `localhost:29092`

`docker compose up` komutu `.env` dosyasındaki senaryoyu bir kez koşturur. Bridge koşu bitince kapanır, diğer servisler çalışmaya devam eder.

Tek bir koşuyu elle başlatmak için:

```bash
docker compose run --rm -e SCENARIO=surge -e CONTROL_MODE=adaptive -e SEED=1 -e RUN_ID=surge_adaptive_seed1 sumo-bridge
```

## Deneyler

```bash
docker compose up -d --build kafka clickhouse spark decision-service grafana
python scripts/run_experiments.py              # 4 senaryo x 2 mod x 3 tohum = 24 koşu
python scripts/analyze.py                      # results/comparison.csv ve fig_*.png
```

Her koşunun SUMO çıktıları (`tripinfo`, `summary`, `queue`) ve ayarları `results/<run_id>_*` dosyalarına kaydedilir. Trafik metrikleri Spark'tan değil, SUMO'nun kendi çıktılarından hesaplanır.

### Eşiklerin belirlenmesi

Eşikler, asıl deneylerden **önce**, normal senaryonun kuyruk dağılımından belirlenir:

```bash
python scripts/run_experiments.py --scenarios normal surge --modes fixed --seeds 1 2
docker compose run --rm --no-deps -v ./scripts:/scripts decision-service python /scripts/calibrate_thresholds.py --normal normal_fixed_seed1 normal_fixed_seed2 --surge surge_fixed_seed1 surge_fixed_seed2
```

Script, `high_enter` değerini normal trafiğin p95'i, `medium_enter` değerini p75'i olarak önerir. Çıkış eşikleri giriş değerinin yaklaşık %70'idir. Önerilen blok `config/config.yaml` dosyasına elle kopyalanır, ardından `docker compose restart decision-service` çalıştırılır. Yoğunluk dönemindeki medyan kuyruk önerilen eşiğin altında kalırsa script uyarı verir.

| Senaryo | Açıklama |
|---|---|
| `normal` | Temel talep |
| `surge` | Ana yönde 1200–2400 sn arası ani talep artışı |
| `side_surge` | Orta kavşakta yan yoldan yüksek katılım |
| `lane_closure` | Orta kesitte 900–2700 sn arası bir şerit kapanması |

## Yol ağı

`sumo/net/corridor.net.xml`, İzmit Gazi Mustafa Kemal Bulvarı'ndaki üç sinyalli kavşağın gerçek yol ağıdır: Kavaklar Caddesi (K1), Adnan Menderes Bulvarı (K2), Yahyakaptan (K3). OpenStreetMap verisinden üretildi ve depoda hazır gelir; projeyi çalıştırmak için ağ üretmeniz gerekmez.

Sistemi başka bir konuma taşımak için:

1. openstreetmap.org → Export ile bölgeyi indirip `sumo/net/map.osm` olarak kaydedin.
2. `docker compose run --rm --no-deps sumo-bridge sh /sumo/build_net_from_osm.sh`
3. Ağı `netedit` ile kontrol edin. Ardından `config/config.yaml` içinde şunları güncelleyin: `tls` eşlemesi, `main_edges`, senaryo olaylarındaki şerit ID'leri. Ayrıca `sumo/scenarios/*.rou.xml` içindeki edge ID'lerini değiştirin.
4. Sinyal programlarını yeniden üretin: `docker compose run --rm --no-deps sumo-bridge python /scripts/gen_tls_programs.py`

## Kontrol kuralı ve rapor

`config/config.yaml` içindeki varsayılan kural araç uyarmalı kontroldür: karar servisi yoğunluk düzeyine göre yeşilin alt ve üst sınırlarını seçer (`act_short`, `act_wide`), SUMO yeşili bu sınırlar içinde araca göre uzatır. İlk 24 koşudaki eşik kuralına dönüş, aynı dosyada `plan_for_level` altında açıklanır.

Final raporu: [docs/rapor/final/final-rapor.pdf](docs/rapor/final/final-rapor.pdf)

## Yapılandırma

- `.env`: servis adresleri, topic adları, Spark pencere süreleri, koşu parametreleri.
- `config/config.yaml`: kavşak eşlemesi, eşikler, histerezis, ardışık pencere sayısı, minimum kontrol aralığı, senaryolar.

Kodda gömülü (hard-coded) ayar yoktur.

## Klasör yapısı

```
config/            config.yaml
sumo/              ağ, sinyal programları, senaryolar, ağ üretim scriptleri
services/          sumo_bridge/, spark/, decision/
infra/             clickhouse/ (şema, düşük bellek ayarı), grafana/ (provisioning, dashboard)
scripts/           run_experiments.py, analyze.py, gen_tls_programs.py
results/           koşu çıktıları (git'e yalnızca özet CSV ve grafikler girer)
docs/              plan, mimari, RAM ayarları
```

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| `.sh` dosyası "no such file" hatası veriyor | Dosya CRLF satır sonlarıyla kaydedilmiş. `.gitattributes` LF zorunlu kılar; dosyayı yeniden checkout edin. |
| ClickHouse şeması güncellenmiyor | Init SQL yalnızca boş veri klasöründe çalışır. `docker compose down -v` komutu tüm veriyi silerek şemayı yeniden oluşturur. **Deney verisi de silinir**; önce `results/` ve ClickHouse verisinin artık gerekmediğinden emin olun. |
| Spark "falling behind" uyarısı | Başlangıçta normaldir. Sürekli görünüyorsa `.env` dosyasında `TRIGGER` değerini artırın. |
| Grafana panelleri boş | Önce üstteki "Koşu" seçicisinden bir koşu seçin, sonra zaman aralığını kontrol edin. |
| `kafka-init` servisi "Exited (0)" | Hata değil. Topic'leri bir kez oluşturup kapanır. |

### Kurulumda karşılaşılan sorunlar

Bu sorunlar projeyi iki farklı bilgisayarda (Windows ve macOS) kurarken gerçekten yaşandı.

**Her iki sistemde**

| Belirti | Neden | Çözüm |
|---|---|---|
| `docker compose up` "ports are not available ... 3000" hatası veriyor, diğer servisler başlamıyor | 3000 portunu başka bir program (genelde bir Node.js geliştirme sunucusu) kullanıyor. Compose ilk hatada durduğu için diğer servisler de başlatılmaz. | `.env` içinde `GRAFANA_PORT=3001` yapın; Grafana `http://localhost:3001` adresinde açılır. ClickHouse için aynı şekilde `CLICKHOUSE_HTTP_PORT`. |
| Grafana'da kuyruk grafiği çok dalgalı, plan kısa aralıklarla değişiyor | Eski bir `.env` dosyasında pencere hâlâ `WINDOW=12 seconds`. Pencere sinyal çevriminden (5 kat hızda 18 gerçek sn) kısa kalınca ölçüm ışığın fazını yansıtır. | `.env` dosyasını `.env.example`'dan yeniden kopyalayın: `WINDOW=24 seconds`, `SLIDE=6 seconds`. Pencere değişince eşikler de yeniden hesaplanmalı (bkz. "Eşiklerin belirlenmesi"). |
| Aynı `RUN_ID` ile ikinci koşuda uzun süre hiç komut gitmiyor | Karar servisi önceki koşunun planını ve plan değiştirme zamanını hatırlıyor. | Koşudan önce `docker compose restart decision-service`. |
| `git clone` "repository not found" veriyor | Depo gizli; giriş yapılmadan görünmez. | `gh auth login` ile GitHub'a giriş yapın, sonra klonlayın. `git push` şifre isterse normal şifre değil, GitHub'dan alınan bir personal access token girilir. |
| Commit'ler GitHub'da kişinin hesabına yazılmıyor | Yerel `git config user.email` GitHub hesabında doğrulanmış adresten farklı. | `git config user.name` ve `git config user.email` değerlerini GitHub hesabındakiyle aynı yapın. |

**Windows**

| Belirti | Neden | Çözüm |
|---|---|---|
| Bilgisayarın belleği boştayken bile dolu | WSL 2, sınır verilmezse RAM'in yaklaşık yarısını kullanır ve önbelleği geri vermez. | `docs/RAM.md` adımlarını uygulayın (`%UserProfile%\.wslconfig` içinde `memory=7GB`). |
| `.wslconfig` yazıldı ama `docker info` hâlâ eski bellek değerini gösteriyor | `docker info` değeri ayarı doğru yansıtmayabiliyor; ayrıca Docker Desktop açıkken yapılan `wsl --shutdown` sonrası Docker eski ayarla yeniden başlayabilir. | Önce Docker Desktop'tan **Quit**, sonra `wsl --shutdown`, sonra Docker'ı açın. Gerçek değeri bir konteynerden ölçün: `docker run --rm alpine head -1 /proc/meminfo` (7 GB sınırda yaklaşık 7100000 kB). |
| `Start-Process "C:\Program Files\Docker\..."` dosyayı bulamıyor | Docker Desktop kullanıcı klasörüne kurulmuş olabilir. | `Start-Process "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe"` ya da Başlat menüsünden açın. |
| `git diff`, `git log` boş ekranda kalıyor, komut satırı geri gelmiyor | Git çıktıyı sayfalayıcıda (`less`) açıyor; bazı terminallerde ekrana bir şey yazmıyor. | `q` tuşuna basın. Kalıcı çözüm: `git config --global core.pager ""`. |
| `git add` sırasında "CRLF will be replaced by LF" uyarısı | Windows satır sonları; `.gitattributes` depoda LF'ye çevirir. | Zararsızdır, bir şey yapmaya gerek yok. |

**macOS**

| Belirti | Neden | Çözüm |
|---|---|---|
| Windows için yazılmış komutlar çalışmıyor (`$HOME\Downloads\...`, `copy`) | macOS yolları `/` ile ayrılır, komutlar farklıdır. | `~/Downloads/...` biçiminde yazın; `copy .env.example .env` yerine `cp .env.example .env`. |
| "not a git repository" hatası | Komut depo klasörünün dışında çalıştırıldı. | Önce klasörü bulun: `find ~ -maxdepth 3 -type d -name "adaptif-trafik-sinyal"`, sonra `cd` ile girin. |
| Bellek ayarı nerede? | `.wslconfig` yalnız Windows içindir. | Docker Desktop → Settings → Resources → Memory: 6-7 GB. |

## Kullanılan üçüncü taraf yazılımlar

Eclipse SUMO, OpenStreetMap verisi (ODbL), Apache Kafka, Apache Spark, ClickHouse, Grafana ve grafana-clickhouse-datasource eklentisi, Docker Compose. Python kütüphaneleri: traci, sumolib, confluent-kafka, clickhouse-connect, PyYAML, pandas, matplotlib.
