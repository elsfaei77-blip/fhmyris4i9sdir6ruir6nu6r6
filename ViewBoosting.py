import os
import re
import json
import time
import uuid
import random
import secrets
import logging
import threading
import binascii
import requests
from concurrent.futures import ThreadPoolExecutor
from user_agent import generate_user_agent
from telebot import TeleBot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import SignerPy

# إعدادات البوت والقنوات
BOT_TOKEN = '8440854485:AAFA6n4Z4mohUaJsylBk9lSWLWscqJuMI1s'
CHANNEL_USERNAME =  "@CLOVRTOOLS"  # ← غيّره لاسم قناتك في تيليجرام
YOUTUBE_LINK = "https://www.youtube.com/channel/UCj7TtZr6-7ViVvzVCt0U5SA"  # ← غيّره لرابط قناتك في يوتيوب

bot = TeleBot(BOT_TOKEN)
MODEL, BRAND, BUILD = "SM-A127F", "samsung", "RP1A.200720.011"

stopped = True
repeat_thread = None
MAX_THREADS = 385

# التحقق من الاشتراك في تيليجرام
def is_user_subscribed(user_id):
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ["member", "creator", "administrator"]
    except Exception:
        return False

def build_common_params():
    ts = int(time.time())
    return {
        "device_id":        str(random.randint(10**17, 10**19)),
        "iid":              str(random.randint(10**17, 10**19)),
        "openudid":         binascii.hexlify(os.urandom(8)).decode(),
        "cdid":             str(uuid.uuid4()),
        "app_name":         "musical_ly",
        "version_code":     "390603",
        "version_name":     "39.6.3",
        "app_version":      "39.6.3",
        "manifest_version_code": "2023906030",
        "update_version_code":   "2023906030",
        "ab_version":            "39.6.3",
        "resolution":            "1080*2220",
        "dpi":                   "440",
        "device_platform":       "android",
        "device_type":           MODEL,
        "device_brand":          BRAND,
        "os_api":                "30",
        "os_version":             "11",
        "os":                     "android",
        "host_abi":               "arm64-v8a",
        "language":               "ar",
        "locale":                 "ar",
        "region":                 "EG",
        "current_region":         "YE",
        "sys_region":             "EG",
        "carrier_region":         "YE",
        "residence":              "YE",
        "app_language":           "ar",
        "app_type":               "normal",
        "channel":                "googleplay",
        "aid":                    "1233",
        "ts":                   str(ts),
        "_rticket":            str(ts * 1000),
    }

class ChyooView:
    def __init__(self, sessionid, video_id):
        self.sessionid = sessionid
        self.video_id = video_id
        self.csrf = secrets.token_hex(16)
        self.cookies = {
            'sessionid': sessionid,
            'sid_tt': sessionid,
            'passport_csrf_token': self.csrf,
            'passport_csrf_token_default': self.csrf,
        }
        self.headers = {
            'User-Agent': f'com.tiktok.lite.go/390054 (Linux; U; Android 13; en_GB; {MODEL}; Build/{BUILD};tt-ok/3.12.13.34-ul)',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        }

    def boost_view(self):
        params = build_common_params()
        params.update({
            'play_delta': '1',
            'stats_channel': 'play',
            'item_id': self.video_id,
        })
        sig = SignerPy.sign(params=params, cookie=self.cookies)
        hdr = self.headers.copy()
        hdr['x-tt-passport-csrf-token'] = self.csrf
        hdr.update(sig)
        hdr['Cookie'] = '; '.join(f'{k}={v}' for k, v in self.cookies.items())

        try:
            url = 'https://api16-core-c-alisg.tiktokv.com/aweme/v1/aweme/stats/'
            requests.post(url, params=params, headers=hdr, cookies=self.cookies)
        except Exception:
            pass

