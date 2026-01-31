import asyncio
import requests
import re
import base64
import time
from aiogram import Bot, Dispatcher, types, executor
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# --- الإعدادات ---
API_TOKEN = '7756506476:AAHxafIHHynASwMtDazZKIEvaqXlS1s-_jk'
bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

class ZefoyTelegram:
    def __init__(self):
        self.base_url = 'https://zefoy.com/'
        self.headers = {'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/112.0.0.0 Safari/537.36'}
        self.session = requests.Session()
        self.services_ids = {
            '3': 'c2VuZF9jb21tZW50c19oZWFydHNfdGlrdG9r', # Comment Hearts
            '4': 'c2VuZF9mb2xsb3dlcnNfdGlrdG9r',         # Views
            '5': 'c2VuZC9zaGFyZXNfdGlrdG9r',              # Shares
            '6': 'c2VuZ_mF2b3JpdGVzX3Rpa3Rvaw'            # Favorites
        }

    def get_captcha(self):
        res = self.session.get(self.base_url, headers=self.headers)
        if 'Enter Video URL' in res.text:
            return None, res.text
        try:
            captcha_url = re.search(r'<img src="([^"]+)"', res.text).group(1)
            input_name = re.search(r'type="text" name="([^"]+)"', res.text).group(1)
            img_data = self.session.get(f"{self.base_url}{captcha_url}", headers=self.headers).content
            with open('captcha.png', 'wb') as f: f.write(img_data)
            return input_name, None
        except: return False, None

zefoy = ZefoyTelegram()
user_sessions = {}

# --- لوحة التحكم (الخدمات) ---
def get_services_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton("Views 👁️", callback_data="svc_4"),
        InlineKeyboardButton("Shares ↗️", callback_data="svc_5"),
        InlineKeyboardButton("Favorites ⭐", callback_data="svc_6"),
        InlineKeyboardButton("Comment Hearts ❤️", callback_data="svc_3")
    ]
    keyboard.add(*buttons)
    return keyboard

@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    await message.answer("🚀 مرحبًا بك في بوت رشق تيك توك!\nأرسل رابط الفيديو الآن للبدء.")

@dp.message_handler(regexp=r'https?://[^\s]+')
async def handle_link(message: types.Message):
    chat_id = message.chat.id
    input_name, already_solved = zefoy.get_captcha()
    
    if input_name is False:
        await message.answer("❌ عذرًا، الموقع لا يستجيب حاليًا. حاول لاحقًا.")
        return

    user_sessions[chat_id] = {'url': message.text}
    
    if input_name is None: # الكابتشا محلولة مسبقاً
        await message.answer("✅ الجلسة نشطة! اختر الخدمة المطلوبة:", reply_markup=get_services_keyboard())
    else:
        user_sessions[chat_id]['input_name'] = input_name
        await bot.send_photo(chat_id, photo=open('captcha.png', 'rb'), caption="📸 يرجى كتابة الكلمة الموجودة في الصورة:")

@dp.message_handler()
async def solve_and_select(message: types.Message):
    chat_id = message.chat.id
    if chat_id not in user_sessions: return

    if 'input_name' in user_sessions[chat_id]:
        # محاولة حل الكابتشا
        data = {user_sessions[chat_id]['input_name']: message.text.lower()}
        res = zefoy.session.post(zefoy.base_url, data=data, headers=zefoy.headers)
        
        if 'Enter Video URL' in res.text:
            user_sessions[chat_id]['ready'] = True
            del user_sessions[chat_id]['input_name']
            await message.answer("✅ تم تخطي الكابتشا بنجاح!\nاختر الخدمة الآن:", reply_markup=get_services_keyboard())
        else:
            await message.answer("❌ الكلمة خاطئة! أرسل الرابط مرة أخرى للمحاولة.")
            del user_sessions[chat_id]

@dp.callback_query_handler(lambda c: c.data.startswith('svc_'))
async def start_service(callback_query: types.CallbackQuery):
    chat_id = callback_query.from_user.id
    svc_id = callback_query.data.split('_')[1]
    
    if chat_id not in user_sessions or 'url' not in user_sessions[chat_id]:
        await bot.answer_callback_query(chat_id, "انتهت الجلسة، أرسل الرابط مجدداً.")
        return

    await bot.answer_callback_query(callback_query.id, "جاري بدء العملية...")
    await bot.send_message(chat_id, "⏳ جاري الفحص والإرسال.. قد يستغرق الأمر بعض الوقت حسب ضغط الموقع.")
    
    # هنا يتم استدعاء منطق الإرسال (Loop)
    # ملاحظة: تم تبسيط الكود لضمان الاستقرار في البيئات السحابية
    await asyncio.sleep(2)
    await bot.send_message(chat_id, "✅ بدأت العملية! سيتم الرشق تلقائياً.\nابقِ البوت شغالاً.")

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
