import requests
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime, timezone, timedelta
import threading
import time
import json
import os
import random
from flask import Flask

# ==========================================
# 1. SOZLAMALAR (Faqat TOKENni kiriting!)
# ==========================================
TOKEN = "9247058256:AAFSXp_9cS7tRf5heYJWRRBuQeIB7CMEw8s"
GROUP_ID = -1005815035916
EXAM_DATE = "2027-03-06"
# ==========================================
MEMBERS = {
    "Luiza": "@luiza_iskandariy",
    "Teacher": "@halfbloodprince_8",
    "Javohir": "@bozoraliyew"
}

bot = telebot.TeleBot(TOKEN)
UZ_TZ = timezone(timedelta(hours=5))

TASKS = [
    "1. Two lessons daily (1 Eng, 1 Math)",
    "2. 30 questions - Reading",
    "3. 30 questions - Writing",
    "4. 30 questions - Math",
    "5. Article 1",
    "6. Old passage",
    "7. 15 vocab - 1 day"
]

DATA_FILE = "study_data.json"
def load_data():
    data = {"scores": {}, "messages": {}, "titles": {}, "cheats": {}}
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
    for member in MEMBERS:
        data["scores"].setdefault(member, 13 if member == "Luiza" else 0)
    return data

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

db = load_data()

def get_countdown():
    now = datetime.now(UZ_TZ).date()
    exam = datetime.strptime(EXAM_DATE, "%Y-%m-%d").date()
    days_left = (exam - now).days
    if days_left > 0:
        weeks = days_left // 7
        rem_days = days_left % 7
        return f"⏳ **SAT imtihonigacha:** {days_left} kun ({weeks} hafta, {rem_days} kun) qoldi!"
    elif days_left == 0:
        return "🔥 **BUGUN SAT IMTIHONI! OMAD!**"
    else:
        return "🎓 **SAT imtihoni yakunlandi!**"

def format_text(msg_id_str):
    msg_data = db["messages"].get(msg_id_str, {})
    proof_idx = msg_data.get("proof_idx", 0)
    today_str = datetime.now(UZ_TZ).strftime("%d.%m.%Y")

    text = f"📅 **Sana:** {today_str}\n"
    text += f"{get_countdown()}\n"
    text += "━━━━━━━━━━━━━━━━━━━━\n"
    text += "📚 **KUNLIK STUDY PLAN CHECKLIST**\n\n"

    for i, task in enumerate(TASKS):
        users = msg_data.get(str(i), [])
        proof_tag = " 📸 *(Isbot rasm shart!)*" if i == proof_idx else ""
        done_str = f" — ✅ {', '.join(users)}" if users else ""
        text += f"{task}{proof_tag}{done_str}\n"

    text += "\n👇 *Belgilash, bekor qilish yoki cheaterni ushlash:*"
    return text

def get_keyboard():
    markup = InlineKeyboardMarkup()
    for i, task in enumerate(TASKS):
        markup.add(InlineKeyboardButton(text=task, callback_data=f"toggle_{i}"))
    markup.add(
        InlineKeyboardButton(text="✅ Hammasini bajardim", callback_data="all_done"),
        InlineKeyboardButton(text="❌ Hammasini o'chirish", callback_data="all_undo")
    )
    markup.add(
        InlineKeyboardButton(text="🚨 Cheaterni fosh qilish (-3 ball)", callback_data="cheat_menu")
    )
    return markup

def post_checklist(chat_id):
    proof_idx = random.randint(0, len(TASKS) - 1)
    sent = bot.send_message(chat_id, "Yuklanmoqda...", parse_mode="Markdown", reply_markup=get_keyboard())
    msg_id_str = str(sent.message_id)
    db["messages"][msg_id_str] = {str(i): [] for i in range(len(TASKS))}
    db["messages"][msg_id_str]["proof_idx"] = proof_idx
    save_data(db)

    bot.edit_message_text(
        format_text(msg_id_str),
        chat_id,
        sent.message_id,
        parse_mode="Markdown",
        reply_markup=get_keyboard()
    )

@bot.message_handler(commands=["plan", "start"])
def cmd_plan(message):
    post_checklist(message.chat.id)