def extract_video_id(url):
    try:
        r = requests.get(url, headers={"User-Agent": generate_user_agent()}, timeout=10)
        html = r.text
        sigi = re.search(r'id="SIGI_STATE">(.*?)</script>', html)
        if sigi:
            try:
                data = json.loads(sigi.group(1))
                items = data.get('ItemModule', {})
                for vid, val in items.items():
                    if val.get('authorId'):
                        return vid
            except json.JSONDecodeError:
                logging.warning("❌ JSON decode error in SIGI_STATE")

        vid_match = re.search(r'"video":\{"id":"(\d+)"', html)
        aid_match = re.search(r'"author":\{"id":"(\d+)"', html)
        if vid_match and aid_match:
            return vid_match.group(1)
    except Exception as e:
        logging.warning(f"❌ extract_video_data error: {e}")
    return None

def repeat_boost(video_id):
    global stopped
    while not stopped:
        if not os.path.exists("sessions.txt"):
            return
        sessions = [s.strip() for s in open("sessions.txt") if s.strip()]
        with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
            for sess in sessions:
                if stopped:
                    break
                executor.submit(ChyooView(sess, video_id).boost_view)


@bot.message_handler(commands=['start'])
def start_handler(message):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔗 اشترك في قناة تيليجرام", url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}"))
    markup.add(InlineKeyboardButton("▶️ اشترك في قناة اليوتيوب", url=YOUTUBE_LINK))
    markup.add(InlineKeyboardButton("✅ تم الاشتراك", callback_data="check_sub"))
    bot.send_message(
        message.chat.id,
        "📢 للاستخدام، الرجاء الاشتراك في القنوات التالية ثم الضغط على (✅ تم الاشتراك):",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def check_sub(call):
    bot.answer_callback_query(call.id, "⏳ جارٍ التحقق من الاشتراك...")

    if not is_user_subscribed(call.from_user.id):
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🔗 اشترك في قناة تيليجرام", url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}"))
        markup.add(InlineKeyboardButton("▶️ اشترك في قناة اليوتيوب", url=YOUTUBE_LINK))
        markup.add(InlineKeyboardButton("✅ تم الاشتراك", callback_data="check_sub"))
        bot.edit_message_text(
            "🚫 لم يتم التحقق من اشتراكك.\n\n📢 الرجاء الاشتراك أولاً ثم الضغط على (✅ تم الاشتراك):",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )
        return

    bot.edit_message_text("✅ تم التحقق من الاشتراك بنجاح! أرسل الآن رابط فيديو TikTok.", call.message.chat.id, call.message.message_id)

@bot.message_handler(func=lambda m: "tiktok.com" in m.text)
def handle_video(message):
    global stopped, repeat_thread

    if not is_user_subscribed(message.from_user.id):
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🔗 اشترك في قناة تيليجرام", url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}"))
        markup.add(InlineKeyboardButton("▶️ اشترك في قناة اليوتيوب", url=YOUTUBE_LINK))
        markup.add(InlineKeyboardButton("✅ تم الاشتراك", callback_data="check_sub"))
        bot.send_message(message.chat.id, "📛 لا يمكنك استخدام البوت قبل الاشتراك في القنوات.", reply_markup=markup)
        return

    video_id = extract_video_id(message.text)
    if not video_id:
        bot.reply_to(message, "❌ لم أتمكن من استخراج ID الفيديو.")
        return
    if not os.path.exists("sessions.txt"):
        bot.reply_to(message, "❌ ملف الجلسات sessions.txt غير موجود.")
        return

    stopped = False
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🛑 إيقاف", callback_data="stop"))

    bot.send_message(message.chat.id, "🚀 بدأ إرسال المشاهدات للفيديو بنجاح!", reply_markup=markup)

    repeat_thread = threading.Thread(target=repeat_boost, args=(video_id,), daemon=True)
    repeat_thread.start()

@bot.callback_query_handler(func=lambda call: call.data == "stop")
def stop_callback(call):
    global stopped
    stopped = True
    bot.answer_callback_query(call.id, "🛑 تم إيقاف البوت.")
    bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id)
    bot.send_message(call.message.chat.id, "✅ تم إيقاف التفاعل بنجاح.")

if __name__ == "__main__":
    while True:
        try:
            bot.polling(non_stop=True, timeout=30)
        except Exception as e:
            logging.error(f"❌ خطأ في البوت الرئيسي: {e}")
