import os
import urllib.request
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
import google.generativeai as genai
from kokoro_onnx import Kokoro
import soundfile as sf

# --- تحميل ملفات الموديل ---
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"

model_path = "kokoro-v1.0.onnx"
voices_path = "voices-v1.0.bin"

if not os.path.exists(model_path):
    print("Downloading model...")
    urllib.request.urlretrieve(MODEL_URL, model_path)

if not os.path.exists(voices_path):
    print("Downloading voices...")
    urllib.request.urlretrieve(VOICES_URL, voices_path)

print("All systems ready!")

# جلب المفاتيح
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

genai.configure(api_key=GEMINI_API_KEY)
model_gemini = genai.GenerativeModel('gemini-1.5-flash')
kokoro = Kokoro(model_path, voices_path)

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        voice_file = await context.bot.get_file(update.message.voice.file_id)
        await voice_file.download_to_drive("user_voice.ogg")

        sample_file = genai.upload_file(path="user_voice.ogg")
        prompt = "You are Bella, a friendly English tutor. Listen to this audio, fix mistakes, and reply naturally."
        response = model_gemini.generate_content([prompt, sample_file])
        bot_text = response.text

        samples, sample_rate = kokoro.create(bot_text, voice="af_bella", speed=1.0, lang="en-us")
        sf.write("reply.wav", samples, sample_rate)

        await update.message.reply_text(f"🤖 {bot_text}")
        with open("reply.wav", 'rb') as audio:
            await update.message.reply_voice(voice=audio)
            
    except Exception as e:
        print(f"Error: {e}")
        await update.message.reply_text("I'm sorry, can you try saying that again?")

if __name__ == '__main__':
    print("Bot is starting...")
    
    # نستخدم محرك طلبات مختلف قليلاً لتجاوز قيود الشبكة
    from telegram.request import HTTPXRequest
    
    proxy_request = HTTPXRequest(
        connection_pool_size=20, 
        read_timeout=20, 
        write_timeout=20, 
        connect_timeout=20
    )
    
    application = (
        Application.builder()
        .token(TELEGRAM_TOKEN)
        .request(proxy_request)
        .get_updates_request(proxy_request)
        .build()
    )
    
    application.add_handler(MessageHandler(filters.VOICE, handle_voice))
    
    print("Connecting to Telegram...")
    application.run_polling(drop_pending_updates=True)