#!/usr/bin/env python3
import os, json, random, logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, ConversationHandler

BOT_TOKEN = os.getenv("BOT_TOKEN", "8918087623:AAHObe1B5C0_igqOVKCFBTdMBo99G4gVoUM")
QUESTIONS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions.json")

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

with open(QUESTIONS_FILE, encoding="utf-8") as f:
    ALL_QUESTIONS = json.load(f)

FANS = sorted({q["fan"] for q in ALL_QUESTIONS})
FAN_EMOJI = {"Marketing":"📊","Menejment":"🏢","Makroiqtisodiyot":"🌍","Mikroiqtisodiyot":"🔬","Amaliy Ekonometrika":"📈"}
SELECT_FAN, IN_QUIZ = range(2)

def reset(ctx):
    ctx.user_data.update(fan=None, questions=[], index=0, score=0, wrong_list=[])

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    reset(ctx)
    kb = [[InlineKeyboardButton(f"{FAN_EMOJI.get(f,'📚')} {f}  ({sum(1 for q in ALL_QUESTIONS if q['fan']==f)} savol)", callback_data=f"fan:{f}")] for f in FANS]
    kb.append([InlineKeyboardButton("🎲 Barcha fanlar (aralash)", callback_data="fan:ALL")])
    await update.message.reply_text("🎓 *EKA Test Botiga xush kelibsiz!*\n\nQaysi fan bo'yicha test ishlaysiz?", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))
    return SELECT_FAN

async def select_fan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    fan = q.data.split(":",1)[1]
    pool = ALL_QUESTIONS.copy() if fan=="ALL" else [x for x in ALL_QUESTIONS if x["fan"]==fan]
    random.shuffle(pool)
    ctx.user_data.update(fan="Barcha fanlar" if fan=="ALL" else fan, questions=pool, index=0, score=0, wrong_list=[])
    await q.edit_message_text(f"✅ *{ctx.user_data['fan']}* — {len(pool)} ta savol tayyor!", parse_mode="Markdown")
    await send_question(q.message.chat_id, ctx)
    return IN_QUIZ

async def send_question(chat_id, ctx):
    app = ctx.application
    idx = ctx.user_data["index"]
    qs = ctx.user_data["questions"]
    if idx >= len(qs):
        await finish(chat_id, ctx)
        return
    q = qs[idx]
    opts = [q["togri"]] + q["notogri"][:3]
    random.shuffle(opts)
    ctx.user_data["correct_idx"] = opts.index(q["togri"])
    ctx.user_data["opts"] = opts
    letters = ["A","B","C","D"]
    kb = [[InlineKeyboardButton(f"{letters[i]}) {o[:60]}{'…'if len(o)>60 else ''}", callback_data=f"ans:{i}")] for i,o in enumerate(opts)]
    kb.append([InlineKeyboardButton("⏭ O'tkazib yuborish", callback_data="ans:skip")])
    fan_tag = f"[{q['fan']}] " if ctx.user_data["fan"]=="Barcha fanlar" else ""
    await app.bot.send_message(chat_id, f"❓ *{idx+1}/{len(qs)}* {fan_tag}\n\n{q['savol']}", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

async def handle_answer(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data.split(":",1)[1]
    idx = ctx.user_data["index"]
    question = ctx.user_data["questions"][idx]
    correct_idx = ctx.user_data["correct_idx"]
    if data == "skip":
        txt = f"⏭ *O'tkazib yuborildi*\n✅ To'g'ri: _{question['togri']}_"
        ctx.user_data["wrong_list"].append({"savol":question["savol"],"togri":question["togri"],"berilgan":"—"})
    elif int(data) == correct_idx:
        ctx.user_data["score"] += 1
        txt = "✅ *To'g'ri!* +1 ball"
    else:
        txt = f"❌ *Noto'g'ri!*\n✅ To'g'ri: _{question['togri']}_"
        ctx.user_data["wrong_list"].append({"savol":question["savol"],"togri":question["togri"],"berilgan":ctx.user_data["opts"][int(data)]})
    ctx.user_data["index"] += 1
    score = ctx.user_data["score"]
    done = ctx.user_data["index"]
    await q.edit_message_text(txt + f"\n\n📊 Natija: *{score}/{done}*", parse_mode="Markdown")
    await send_question(q.message.chat_id, ctx)
    return IN_QUIZ

async def finish(chat_id, ctx):
    app = ctx.application
    score = ctx.user_data["score"]
    total = len(ctx.user_data["questions"])
    pct = round(score/total*100)
    grade = "5 🏆" if pct>=86 else "4 👍" if pct>=71 else "3 😐" if pct>=56 else "2 ❌"
    wrong = ctx.user_data["wrong_list"]
    kb = [[InlineKeyboardButton("🔄 Qayta boshlash", callback_data="restart")]]
    await app.bot.send_message(chat_id, f"🎯 *Test yakunlandi!*\n\n📚 Fan: {ctx.user_data['fan']}\n✅ To'g'ri: {score}/{total}\n📈 Foiz: {pct}%\n🎓 Baho: {grade}", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))
    if wrong:
        lines = [f"❌ *Xato javoblar ({len(wrong)} ta):*\n"]
        for i,w in enumerate(wrong[:20],1):
            lines.append(f"{i}. _{w['savol']}_\n   ✅ {w['togri']}\n")
        txt = "\n".join(lines)
        if len(txt)>4000: txt=txt[:3990]+"_(qisqartirildi)_"
        await app.bot.send_message(chat_id, txt, parse_mode="Markdown")

async def restart(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    reset(ctx)
    kb = [[InlineKeyboardButton(f"{FAN_EMOJI.get(f,'📚')} {f}  ({sum(1 for x in ALL_QUESTIONS if x['fan']==f)} savol)", callback_data=f"fan:{f}")] for f in FANS]
    kb.append([InlineKeyboardButton("🎲 Barcha fanlar (aralash)", callback_data="fan:ALL")])
    await q.edit_message_text("🔄 Qaysi fan bo'yicha test ishlaysiz?", reply_markup=InlineKeyboardMarkup(kb))
    return SELECT_FAN

async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"📖 Jami: *{len(ALL_QUESTIONS)}* savol\n/start — Test boshlash", parse_mode="Markdown")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            SELECT_FAN: [CallbackQueryHandler(select_fan, pattern=r"^fan:")],
            IN_QUIZ: [CallbackQueryHandler(handle_answer, pattern=r"^ans:"), CallbackQueryHandler(restart, pattern=r"^restart$")],
        },
        fallbacks=[CommandHandler("start", start), CallbackQueryHandler(restart, pattern=r"^restart$")],
        per_user=True, per_chat=False,
    )
    app.add_handler(conv)
    app.add_handler(CommandHandler("help", help_cmd))
    logger.info(f"Bot ishga tushdi — {len(ALL_QUESTIONS)} savol ✅")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
