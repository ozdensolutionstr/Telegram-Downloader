#!/usr/bin/env python3
import os
import sys
import asyncio
import yt_dlp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from telegram.constants import ParseMode
import tempfile
import shutil
from datetime import datetime
import logging

# Logging ayarları
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot token'ı çevre değişkeninden al
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
# Admin kullanıcı ID'leri (isteğe bağlı)
ADMIN_IDS = []  # Örnek: [123456789, 987654321]

# Maksimum dosya boyutu (Telegram limiti: 2GB)
MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024  # 2GB

# Kullanıcı oturumları için geçici depolama
user_sessions = {}

# İstatistikler
stats = {
    'total_downloads': 0,
    'total_users': set(),
    'errors': 0
}

class VideoDownloader:
    def __init__(self):
        self.ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
    
    def get_video_info(self, url):
        """Video bilgilerini al"""
        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                return info
        except Exception as e:
            return None, str(e)
    
    def get_best_formats(self, formats):
        """En iyi formatları seç ve grupla"""
        quality_groups = {}
        
        for f in formats:
            if f.get('ext') == 'mp4' and f.get('vcodec') != 'none':
                height = f.get('height', 0)
                if height > 0:
                    if height not in quality_groups:
                        quality_groups[height] = []
                    quality_groups[height].append(f)
        
        best_formats = []
        for height, format_list in quality_groups.items():
            best = None
            for f in format_list:
                if 'avc1' in f.get('vcodec', '').lower():
                    best = f
                    break
            if not best:
                best = format_list[0]
            
            best['quality_label'] = f"{height}p"
            best['quality_order'] = height
            best_formats.append(best)
        
        best_formats.sort(key=lambda x: x['quality_order'], reverse=True)
        return best_formats
    
    async def download_video(self, url, format_choice, progress_callback=None):
        """Videoyu indir"""
        temp_dir = tempfile.mkdtemp()
        output_path = os.path.join(temp_dir, '%(title)s.%(ext)s')
        
        ydl_opts = {
            'format': format_choice,
            'outtmpl': output_path,
            'quiet': True,
            'no_warnings': True,
        }
        
        if progress_callback:
            ydl_opts['progress_hooks'] = [progress_callback]
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
                
                # Dosya uzantısını kontrol et
                if format_choice == "bestaudio/best":
                    # Ses dosyası için uzantıyı değiştir
                    base, _ = os.path.splitext(filename)
                    for ext in ['.mp3', '.m4a', '.opus', '.webm']:
                        if os.path.exists(base + ext):
                            filename = base + ext
                            break
                else:
                    # Video dosyası için uzantıyı kontrol et
                    if not os.path.exists(filename):
                        base, _ = os.path.splitext(filename)
                        for ext in ['.mp4', '.webm', '.mkv']:
                            if os.path.exists(base + ext):
                                filename = base + ext
                                break
                
                return filename, temp_dir, info
        except Exception as e:
            shutil.rmtree(temp_dir, ignore_errors=True)
            raise e

# Bot komutları
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot başlangıç komutu"""
    welcome_message = """
🎥 *YouTube Video İndirici Bot'a Hoş Geldiniz!*

Bu bot ile YouTube videolarını indirebilirsiniz.

*Kullanım:*
1. Bana bir YouTube linki gönderin
2. İstediğiniz kaliteyi seçin
3. Video/ses dosyanızı alın

*Komutlar:*
/start - Bu mesajı göster
/help - Yardım

*Not:* Maksimum dosya boyutu 2GB'dir.
    """
    await update.message.reply_text(welcome_message, parse_mode=ParseMode.MARKDOWN)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yardım komutu"""
    help_text = """
*Nasıl Kullanılır?*

1️⃣ YouTube video linkini kopyalayın
2️⃣ Linki bota gönderin
3️⃣ Kalite seçeneklerinden birini seçin
4️⃣ İndirme tamamlanınca dosya size gönderilecek

*Özellikler:*
• Farklı kalite seçenekleri (4K, 1080p, 720p, vb.)
• Sadece ses indirme
• Hızlı indirme
• Otomatik dosya gönderimi

*Limitler:*
• Maksimum dosya boyutu: 2GB
• Çok büyük videolar indirilemeyebilir
    """
    await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """İstatistikleri göster (sadece adminler için)"""
    user_id = update.effective_user.id
    
    if ADMIN_IDS and user_id not in ADMIN_IDS:
        await update.message.reply_text("❌ Bu komutu kullanma yetkiniz yok.")
        return
    
    stats_text = f"""
📊 *Bot İstatistikleri*

👥 Toplam kullanıcı: {len(stats['total_users'])}
📥 Toplam indirme: {stats['total_downloads']}
❌ Toplam hata: {stats['errors']}
🟢 Bot durumu: Aktif
    """
    await update.message.reply_text(stats_text, parse_mode=ParseMode.MARKDOWN)

