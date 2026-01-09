# Telegram YouTube İndirici Bot

Bu proje, YouTube videolarını Telegram üzerinden indirmenizi sağlayan bir bottur. Kullanıcılar bir YouTube linki gönderir, istedikleri kaliteyi seçer ve bot videoyu veya sesi indirip geri gönderir.

## Özellikler

- **Video ve Ses İndirme:** YouTube videolarını farklı kalitelerde (4K, 1080p, 720p vb.) veya sadece ses (MP3) olarak indirebilirsiniz.
- **Kalite Seçimi:** Bot, videonun mevcut tüm formatlarını listeler ve size en iyi seçenekleri sunar.
- **Hızlı ve Verimli:** İndirme işlemleri `yt-dlp` kütüphanesi ile optimize edilmiştir.
- **Kolay Kullanım:** Basit ve kullanıcı dostu bir arayüze sahiptir. Sadece linki gönderin ve kaliteyi seçin.
- **İstatistikler:** Botun toplam indirme sayısı, kullanıcı sayısı gibi temel istatistiklerini (admin yetkisiyle) görebilirsiniz.

## Kurulum ve Çalıştırma

Projeyi yerel makinenizde çalıştırmak için aşağıdaki adımları izleyin:

1. **Projeyi Klonlayın:**
   ```bash
   git clone https://github.com/ozdensolutionstr/Telegram-Downloader.git
   cd Telegram-Downloader
   ```

2. **Gerekli Kütüphaneleri Yükleyin:**
   Python 3.7+ sürümünün yüklü olduğundan emin olun.
   ```bash
   pip install -r requirements.txt
   ```

3. **Bot Token'ını Ayarlayın:**
   - Telegram'da [@BotFather](https://t.me/BotFather) ile yeni bir bot oluşturun ve size verilen token'ı kopyalayın.
   - `telegram_bot.py` dosyasını açın ve `BOT_TOKEN` değişkenine kendi token'ınızı yapıştırın.
     ```python
     # Dosyanın başındaki bu satırı düzenleyin
     BOT_TOKEN = "BURAYA_KENDI_TOKENINIZI_YAZIN"
     ```

4. **Bot'u Çalıştırın:**
   ```bash
   python telegram_bot.py
   ```

Bot başarıyla başlatıldığında konsolda "✅ Bot başlatılıyor..." mesajını göreceksiniz. Artık botunuzu Telegram'da kullanabilirsiniz.

## Katkıda Bulunma

Katkılarınız için projemizi "fork"layabilir ve "pull request" gönderebilirsiniz. Her türlü geri bildirim ve iyileştirme önerisine açığız.

## Lisans

Bu proje MIT Lisansı altında lisanslanmıştır. Daha fazla bilgi için `LICENSE` dosyasına göz atın.
