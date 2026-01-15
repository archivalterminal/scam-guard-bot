import os
import re
import tldextract
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from db import init_db, can_check, register_check

BOT_TOKEN = os.getenv("BOT_TOKEN")

SCAM_KEYWORDS = [
    "seed", "private key", "verify wallet", "claim now",
    "urgent", "airdrop", "connect wallet", "free usdt"
]

def risk_score(text: str):
    score = 0
    reasons = []

    lower = text.lower()

    for kw in SCAM_KEYWORDS:
        if kw in lower:
            score += 20
            reasons.append(f"Подозрительное слово: {kw}")

    urls = re.findall(r"https?://\S+", text)
    for url in urls:
        ext = tldextract.extract(url)
        if ext.domain and len(ext.domain) > 15:
            score += 20
            reasons.append("Подозрительный домен")

    if score >= 60:
        level = "⚠️ ВЫСОКИЙ РИСК"
    elif score >= 30:
        level = "🟡 ЕСТЬ РИСК"
    else:
        level = "🟢 НИЗКИЙ РИСК"

    return level, score, reasons

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡 Scam Guard\n\n"
        "Отправь ссылку, имя бота или текст — я проверю на признаки скама.\n\n"
        "Бесплатно: 3 проверки в день."
    )

async def check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    allowed, is_pro = can_check(user_id)

    if not allowed:
        await update.message.reply_text(
            "❌ Лимит исчерпан (3 проверки в день).\n"
            "Используй /pro для снятия лимитов."
        )
        return

    text = update.message.text
    level, score, reasons = risk_score(text)

    reply = f"{level}\n\nОценка риска: {score}/100\n"

    if reasons:
        reply += "\nПричины:\n"
        for r in reasons:
            reply += f"— {r}\n"
    else:
        reply += "\nЯвных признаков скама не найдено."

    reply += "\n\nЧто делать:\n"
    reply += "❌ Не вводи seed / private key\n"
    reply += "❌ Не подключай кошелёк без уверенности\n"
    reply += "✅ Проверяй источник проекта"

    await update.message.reply_text(reply)
    register_check(user_id)

async def pro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "⭐ Pro-версия (скоро):\n"
        "— без лимитов\n"
        "— расширенные проверки\n"
        "— история запросов"
    )

def main():
    init_db()
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("check", check))
    app.add_handler(CommandHandler("pro", pro))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, check))

    app.run_polling()

if __name__ == "__main__":
    main()