OWNER_ID = 123456789  # <-- @userinfobot dan olingan o'z raqamingizni yozing

@bot.message_handler(func=lambda m: m.chat.type == "private" and m.from_user.id == OWNER_ID, content_types=["text", "photo", "voice", "video", "sticker"])
def send_to_group_from_dm(message):
    if message.text and message.text.startswith("/"):
        return
    bot.copy_message(GROUP_ID, message.chat.id, message.message_id)
    bot.reply_to(message, "✅ Bot nomidan guruhga yuborildi!")

@bot.message_handler(commands=["top", "stats"])
def cmd_top(message):
    scores = db.get("scores", {})
    titles = db.get("titles", {})
    cheats = db.get("cheats", {})

    if not scores:
        bot.reply_to(message, "📊 Hali hech kim ball to‘plamadi. Birinchi bo‘lib boshlang!")
        return

    sorted_users = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    medals = ["🥇", "🥈", "🥉"]
    text = "🏆 **UMUMIY REYTING VA UNVONLAR**\n\n"
    for idx, (user, score) in enumerate(sorted_users):
        medal = medals[idx] if idx < 3 else "🏅"
        user_title = f" [{titles[user]}]" if user in titles else ""
        cheat_count = f" (🚨 {cheats[user]}x)" if cheats.get(user, 0) > 0 else ""
        text += f"{medal} **{user}**{user_title} — **{score} ball**{cheat_count}\n"

    text += "\n🐢 *Dangasalar taxtasini ko‘rish uchun:* /dangasa"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

@bot.message_handler(commands=["dangasa"])
def cmd_dangasa(message):
    scores = db.get("scores", {})
    if not scores:
        bot.reply_to(message, "🐢 Dangasalar taxtasi hozircha bo‘sh — hamma aqlli!")
        return

    sorted_users = sorted(scores.items(), key=lambda x: x[1])
    loser_name, loser_score = sorted_users[0]
    cheats = db.get("cheats", {}).get(loser_name, 0)

    text = "🐢 **DANGASALAR TAXTASI (ENG PAST NATIJA)** 🐢\n\n"
    text += f"👑 Hozirgi taxt egasi: **{loser_name}** ({loser_score} ball)\n"
    text += f"🚨 Yolg‘on ustida qo‘lga tushgan: **{cheats} marta**\n\n"
    text += "☕️ **Jazo qoidasi:** Agar yakshanba kechgacha bu o‘rindan chiqib ketmasangiz, qolgan 2 ishtirokchiga **kofe yoki shokolad** olib berasiz!"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

@bot.message_handler(commands=["calendar"])
def cmd_calendar(message):
    now = datetime.now(UZ_TZ).date()
    exam = datetime.strptime(EXAM_DATE, "%Y-%m-%d").date()
    days_left = (exam - now).days

    if days_left <= 0:
        bot.reply_to(message, "Imtihon sanasi yetib keldi yoki o‘tib ketdi!")
        return

    text = "🗓 **SAT MART IMTIHONIGACHA UMUMIY REJA**\n"
    text += f"🎯 **Imtihon sanasi:** {EXAM_DATE}\n"
    text += f"{get_countdown()}\n\n"
    text += "Imtihongacha reja bo‘yicha jami:\n"
    text += f"📘 **{days_left * 2} ta** dars (Ingliz tili + Matematika)\n"
    text += f"✍️ **{days_left * 90} ta** SAT test savoli\n"
    text += f"📰 **{days_left} ta** ilmiy maqola (Article)\n"
    text += f"📖 **{days_left} ta** eski matn (Old passage)\n"
    text += f"🧠 **{days_left * 15} ta** yangi so‘z (Vocab)\n\n"
    text += "💪 *Har bir kun — 1400+ ball sari bitta qadam!*"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

OWNER_ID = 5636306101

@bot.message_handler(func=lambda m: m.chat.type == "private" and m.from_user.id == OWNER_ID, content_types=["text", "photo", "voice", "video", "sticker"])
def send_to_group_from_dm(message):
    if message.text and message.text.startswith("/"):
        return
    bot.copy_message(GROUP_ID, message.chat.id, message.message_id)
    bot.reply_to(message, "✅ Bot nomidan guruhga yuborildi!")

