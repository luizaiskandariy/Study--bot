from datetime import datetime, timedelta, timezone
import json
import os
import threading
import time
from flask import Flask
import telebot
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup

# ==========================================
# 1. SOZLAMALAR (Faqat TOKENni kiriting!)
# ==========================================
TOKEN = "9247058256:AAFSXp_9cS7tRf5heYJWRRBuQeIB7CMEw8s"
GROUP_ID = -1005815035916
EXAM_DATE = "2027-03-06"
# ==========================================

bot = telebot.TeleBot(TOKEN)
UZ_TZ = timezone(timedelta(hours=5))

TASKS = [
    "1. Two lessons daily (1 Eng, 1 Math)",
    "2. 30 questions (R, W, Math)",
    "3. Article 1",
    "4. Old passage",
    "5. 15 vocab - 1 day",
]

DATA_FILE = "study_data.json"


def load_data():
  if os.path.exists(DATA_FILE):
    try:
      with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)
    except:
      pass
  return {"scores": {}, "messages": {}}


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
    return (
        f"⏳ **SAT imtihonigacha:** {days_left} kun ({weeks} hafta, {rem_days}"
        " kun) qoldi!"
    )
  elif days_left == 0:
    return "🔥 **BUGUN SAT IMTIHONI! OMAD!**"
  else:
    return "🎓 **SAT imtihoni yakunlandi!**"


def format_text(msg_id_str):
  msg_data = db["messages"].get(msg_id_str, {})
  today_str = datetime.now(UZ_TZ).strftime("%d.%m.%Y")

  text = f"📅 **Sana:** {today_str}\n"
  text += f"{get_countdown()}\n"
  text += "━━━━━━━━━━━━━━━━━━━━\n"
  text += "📚 **KUNLIK STUDY PLAN CHECKLIST**\n\n"

  for i, task in enumerate(TASKS):
    users = msg_data.get(str(i), [])
    done_str = f" — ✅ {', '.join(users)}" if users else ""
    text += f"{task}{done_str}\n"

  text += "\n👇 *Belgilash yoki bekor qilish uchun tugmani bosing:*"
  return text


def get_keyboard():
  markup = InlineKeyboardMarkup()
  for i, task in enumerate(TASKS):
    markup.add(InlineKeyboardButton(text=task, callback_data=f"toggle_{i}"))
  markup.add(
      InlineKeyboardButton(text="✅ Hammasini bajardim", callback_data="all_done"),
      InlineKeyboardButton(
          text="❌ Hammasini o'chirish", callback_data="all_undo"
      ),
  )
  return markup


def post_checklist(chat_id):
  sent = bot.send_message(
      chat_id, "Yuklanmoqda...", parse_mode="Markdown", reply_markup=get_keyboard()
  )
  msg_id_str = str(sent.message_id)
  db["messages"][msg_id_str] = {str(i): [] for i in range(len(TASKS))}
  save_data(db)

  bot.edit_message_text(
      format_text(msg_id_str),
      chat_id,
      sent.message_id,
      parse_mode="Markdown",
      reply_markup=get_keyboard(),
  )


@bot.message_handler(commands=["plan", "start"])
def cmd_plan(message):
  post_checklist(message.chat.id)


@bot.message_handler(commands=["top", "stats"])
def cmd_top(message):
  scores = db.get("scores", {})
  if not scores:
    bot.reply_to(
        message, "📊 Hali hech kim ball to‘plamadi. Birinchi bo‘lib boshlang!"
    )
    return

  sorted_users = sorted(scores.items(), key=lambda x: x[1], reverse=True)
  medals = ["🥇", "🥈", "🥉"]
  text = "🏆 **UMUMIY REYTING (BAJARILGAN VAZIFALAR)**\n\n"
  for idx, (user, score) in enumerate(sorted_users):
    medal = medals[idx] if idx < 3 else "🏅"
    text += f"{medal} **{user}** — {score} ball\n"

  bot.send_message(message.chat.id, text, parse_mode="Markdown")


