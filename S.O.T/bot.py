from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import json
import os
from datetime import datetime

TOKEN = "ТОКЕН_БОТА_СЮДА"  # ←←← ВСТАВЬ СВОЙ ТОКЕН!!!


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я бот счётчика машин и людей.\n\n"
        "Команды:\n"
        "/stats — текущая статистика\n"
        "/report — получить Excel отчёт\n"
        "/help — помощь"
    )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if os.path.exists("traffic_stats.json"):
        try:
            with open("traffic_stats.json", "r", encoding="utf-8") as f:
                data = json.load(f)

            text = f"📊 <b>Текущая статистика</b>\n\n"
            text += f"🚗 Машин проехало: <b>{data.get('total_cars', 0)}</b>\n"
            text += f"👤 Людей: <b>{data.get('total_people', 0)}</b>\n"
            text += f"Всего: <b>{data.get('total', 0)}</b>\n"
            text += f"Время: {data.get('time', '—')}"

            await update.message.reply_text(text, parse_mode='HTML')
        except:
            await update.message.reply_text("Ошибка чтения статистики")
    else:
        await update.message.reply_text("📭 Пока нет данных. Запусти подсчёт.")


async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if os.path.exists("traffic_report.xlsx"):
        try:
            await update.message.reply_document(
                document=open("traffic_report.xlsx", "rb"),
                filename=f"Отчёт_{datetime.now().strftime('%Y-%m-%d_%H-%M')}.xlsx",
                caption="📄 Полный отчёт по подсчёту машин и людей"
            )
            await update.message.reply_text("✅ Отчёт отправлен!")
        except Exception as e:
            await update.message.reply_text(f"Ошибка отправки файла: {e}")
    else:
        await update.message.reply_text("❌ Отчёт ещё не создан. Сначала запусти подсчёт в программе.")


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("report", report))
    app.add_handler(CommandHandler("help", start))

    print("🤖 Telegram бот успешно запущен...")
    app.run_polling()


if __name__ == "__main__":
    main()