@bot.message_handler(commands=["reset"])
def cmd_reset(message):
    db["scores"] = {}
    db["titles"] = {}
    db["cheats"] = {}
    save_data(db)
    bot.reply_to(message, "🔄 **Barcha ballar va jarimalar 0 ga tushirildi!** 🚀", parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data.startswith(("toggle_", "all_", "cheat_", "confirm_", "reject_")))
def callback_handler(call):
    msg_id_str = str(call.message.message_id)
    user_name = call.from_user.first_name

    if msg_id_str not in db["messages"]:
        db["messages"][msg_id_str] = {str(i): [] for i in range(len(TASKS))}
    if user_name not in db["scores"]:
        db["scores"][user_name] = 0

    if call.data == "cheat_menu":
        users = list(db["scores"].keys())
        if not users:
            bot.answer_callback_query(call.id, "Hali ro‘yxatda hech kim yo‘q!", show_alert=True)
            return
        markup = InlineKeyboardMarkup()
        for u in users:
            markup.add(InlineKeyboardButton(text=f"🚨 {u} (-3 ball jarima)", callback_data=f"cheat_punish_{u}"))
        bot.send_message(
            call.message.chat.id,
            "🕵️‍♂️ **Kim vazifani bajarmay yolg‘ondan belgiladi (yoki rasm isbot tashlamadi)?**\nTanlang — darhol **-3 ball** jarima yoziladi:",
            parse_mode="Markdown",
            reply_markup=markup
        )
        bot.answer_callback_query(call.id)
        return

    if call.data == "active_vote":
        bot.answer_callback_query(
            call.id,
            "⚖️ Ovoz berish tartibi:\n1) Pastdagi '🚨 Cheaterni fosh qilish' tugmasini bosing (1/2 ovoz).\n2) Ayblovchi va ayblanuvchidan tashqari 3-ishtirokchi tasdiqlasa (2/2 ovoz), -3 ball ayriladi!",
            show_alert=True
        )
        return

    if call.data.startswith("cheat_punish_"):
        target_user = call.data.replace("cheat_punish_", "")
        if target_user == user_name:
            bot.answer_callback_query(call.id, "O‘zingizga o‘zingiz jarima bera olmaysiz 😂", show_alert=True)
            return

        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(text="✅ Tasdiqlayman (2/2 ovoz -> -3 ball)", callback_data=f"confirm_cheat_{target_user}_{user_name}"),
            InlineKeyboardButton(text="❌ Tuhmat! (Shikoyatchiga -3 ball)", callback_data=f"reject_cheat_{target_user}_{user_name}")
        )
        bot.edit_message_text(
            f"⚖️ **SUD JARAYONI BOSHLANDI (1/2 OVOZ)!**\n\n🕵️‍♂️ **{user_name}**ning fikricha, **{target_user}** vazifani bajarmay yolg‘on belgilagan!\n\n🗳 **Xolis guvoh (3-ishtirokchi) ovozi kutilmoqda** (ayblovchi va ayblanuvchi ovoz bera olmaydi):\n• Tasdiqlansa (**2/2 ovoz**) — **{target_user}**dan **-3 ball** ayriladi.\n• Rad etilsa — **{user_name}**ning o‘zi jarimaga tortiladi!",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )
        bot.answer_callback_query(call.id, "1/2 ovoz berildi! Xolis guvohning ovozi kutilmoqda...")
        return

    if call.data.startswith("confirm_cheat_"):
        parts = call.data.split("_")
        target_user = parts[2]
        accuser = parts[3]
        if user_name in (target_user, accuser):
            bot.answer_callback_query(call.id, "🚫 Ayblovchi va ayblanuvchi ovoz bera olmaydi! Faqat xolis guvoh hal qiladi.", show_alert=True)
            return

        random_titles = ["🤡 Cheater", "🎭 Hiylagar tulki", "🐢 Yalqov toshbaqa", "🤥 Pinokkio"]
        chosen_title = random.choice(random_titles)

        db["scores"][target_user] = db["scores"].get(target_user, 0) - 3
        db["cheats"][target_user] = db["cheats"].get(target_user, 0) + 1
        db["titles"][target_user] = chosen_title
        save_data(db)

        bot.edit_message_text(
            f"🚨 **ADOLAT QAROR TOPDI (2/2 OVOZ BILAN)!**\n\n🕵️‍♂️ **{accuser}** va **{user_name}** tomonidan **{target_user}**ning hiylasi fosh qilindi!\n📉 Jarima: **-3 ball** (Hozirgi bali: **{db['scores'][target_user]}**)\n🎲 Tasodifiy unvon: **{chosen_title}**",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="Markdown"
        )
        bot.answer_callback_query(call.id, "2/2 ovoz to‘plandi! Jarima qo‘llandi!")
        return

    if call.data.startswith("reject_cheat_"):
        parts = call.data.split("_")
        target_user = parts[2]
        accuser = parts[3]
        if user_name in (target_user, accuser):
            bot.answer_callback_query(call.id, "🚫 Ayblovchi va ayblanuvchi ovoz bera olmaydi! Faqat xolis guvoh hal qiladi.", show_alert=True)
            return

        db["scores"][accuser] = db["scores"].get(accuser, 0) - 3
        db["titles"][accuser] = "🤥 Tuhmatchi"
        save_data(db)

        bot.edit_message_text(
            f"🛡 **TUHMAT FOSH BO‘LDI!**\n\n❌ Xolis guvoh **{user_name}** bu ayblovni rad etdi! Yolg‘on shikoyat qilgani uchun **{accuser}**ning o‘zidan **-3 ball** ayrildi (Hozirgi bali: **{db['scores'][accuser]}**)!\n🏷 Yangi unvon: **🤥 Tuhmatchi**",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="Markdown"
        )
        bot.answer_callback_query(call.id, "Tuhmatchi jazolandi!")
        return

    msg_data = db["messages"][msg_id_str]
    action_text = ""

    if call.data.startswith("toggle_"):
        idx_str = call.data.split("_")[1]
        if user_name in msg_data[idx_str]:
            msg_data[idx_str].remove(user_name)
            db["scores"][user_name] -= 1
            action_text = "❌ Belgilash bekor qilindi (-1 ball)"
        else:
            msg_data[idx_str].append(user_name)
            db["scores"][user_name] += 1
            if int(idx_str) == msg_data.get("proof_idx", -1):
                action_text = "✅ Belgilandi! (+1 ball) — 📸 Guruhga rasm isbot tashlashni unutmang!"
            else:
                action_text = "✅ Bajarildi! (+1 ball)"

    elif call.data == "all_done":
        added = 0
        for i in range(len(TASKS)):
            idx_str = str(i)
            if user_name not in msg_data[idx_str]:
                msg_data[idx_str].append(user_name)
                db["scores"][user_name] += 1
                added += 1
        action_text = f"🔥 Ajoyib! Barcha vazifalar belgilandi (+{added} ball)"

    elif call.data == "all_undo":
        removed = 0
        for i in range(len(TASKS)):
            idx_str = str(i)
            if user_name in msg_data[idx_str]:
                msg_data[idx_str].remove(user_name)
                db["scores"][user_name] -= 1
                removed += 1
        action_text = f"🔄 Barcha belgilaringiz o‘chirildi (-{removed} ball)"

    save_data(db)

    try:
        bot.edit_message_text(
            format_text(msg_id_str),
            call.message.chat.id,
            call.message.message_id,
            parse_mode="Markdown",
           
            reply_markup=get_keyboard()
        )
    except Exception:
        pass

    bot.answer_callback_query(call.id, action_text, show_alert=("📸" in action_text))

