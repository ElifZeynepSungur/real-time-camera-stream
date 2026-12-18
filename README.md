<div align="center">

# 🎥 Gerçek Zamanlı Kamera Yayını

**Web kamerasındaki görüntüyü tarayıcıya düşük gecikmeyle aktaran ve bu gecikmeyi canlı ölçen izleme paneli**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![WebSocket](https://img.shields.io/badge/WebSocket-ikili%20mesaj-6E40C9)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?logo=opencv&logoColor=white)

<img src="docs/panel.gif" width="860" alt="Kamera izleme paneli: solda canlı görüntü, sağda durum, FPS, ağ gidiş-dönüş süresi, video gecikmesi ve çözünürlük kartları">

<sub>Ekran görüntüsünde web kamerası yerine döngüde oynatılan bir trafik videosu kullanıldı.</sub>

</div>

## Ne yapıyor?

Sunucu kameradan sürekli kare okur, her kareyi JPEG olarak sıkıştırır ve tek bir WebSocket bağlantısıyla tarayıcıya gönderir. Panel görüntüyü gösterirken yayının ne kadar sağlıklı olduğunu da beş kartta canlı tutar:

| Kart | Ne gösterir? |
|---|---|
| 🟢 **Status** | Bağlantı durumu; bağlantı koparsa panel 1 saniye sonra kendiliğinden yeniden bağlanır |
| ⚡ **FPS** | Tarayıcıda saniyede gösterilen kare sayısı |
| 🌐 **Network RTT** | Tarayıcı ile sunucu arasındaki gidiş-dönüş süresi |
| ⏱ **Video Delay** | Karenin kamerada yakalandığı an ile ekranda gösterildiği an arasındaki gerçek gecikme |
| 📷 **Resolution** | Yayının çözünürlüğü |

## Gecikmeyi düşük tutan tasarım

- **Yalnızca en güncel kare:** Kamera ayrı bir iş parçacığında (thread) okunur ve bellekte yalnızca son kare tutulur. Ağ yavaşlarsa eski kareler kuyrukta birikmez, eskileri atlanır; gecikme zamanla büyümez.
- **Aynı kare iki kez gönderilmez:** Her karenin zaman damgası kontrol edilir; yeni kare yoksa sunucu bekler.
- **Tek bağlantı, ikili mesaj:** Her mesaj `4 bayt başlık uzunluğu + JSON başlık (zaman damgası, çözünürlük) + JPEG` biçimindedir. Görüntü base64'e çevrilmediği için mesajlar küçük kalır.
- **Ayarlanabilir sıkıştırma:** JPEG kalitesi `config.py` içinden değiştirilir; düşük kalite daha az veri ve daha az gecikme demektir.
- **Darboğaz ölçümü:** Sunucu, kamera okuma, JPEG sıkıştırma ve gönderme sürelerinin ortalamasını her saniye günlüğe yazar. Gecikmenin hangi adımda oluştuğu böylece görülür.

## Video gecikmesi nasıl ölçülüyor?

Kare kameradan sunucunun saatine göre damgalanır, ekranda ise tarayıcının saatiyle gösterilir. İki saat birbirini tutmayabileceği için panel her 2 saniyede bir saat eşitlemesi yapar:

```text
tarayıcı ──ping (t0)──▶ sunucu          t0: tarayıcının gönderme anı
tarayıcı ◀──pong (t1)── sunucu          t1: sunucunun cevap anı
                                        t2: tarayıcının cevabı aldığı an

saat farkı  = t1 − (t0 + t2) / 2
RTT         = t2 − t0
gecikme     = (şimdi + saat farkı) − karenin zaman damgası
```

Değerler ani sıçramalarla oynamasın diye üstel ortalamayla yumuşatılır (yeni ölçümün ağırlığı %10).

## Kurulum

```bash
git clone https://github.com/ElifZeynepSungur/real-time-camera-stream.git
cd real-time-camera-stream
python -m venv .venv
.venv\Scripts\activate            # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt

uvicorn app:app --host 0.0.0.0 --port 8000
```

Tarayıcıda <http://localhost:8000> adresini açın. Aynı ağdaki başka bir cihazdan izlemek için `localhost` yerine bilgisayarın yerel IP adresini yazın.

## Ayarlar

Bütün ayarlar [`config.py`](config.py) dosyasında:

| Ayar | Varsayılan | Açıklama |
|---|---|---|
| `CAMERA_INDEX` | `0` | Kullanılacak kamera (dahili kamera genelde 0) |
| `FRAME_WIDTH` × `FRAME_HEIGHT` | `640 × 360` | Yakalama çözünürlüğü |
| `TARGET_FPS` | `25` | Kameradan istenen kare hızı |
| `JPEG_QUALITY` | `35` | 0–100 arası sıkıştırma kalitesi |
| `LOG_TIMING` | `True` | Okuma / sıkıştırma / gönderme sürelerini günlüğe yaz |
| `TIMING_LOG_INTERVAL` | `1.0` | Süre ortalamalarının kaç saniyede bir yazılacağı |

## Proje yapısı

```text
app.py               FastAPI uygulaması: sayfa, /ws yayın ucu, /health
camera.py            Kamerayı ayrı thread'de okuyup en güncel kareyi tutan sınıf
config.py            Ayarlar
templates/index.html Panel sayfası
static/script.js     WebSocket istemcisi, saat eşitleme ve istatistikler
static/style.css     Panel tasarımı
```

## Sınırlamalar

- Panel `ws://` ile bağlanır; HTTPS arkasında yayınlanacaksa `wss://` kullanılacak şekilde güncellenmesi gerekir.
- Kimlik doğrulama yoktur; sunucuya erişebilen herkes yayını izleyebilir. Yalnızca güvenilir ağlarda çalıştırın.
- Tek kamera desteklenir; bütün izleyiciler aynı yayını görür.