async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """URL mesajlarını işle"""
    url = update.message.text.strip()
    user_id = update.effective_user.id
    
    # Kullanıcıyı istatistiklere ekle
    stats['total_users'].add(user_id)
    
    # YouTube URL kontrolü
    if not any(domain in url for domain in ['youtube.com', 'youtu.be']):
        await update.message.reply_text("❌ Lütfen geçerli bir YouTube linki gönderin.")
        return
    
    # İşleniyor mesajı
    processing_msg = await update.message.reply_text("🔍 Video bilgileri alınıyor...")
    
    # Video bilgilerini al
    downloader = VideoDownloader()
    info = downloader.get_video_info(url)
    
    if isinstance(info, tuple):
        await processing_msg.edit_text(f"❌ Hata: {info[1]}")
        return
    
    if not info:
        await processing_msg.edit_text("❌ Video bilgileri alınamadı.")
        return
    
    # Video bilgilerini sakla
    user_sessions[user_id] = {
        'url': url,
        'info': info,
        'downloader': downloader
    }
    
    # Video bilgilerini göster
    title = info.get('title', 'Bilinmeyen')
    duration = info.get('duration', 0)
    uploader = info.get('uploader', 'Bilinmeyen')
    
    video_info_text = f"""
📹 *Video Bilgileri*

*Başlık:* {title}
*Kanal:* {uploader}
*Süre:* {duration // 60}:{duration % 60:02d} dakika
    """
    
    # Formatları al
    formats = info.get('formats', [])
    best_formats = downloader.get_best_formats(formats)
    
    # Inline keyboard oluştur
    keyboard = []
    
    # Sadece ses seçeneği
    keyboard.append([InlineKeyboardButton("🎵 Sadece Ses (MP3)", callback_data="format_audio")])
    
    # Video formatları
    for i, f in enumerate(best_formats[:5]):  # En fazla 5 format göster
        quality = f.get('quality_label', 'N/A')
        filesize = f.get('filesize', 0)
        
        if quality == '2160p':
            quality_display = '4K'
            emoji = '🎬'
        elif quality == '1080p':
            quality_display = 'Full HD'
            emoji = '🎥'
        elif quality == '720p':
            quality_display = 'HD'
            emoji = '📹'
        else:
            quality_display = quality
            emoji = '📱'
        
        if filesize:
            size_mb = filesize / 1024 / 1024
            size_gb = size_mb / 1024
            
            # Boyut gösterimi
            if size_gb >= 1:
                size_text = f"{size_gb:.1f}GB"
            else:
                size_text = f"{size_mb:.0f}MB"
            
            if filesize > MAX_FILE_SIZE:
                button_text = f"{emoji} {quality_display} ({size_text}) ⚠️"
            else:
                button_text = f"{emoji} {quality_display} ({size_text})"
        else:
            button_text = f"{emoji} {quality_display}"
        
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f"format_{i}")])
    
    # İptal butonu
    keyboard.append([InlineKeyboardButton("❌ İptal", callback_data="cancel")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await processing_msg.edit_text(
        video_info_text + "\n*Lütfen bir kalite seçin:*",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=reply_markup
    )

async def handle_format_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Format seçimini işle"""
    query = update.callback_query
    user_id = update.effective_user.id
    
    await query.answer()
    
    if query.data == "cancel":
        await query.edit_message_text("❌ İşlem iptal edildi.")
        if user_id in user_sessions:
            del user_sessions[user_id]
        return
    
    if user_id not in user_sessions:
        await query.edit_message_text("❌ Oturum süresi doldu. Lütfen tekrar deneyin.")
        return
    
    session = user_sessions[user_id]
    downloader = session['downloader']
    info = session['info']
    url = session['url']
    
    # İndirme başlatılıyor mesajı
    await query.edit_message_text("⏳ İndirme başlatılıyor...")
    
    # Format seçimini belirle
    if query.data == "format_audio":
        format_choice = "bestaudio/best"
        is_audio = True
    else:
        format_index = int(query.data.split('_')[1])
        formats = info.get('formats', [])
        best_formats = downloader.get_best_formats(formats)
        
        if format_index >= len(best_formats):
            await query.edit_message_text("❌ Geçersiz format seçimi.")
            return
        
        selected_format = best_formats[format_index]
        format_id = selected_format.get('format_id')
        
        # Ses kontrolü
        if selected_format.get('acodec') == 'none':
            format_choice = f"{format_id}+bestaudio[ext=m4a]/bestaudio/best"
        else:
            format_choice = format_id
        is_audio = False
    
    # Progress callback
    last_update_time = {'time': 0}
    
    async def progress_callback(d):
        if d['status'] == 'downloading':
            current_time = datetime.now().timestamp()
            # Her 2 saniyede bir güncelle
            if current_time - last_update_time['time'] > 2:
                percent = d.get('_percent_str', 'N/A')
                speed = d.get('_speed_str', 'N/A')
                eta = d.get('_eta_str', 'N/A')
                
                progress_text = f"""
⏬ *İndiriliyor...*

İlerleme: {percent}
Hız: {speed}
Kalan süre: {eta}
                """
                try:
                    await query.edit_message_text(progress_text, parse_mode=ParseMode.MARKDOWN)
                    last_update_time['time'] = current_time
                except:
                    pass
    
    try:
        # Videoyu indir
        filename, temp_dir, download_info = await downloader.download_video(
            url, format_choice, progress_callback
        )
        
        # Dosya boyutunu kontrol et
        file_size = os.path.getsize(filename)
        
        if file_size > MAX_FILE_SIZE:
            file_size_gb = file_size / 1024 / 1024 / 1024
            max_size_gb = MAX_FILE_SIZE / 1024 / 1024 / 1024
            await query.edit_message_text(
                f"❌ Dosya çok büyük ({file_size_gb:.2f}GB). "
                f"Telegram limiti: {max_size_gb:.0f}GB"
            )
            shutil.rmtree(temp_dir, ignore_errors=True)
            return
        
        # Dosyayı gönder
        await query.edit_message_text("📤 Dosya gönderiliyor...")
        
        title = download_info.get('title', 'Video')
        
        with open(filename, 'rb') as f:
            if is_audio:
                await context.bot.send_audio(
                    chat_id=query.message.chat_id,
                    audio=f,
                    title=title,
                    performer=download_info.get('uploader', 'Unknown'),
                    duration=download_info.get('duration', 0),
                    caption=f"🎵 {title}"
                )
            else:
                await context.bot.send_video(
                    chat_id=query.message.chat_id,
                    video=f,
                    duration=download_info.get('duration', 0),
                    caption=f"🎥 {title}",
                    supports_streaming=True
                )
        
        await query.edit_message_text("✅ İndirme tamamlandı!")
        
        # İstatistikleri güncelle
        stats['total_downloads'] += 1
        
        # Temizlik
        shutil.rmtree(temp_dir, ignore_errors=True)
        
    except Exception as e:
        await query.edit_message_text(f"❌ Hata oluştu: {str(e)}")
        stats['errors'] += 1
        logger.error(f"Download error for user {user_id}: {str(e)}")
        if 'temp_dir' in locals():
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    finally:
        # Oturumu temizle
        if user_id in user_sessions:
            del user_sessions[user_id]

def main():
    """Bot'u başlat"""
    # Bot token kontrolü
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ Lütfen BOT_TOKEN değişkenini ayarlayın!")
        print("1. @BotFather'dan yeni bir bot oluşturun")
        print("2. Token'ı kopyalayın")
        print("3. BOT_TOKEN = 'your_token_here' şeklinde değiştirin")
        sys.exit(1)
    
    # Application oluştur
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Komut handler'ları
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats_command))
    
    # Mesaj handler'ı (URL'ler için)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))
    
    # Callback query handler'ı (buton tıklamaları için)
    application.add_handler(CallbackQueryHandler(handle_format_selection))
    
    # Bot'u başlat
    print("✅ Bot başlatılıyor...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main() 