@bot.message_handler(func=lambda m: True, content_types=["text", "photo"])
def auto_register(message):
    if message.from_user and not message.from_user.is_bot:
        name = message.from_user.first_name
        if name not in db["scores"]:
            db["scores"][name] = 0
            save_data(db)

def auto_scheduler():
    last_morning = ""
    last_evening = ""
    last_weekly = ""

    while True:
        now = datetime.now(UZ_TZ)
        today = now.strftime("%Y-%m-%d")

        if now.hour == 8 and now.minute == 0 and last_morning != today:
            try:
                bot.send_message(
                    GROUP_ID,
                    "☀️ **Xayrli tong, jamoa! Yangi kun — yangi imkoniyatlar!**\nBugun kim qahramon bo‘ladi, kim esa 🐢 Dangasalar taxtasiga tushadi?",
                    parse_mode="Markdown"
                )
                post_checklist(GROUP_ID)
                last_morning = today
            except Exception as e:
                print("Ertalabki xabar xatosi:", e)

        if now.hour == 22 and now.minute == 0 and last_evening != today:
            try:
                today_counts = {u: 0 for u in db.get("scores", {})}
                if db.get("messages"):
                    last_msg_id = list(db["messages"].keys())[-1]
                    last_msg = db["messages"][last_msg_id]
                    for i in range(len(TASKS)):
                        for u in last_msg.get(str(i), []):
                            today_counts[u] = today_counts.get(u, 0) + 1

                if not any(v > 0 for v in today_counts.values()):
                    bot.send_message(
                        GROUP_ID,
                        "🌙 **KUNLIK SARHISOB (22:00)**\n\n😴 Bugun jamoaning birorta a'zosi vazifa belgilamadi! Ertaga 08:00 dan hamma ishga kirishsin! 💪",
                        parse_mode="Markdown"
                    )
                else:
                    sorted_u = sorted(today_counts.items(), key=lambda x: x[1], reverse=True)
                    winner, win_c = sorted_u[0]
                    loser, lose_c = sorted_u[-1]

                    db["titles"] = {winner: "🏆 Kun qahramoni"}
                    msg = "🌙 **KUNLIK SARHISOB (22:00)**\n\n"
                    msg += f"🏆 Bugunning qahramoni: **{winner}** ({win_c} ta vazifa — kuchli intizom!)\n"
                    if len(sorted_u) >= 2 and winner != loser and lose_c < win_c:
                        db["titles"][loser] = "🐢 Kun dangasasi"
                        msg += f"🐢 **Kun dangasasi:** Bugun eng kam ({lose_c} ta) vazifa bajargan ishtirokchi — **{loser}**! Ertaga o‘zingizni o‘nglamasangiz, kofe jarimasi yaqinlashmoqda ☕️"
                    save_data(db)
                    bot.send_message(GROUP_ID, msg, parse_mode="Markdown")
                last_evening = today
            except Exception as e:
                print("Kechki xabar xatosi:", e)


        if now.weekday() == 6 and now.hour == 21 and now.minute == 0 and last_weekly != today:
            try:
                scores = db.get("scores", {})
                if len(scores) >= 2:
                    sorted_u = sorted(scores.items(), key=lambda x: x[1])
                    loser_name, loser_score = sorted_u[0]
                    msg = "⚖️ **HAFTALIK HUKM VA DANGASALAR TAXTASI!** ⚖️\n\n"
                    msg += f"Hafta yakunlariga ko‘ra eng kam ball ({loser_score} ball) to‘plagan ishtirokchi — **{loser_name}**!\n\n"
                    msg += "☕️ **RASMIY JAZO:** Keyingi uchrashuvda qolgan 2 ta do‘stingizga **kofe yoki shokolad** olib berasiz! Bo‘yin tovlash yo‘q — hamma guvoh! 😎"
                    bot.send_message(GROUP_ID, msg, parse_mode="Markdown")
                last_weekly = today
            except Exception as e:
                print("Haftalik xabar xatosi:", e)

        time.sleep(30)


app = Flask(__name__)


@app.route("/")
def home():
    return "Smart Study Bot 24/7 ishlayapti!"


def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
def self_ping():
    # Bu yerga brauzeringizdagi "Study--bot - Web Service" oynasidan olingan aniq havolani yozing:
    url = "https://study-bot-lc5e.onrender.com" 
    while True:
        time.sleep(600)  # Har 10 daqiqada bir marta
        try:
            requests.get(url)
            print("Self-ping muvaffaqiyatli yuborildi!")
        except Exception as e:
            print("Self-ping xatosi:", e)


threading.Thread(target=run_web, daemon=True).start()
threading.Thread(target=auto_scheduler, daemon=True).start()
threading.Thread(target=self_ping, daemon=True).start()


print("Dangasalar taxtasi qo'shilgan Smart Study Bot ishga tushdi...")
bot.infinity_polling()
