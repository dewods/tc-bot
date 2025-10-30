import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import requests

# === TOKEN'INI BURAYA YAZ ===
TOKEN = "8041492352:AAEl3Bevdclwpx6A3O0DQUpeYMKyIH03ZK4"  # <-- KENDİ TOKEN'INI BURAYA YAZ!

bot = telebot.TeleBot(TOKEN)
user_data = {}

# Ana Menü (2'şer buton, düzenli)
def ana_menu():
    m = InlineKeyboardMarkup(row_width=2)
    m.add(
        InlineKeyboardButton("TC Sorgu", callback_data="tc"),
        InlineKeyboardButton("Plaka", callback_data="plaka")
    )
    m.add(
        InlineKeyboardButton("GSM → TC", callback_data="gsmtc"),
        InlineKeyboardButton("TC → GSM", callback_data="tcgsm")
    )
    m.add(
        InlineKeyboardButton("Ad-Soyad Pro", callback_data="adsoyadpro"),
        InlineKeyboardButton("Aile Pro", callback_data="ailepro")
    )
    m.add(
        InlineKeyboardButton("Sülale", callback_data="sulale"),
        InlineKeyboardButton("Hane", callback_data="hane")
    )
    return m

# Yeni Sorgu Butonu
def yeni_sorgu():
    m = InlineKeyboardMarkup()
    m.add(InlineKeyboardButton("Yeni Sorgu", callback_data="yeni"))
    return m

# Start
@bot.message_handler(commands=['start'])
def start(m):
    bot.send_message(m.chat.id, "*Merhaba! Sorgu seç:*", reply_markup=ana_menu(), parse_mode="Markdown")

# Butonlar
@bot.callback_query_handler(func=lambda c: True)
def buton(c):
    chat_id = c.message.chat.id
    data = c.data

    if data == "yeni":
        bot.edit_message_text(chat_id=chat_id, message_id=c.message.message_id, text="*Yeni sorgu seç:*", reply_markup=ana_menu(), parse_mode="Markdown")
        return

    # Tek parametreli sorgular
    tekli = {
        "tc": ("TC gir:", "tc", "tc"),
        "plaka": ("Plaka gir:", "plaka", "plaka"),
        "gsmtc": ("GSM gir:", "gsmtc", "gsm"),
        "tcgsm": ("TC gir:", "tcgsm", "tc"),
        "ailepro": ("TC gir:", "ailepro", "tc"),
        "sulale": ("TC gir:", "sulale", "tc"),
        "hane": ("TC gir:", "hane", "tc")
    }

    if data in tekli:
        prompt, api, param = tekli[data]
        msg = bot.send_message(chat_id, prompt)
        bot.register_next_step_handler(msg, lambda m: tek_sorgu(m, api, param))
        bot.answer_callback_query(c.id)
        return

    # Ad-Soyad Pro: Adım adım, boş bırakılabilir
    if data == "adsoyadpro":
        user_data[chat_id] = {"step": "ad"}
        bot.send_message(chat_id, "Ad gir:")
        bot.answer_callback_query(c.id)
        return

    bot.answer_callback_query(c.id)

# Ad-Soyad Pro: Adım Adım
@bot.message_handler(func=lambda m: m.chat.id in user_data and user_data[m.chat.id].get("step") == "ad")
def ad_gir(m):
    user_data[m.chat.id]["ad"] = m.text.strip()
    user_data[m.chat.id]["step"] = "soyad"
    bot.reply_to(m, "Soyad gir:")

@bot.message_handler(func=lambda m: m.chat.id in user_data and user_data[m.chat.id].get("step") == "soyad")
def soyad_gir(m):
    user_data[m.chat.id]["soyad"] = m.text.strip()
    user_data[m.chat.id]["step"] = "il"
    bot.reply_to(m, "*İl gir (bilmiyorsan 'geç' yaz):*", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.chat.id in user_data and user_data[m.chat.id].get("step") == "il")
def il_gir(m):
    il = m.text.strip().lower()
    if il in ["geç", "bos", "boş", "yok", "bilmiyorum", "geç"]:
        user_data[m.chat.id]["il"] = ""
    else:
        user_data[m.chat.id]["il"] = il
    user_data[m.chat.id]["step"] = "ilce"
    bot.reply_to(m, "*İlçe gir (bilmiyorsan 'geç' yaz):*", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.chat.id in user_data and user_data[m.chat.id].get("step") == "ilce")
def ilce_gir(m):
    chat_id = m.chat.id
    ilce = m.text.strip().lower()
    if ilce in ["geç", "bos", "boş", "yok", "bilmiyorum", "geç"]:
        ilce = ""
    else:
        ilce = ilce

    d = user_data[chat_id]
    del user_data[chat_id]

    ad = d["ad"]
    soyad = d["soyad"]
    il = d["il"]
    ilce = ilce

    # URL oluştur (boş olanları atla)
    params = []
    if ad: params.append(f"ad={ad}")
    if soyad: params.append(f"soyad={soyad}")
    if il: params.append(f"il={il}")
    if ilce: params.append(f"ilce={ilce}")

    url = "https://api.kahin.org/kahinapi/adsoyadpro?" + "&".join(params)

    cevap = api_sonuc(url, "Ad-Soyad Pro")
    bot.reply_to(m, cevap, reply_markup=yeni_sorgu(), parse_mode="Markdown")

# Tek Sorgu
def tek_sorgu(m, api, param):
    url = f"https://api.kahin.org/kahinapi/{api}?{param}={m.text.strip()}"
    cevap = api_sonuc(url, api.upper())
    bot.reply_to(m, cevap, reply_markup=yeni_sorgu(), parse_mode="Markdown")

# API Sonuç
def api_sonuc(url, baslik):
    try:
        r = requests.get(url, timeout=10)
        d = r.json()
        if d.get("success") and d.get("data"):
            results = []
            for i in d["data"][:5]:
                line = f"TC: {i.get('TC', 'Yok')}"
                if i.get('ADI'): line += f"\nAd: {i['ADI']}"
                if i.get('SOYADI'): line += f"\nSoyad: {i['SOYADI']}"
                if i.get('DOGUMTARIHI'): line += f"\nDoğum: {i['DOGUMTARIHI']}"
                if i.get('NUFUSIL'): line += f"\nİl: {i['NUFUSIL']}"
                if i.get('NUFUSILCE'): line += f"\nİlçe: {i['NUFUSILCE']}"
                results.append(line)
            return f"*{baslik}*\n\n" + "\n\n".join(results)
        else:
            return f"*{baslik}*\n\nSonuç bulunamadı."
    except Exception as e:
        return f"Bağlantı hatası: {e}"

# Diğer mesajlar
@bot.message_handler(func=lambda m: True)
def default(m):
    bot.reply_to(m, "Menü için /start yaz!")

print("Bot çalışıyor! SIFIRDAN, TEMİZ, PROFESYONEL!")
bot.polling()