@bot.message_handler(commands=["calendar"])
def cmd_calendar(message):
  now = datetime.now(UZ_TZ).date()
  exam = datetime.strptime(EXAM_DATE, "%Y-%m-%d").date()
  days_left = (exam - now).days

  if days_left <= 0:
    bot.reply_to(message, "Imtihon sanasi yetib keldi yoki o‘tib ketdi!")
    return

  total_lessons = days_left * 2
  total_questions = days_left * 30
  total_articles = days_left * 1
  total_passages = days_left * 1
  total_vocab = days_left * 15

  text = f"🗓 **SAT MART IMTIHONIGACHA UMUMIY REJA**\n"
  text += f"🎯 **Imtihon sanasi:** {EXAM_DATE}\n"
  text += f"{get_countdown()}\n\n"
  text += (
      "Agar bugundan boshlab reja bo‘yicha to‘xtovsiz ishlasangiz, imtihongacha"
      " jami:\n"
  )
  text += f"📘 **{total_lessons} ta** dars (Ingliz tili + Matematika)\n"
  text += f"✍️ **{total_questions} ta** SAT test savoli\n"
  text += f"📰 **{total_articles} ta** ilmiy maqola (Article)\n"
  text += f"📖 **{total_passages} ta** eski matn (Old passage)\n"
  text += f"🧠 **{total_vocab} ta** yangi so‘z (Vocab) o‘zlashtirasiz!\n\n"
  text += "💪 *Har bir kun — 1400+ ball sari bitta qadam!*"

  bot.send_message(message.chat.id, text, parse_mode="Markdown")


@bot.callback_query_handler(
    func=lambda call: call.data.startswith(("toggle_", "all_"))
)
def callback_handler(call):
  msg_id_str = str(call.message.message_id)
  user_name = call.from_user.first_name

  if msg_id_str not in db["messages"]:
    db["messages"][msg_id_str] = {str(i): [] for i in range(len(TASKS))}
  if user_name not in db["scores"]:
    db["scores"][user_name] = 0

  msg_data = db["messages"][msg_id_str]
  action_text = ""

  if call.data.startswith("toggle_"):
    idx_str = call.data.split("_")[1]
    if user_name in msg_data[idx_str]:
      msg_data[idx_str].remove(user_name)
      db["scores"][user_name] = max(0, db["scores"][user_name] - 1)
      action_text = "❌ Belgilash bekor qilindi (-1 ball)"
    else:
      msg_data[idx_str].append(user_name)
      db["scores"][user_name] += 1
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
        db["scores"][user_name] = max(0, db["scores"][user_name] - 1)
        removed += 1
    action_text = f"🔄 Barcha belgilaringiz o‘chirildi (-{removed} ball)"

  save_data(db)

  try:
    bot.edit_message_text(
        format_text(msg_id_str),
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=get_keyboard(),
    )
  except Exception:
    pass

  bot.answer_callback_query(call.id, action_text)


def auto_scheduler():
  last_morning = ""
  last_evening = ""
  while True:
    now = datetime.now(UZ_TZ)
    today = now.strftime("%Y-%m-%d")

    if now.hour == 8 and now.minute == 0 and last_morning != today:
      try:
        bot.send_message(
            GROUP_ID,
            "☀️ **Xayrli tong, jamoa! Yangi kun — yangi imkoniyatlar!**",
            parse_mode="Markdown",
        )
        post_checklist(GROUP_ID)
        last_morning = today
      except Exception as e:
        print("Ertalabki xabar xatosi:", e)

    if now.hour == 22 and now.minute == 0 and last_evening != today:
      try:
        bot.send_message(
            GROUP_ID,
            "🌙 **Kun yakunlanmoqda!** Hali vazifalarni belgilamagan"
            " bo‘lsangiz, ulgurib qoling! Umumiy natijani ko‘rish uchun /top"
            " buyrug‘ini bosing.",
            parse_mode="Markdown",
        )
        last_evening = today
      except Exception as e:
        print("Kechki xabar xatosi:", e)

    time.sleep(30)


# Render uchun mini veb-server
app = Flask(__name__)


@app.route("/")
def home():
  return "Smart Study Bot 24/7 ishlayapti!"


def run_web():
  port = int(os.environ.get("PORT", 10000))
  app.run(host="0.0.0.0", port=port)


threading.Thread(target=run_web, daemon=True).start()
threading.Thread(target=auto_scheduler, daemon=True).start()

print("Yangi avlod Smart Study Bot ishga tushdi...")
bot.infinity_polling()
