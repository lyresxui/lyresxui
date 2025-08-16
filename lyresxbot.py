from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
import requests, time, os

# ---------------------------
# BOT TOKEN ve ADMİN
# ---------------------------
TOKEN = "8012726987:AAHvAdrl8czuikz-oAYu8O8JoBLWe9ynjYw"  # Senin verdiğin token
ADMINS = [7768316474]

user_data = {}
references = {}

# ---------------------------
# Stripe Test API Key
# ---------------------------
STRIPE_API_KEY = "sk_test_51RwswaLW5ZxhoZY26SUuWa0NwvrGAz1cwzWyqrtkROYWJbjbLxOPnfNln7yVBIEiudtniWDHXIkWMQ3Pf1NC7PlO00uxiXxokB"
API_URL = "https://api.stripe.com/v1/payment_methods"

# ---------------------------
# /start Komutu
# ---------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    username = update.effective_user.username
    user_data[chat_id] = {"step": "wait_channel", "username": username}
    keyboard = [[InlineKeyboardButton("𝐙𝐎𝐑𝐔𝐍𝐋𝐔 𝐊𝐀𝐍𝐀𝐋 📣", url="https://t.me/lyresxcc")]]
    await update.message.reply_text("Botu kullanmak için kanala katılın.", reply_markup=InlineKeyboardMarkup(keyboard))

# ---------------------------
# /new Komutu
# ---------------------------
async def new_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in user_data:
        await update.message.reply_text("Lütfen /start ile başlatın.")
        return
    keyboard = [[InlineKeyboardButton("Kart Checker Başlat", callback_data="start_card")]]
    await update.message.reply_text("Yeni işlem için:", reply_markup=InlineKeyboardMarkup(keyboard))

# ---------------------------
# Kart Kontrol Fonksiyonu
# ---------------------------
def check_card_live(card_number, exp_month, exp_year, cvv):
    try:
        resp = requests.post(
            API_URL,
            auth=(STRIPE_API_KEY, ""),
            data={
                "type": "card",
                "card[number]": card_number,
                "card[exp_month]": exp_month,
                "card[exp_year]": exp_year,
                "card[cvc]": cvv
            },
            timeout=10
        )
        if resp.status_code == 200:
            return "LIVE", "VISA", "🇹🇷", 1000
        else:
            return "DEAD", "VISA", "🇹🇷", 0
    except:
        return "DEAD", "VISA", "🇹🇷", 0

# ---------------------------
# Kart Input / Batch İşlemi
# ---------------------------
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    text = update.message.text.strip()
    if chat_id not in user_data:
        await update.message.reply_text("Lütfen /start ile başlatın.")
        return

    step = user_data[chat_id].get("step", "")
    if step == "card_batch":
        try:
            count = int(text)
            if count < 1 or count > 100:
                await update.message.reply_text("1-100 arası bir sayı girin.")
                return
            user_data[chat_id]["batch_count"] = count
            user_data[chat_id]["step"] = "card_input"
            await update.message.reply_text("Kartları sırayla girin, örnek: 4242424242424242|12|2025|123")
        except:
            await update.message.reply_text("Geçerli bir sayı girin.")

    elif step == "card_input":
        cards = [c.strip() for c in text.split(",")]
        live_cards, dead_cards = [], []

        for card in cards:
            parts = card.split("|")
            if len(parts) != 4:
                await update.message.reply_text(f"Hatalı kart formatı: {card}")
                continue
            await update.message.reply_text(f"{card} test ediliyor...")
            time.sleep(1)

            result, ctype, flag, balance = check_card_live(parts[0], parts[1], parts[2], parts[3])
            if result == "LIVE":
                live_cards.append(f"{card} | {ctype} | {balance}₺ | {flag}")
            else:
                dead_cards.append(card)

        if len(cards) >= 10:
            filename = f"{chat_id}_result.txt"
            with open(filename, "w") as f:
                f.write("LIVE CARDS\n" + "\n".join(live_cards) + "\n\nDEAD CARDS\n" + "\n".join(dead_cards))
            await update.message.reply_document(open(filename, "rb"))
            os.remove(filename)
        else:
            msg = "LIVE CARDS\n" + "\n".join(live_cards) + "\n\nDEAD CARDS\n" + "\n".join(dead_cards)
            await update.message.reply_text(msg)

        user_data[chat_id]["step"] = "ready"
        await update.message.reply_text("İşlem tamamlandı. Yeni işlem için /new yazın.")

# ---------------------------
# Buton Callback
# ---------------------------
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat.id

    if query.data == "start_card":
        user_data[chat_id]["step"] = "card_batch"
        await query.edit_message_text("Kaç kart test etmek istiyorsunuz? (1-100)")

# ---------------------------
# Başlatıcı
# ---------------------------
app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("new", new_command))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
app.add_handler(CallbackQueryHandler(button))

print("Bot çalışıyor...")
app.run_polling()
