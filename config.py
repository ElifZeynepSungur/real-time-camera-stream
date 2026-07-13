# Uygulama ayarları (tek yerden yönetim)

# Kamera cihaz indeksi (dahili kamera genelde 0)
CAMERA_INDEX = 0

# Yakalama çözünürlüğü
FRAME_WIDTH = 640
FRAME_HEIGHT = 360

# Sunucunun hedeflediği gönderim hızı (frame/saniye)
TARGET_FPS = 25

# JPEG sıkıştırma kalitesi (0-100). Düşük değer = daha az gecikme, daha düşük kalite
JPEG_QUALITY = 35

# Darboğaz ölçümü: kamera okuma / JPEG encode / WebSocket gönderme sürelerini logla
LOG_TIMING = True

# Zamanlama loglarını kaç saniyede bir (ortalama olarak) yazdıralım.
# 30 FPS'te her kareyi ayrı basmak konsolu boğacağı için periyodik ortalama basıyoruz.
TIMING_LOG_INTERVAL = 1.0
