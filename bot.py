import asyncio
import logging
import os
from telethon import TelegramClient, events, Button, functions
from telethon.errors import (
    SessionPasswordNeededError,
    PhoneCodeInvalidError,
    PhoneCodeExpiredError,
    PasswordHashInvalidError,
)
from telethon.tl.types import (
    InputReportReasonSpam, InputReportReasonViolence,
    InputReportReasonChildAbuse, InputReportReasonPornography,
    InputReportReasonIllegalDrugs, InputReportReasonPersonalDetails,
    InputReportReasonCopyright, InputReportReasonFake,
)
from config import BOT_TOKEN, BOT_API_ID, BOT_API_HASH, ADMIN_ID, REPORT_REASONS
from db import add_account, remove_account, list_accounts, load_accounts

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("GodComebackBot")

bot = TelegramClient("godcomeback_bot", BOT_API_ID, BOT_API_HASH).start(bot_token=BOT_TOKEN)

REASON_MAP = {
    "InputReportReasonSpam": InputReportReasonSpam,
    "InputReportReasonViolence": InputReportReasonViolence,
    "InputReportReasonChildAbuse": InputReportReasonChildAbuse,
    "InputReportReasonPornography": InputReportReasonPornography,
    "InputReportReasonIllegalDrugs": InputReportReasonIllegalDrugs,
    "InputReportReasonPersonalDetails": InputReportReasonPersonalDetails,
    "InputReportReasonCopyright": InputReportReasonCopyright,
    "InputReportReasonFake": InputReportReasonFake,
}

sessions = {}
login_clients = {}

# ─────────── Stylish Fonts ───────────
def 𝐛(t):
    return ''.join(chr(0x1D400 + ord(c) - ord('A')) if 'A' <= c <= 'Z'
                   else chr(0x1D41A + ord(c) - ord('a')) if 'a' <= c <= 'z'
                   else c for c in t)

def 𝐦(t):
    return ''.join(chr(0x1D670 + ord(c) - ord('A')) if 'A' <= c <= 'Z'
                   else chr(0x1D68A + ord(c) - ord('a')) if 'a' <= c <= 'z'
                   else chr(0x1D7F6 + ord(c) - ord('0')) if '0' <= c <= '9'
                   else c for c in t)

def 𝐬(t):
    m = {'a':'ᴀ','b':'ʙ','c':'ᴄ','d':'ᴅ','e':'ᴇ','f':'ꜰ','g':'ɢ','h':'ʜ','i':'ɪ',
         'j':'ᴊ','k':'ᴋ','l':'ʟ','m':'ᴍ','n':'ɴ','o':'ᴏ','p':'ᴘ','q':'Q','r':'ʀ',
         's':'ꜱ','t':'ᴛ','u':'ᴜ','v':'ᴠ','w':'ᴡ','x':'x','y':'ʏ','z':'ᴢ'}
    return ''.join(m.get(c.lower(), c) for c in t)

# ─────────── Banner ───────────
BANNER = (
    "╔═══════════════════════════╗\n"
    "║  🔥 " + 𝐛("GOD COMEBACK") + " 🔥   ║\n"
    "║      " + 𝐬("telegram tool") + "      ║\n"
    "╚═══════════════════════════╝\n"
    "────────────────────────────\n"
    "⚠️ " + 𝐛("USE RESPONSIBLY") + "\n"
    "   " + 𝐬("misuse is your responsibility") + "\n"
)

def is_admin(uid): return uid == ADMIN_ID

def back_btn():
    return [Button.inline("🔙 " + 𝐛("Back"), b"back_home"),
            Button.inline("❌ " + 𝐛("Cancel"), b"cancel")]

def main_menu_buttons():
    return [
        [Button.inline("📢 " + 𝐛("Report Channel/Group"), b"report_channel")],
        [Button.inline("👤 " + 𝐛("Report User Account"), b"report_user")],
        [Button.inline("➕ " + 𝐛("Add Account"), b"add_account"),
         Button.inline("🗂 " + 𝐛("My Accounts"), b"my_accounts")],
        [Button.inline("ℹ️ " + 𝐛("Help"), b"help")],
    ]


# ───────────── /start ─────────────
@bot.on(events.NewMessage(pattern="/start"))
async def start_handler(event):
    if not is_admin(event.sender_id):
        return await event.reply("⛔ " + 𝐛("YOU ARE NOT AUTHORIZED"))
    sessions.pop(event.sender_id, None)
    await event.reply(BANNER, buttons=main_menu_buttons())


# ───────────── Help ─────────────
@bot.on(events.CallbackQuery(data=b"help"))
async def help_cb(event):
    if not is_admin(event.sender_id):
        return await event.answer("Not authorized", alert=True)
    await event.edit(
        "📖 " + 𝐛("HELP") + "\n"
        "────────────────────────────\n"
        "1️⃣ " + 𝐛("Add Account") + " → " + 𝐬("phone + otp + 2fa") + "\n"
        "2️⃣ " + 𝐛("Report Channel/User") + "\n"
        "3️⃣ " + 𝐛("Select Reason + Count") + "\n"
        "4️⃣ " + 𝐛("Bot Reports Automatically") + "\n\n"
        "⚠️ " + 𝐬("otp telegram se aayega, bot se nahi") + "\n\n"
        "🔗 " + 𝐦("@GodComebackTool"),
        buttons=[back_btn()],
    )


@bot.on(events.CallbackQuery(data=b"back_home"))
async def back_home_cb(event):
    if not is_admin(event.sender_id):
        return await event.answer("Not authorized", alert=True)
    sessions.pop(event.sender_id, None)
    await event.edit(BANNER, buttons=main_menu_buttons())


@bot.on(events.CallbackQuery(data=b"cancel"))
async def cancel_cb(event):
    sessions.pop(event.sender_id, None)
    cl = login_clients.pop(event.sender_id, None)
    if cl:
        try: await cl.disconnect()
        except Exception: pass
    await event.edit(
        "❌ " + 𝐛("OPERATION CANCELLED") + "\n\n" +
        𝐬("send /start to begin again"),
        buttons=[[Button.inline("🏠 " + 𝐛("Main Menu"), b"back_home")]],
    )


# ───────────── ➕ ADD ACCOUNT ─────────────
@bot.on(events.CallbackQuery(data=b"add_account"))
async def add_account_cb(event):
    if not is_admin(event.sender_id):
        return await event.answer("Not authorized", alert=True)

    sessions[event.sender_id] = {"step": "add_await_phone"}
    await event.edit(
        "➕ " + 𝐛("ADD TELEGRAM ACCOUNT") + "\n"
        "────────────────────────────\n"
        "📱 " + 𝐛("Send Phone Number") + "\n"
        "   " + 𝐬("with country code") + "\n\n"
        "   " + 𝐦("+919876543210") + "\n\n"
        "⚠️ " + 𝐬("otp telegram par aayega (sms nahi)"),
        buttons=[back_btn()],
    )


# ───────────── My Accounts ─────────────
@bot.on(events.CallbackQuery(data=b"my_accounts"))
async def my_accounts_cb(event):
    if not is_admin(event.sender_id):
        return await event.answer("Not authorized", alert=True)

    accts = list_accounts()
    if not accts:
        return await event.edit(
            "🗂 " + 𝐛("NO ACCOUNTS ADDED YET") + "\n\n" +
            𝐬("use ➕ add account to add one"),
            buttons=[back_btn()],
        )

    buttons = []
    for ph in accts:
        buttons.append([Button.inline("🗑 " + 𝐛("Remove") + f" {ph}", f"rm_{ph}".encode())])
    buttons.append(back_btn())

    text = ("🗂 " + 𝐛("SAVED ACCOUNTS") + "\n"
            "────────────────────────────\n" +
            "\n".join(f"• " + 𝐦(p) for p in accts))
    await event.edit(text, buttons=buttons)


@bot.on(events.CallbackQuery(pattern=b"rm_"))
async def rm_account_cb(event):
    if not is_admin(event.sender_id):
        return await event.answer("Not authorized", alert=True)
    phone = event.data.decode()[3:]
    remove_account(phone)
    session_file = f"user_{phone.replace('+','')}.session"
    if os.path.exists(session_file):
        try: os.remove(session_file)
        except Exception: pass
    await event.answer(f"Removed {phone}", alert=True)
    await my_accounts_cb(event)


# ───────────── Report Channel/User ─────────────
@bot.on(events.CallbackQuery(data=b"report_channel"))
async def report_channel_cb(event):
    if not is_admin(event.sender_id):
        return await event.answer("Not authorized", alert=True)
    if not list_accounts():
        return await event.answer("❌ Pehle account add karein", alert=True)
    sessions[event.sender_id] = {"type": "channel", "step": "await_target"}
    await event.edit(
        "📢 " + 𝐛("REPORT CHANNEL/GROUP") + "\n"
        "────────────────────────────\n" +
        𝐬("send the target link or username"),
        buttons=[back_btn()],
    )


@bot.on(events.CallbackQuery(data=b"report_user"))
async def report_user_cb(event):
    if not is_admin(event.sender_id):
        return await event.answer("Not authorized", alert=True)
    if not list_accounts():
        return await event.answer("❌ Pehle account add karein", alert=True)
    sessions[event.sender_id] = {"type": "user", "step": "await_target"}
    await event.edit(
        "👤 " + 𝐛("REPORT USER ACCOUNT") + "\n"
        "────────────────────────────\n" +
        𝐬("send the target username"),
        buttons=[back_btn()],
    )


@bot.on(events.CallbackQuery(pattern=b"reason_"))
async def reason_cb(event):
    if not is_admin(event.sender_id):
        return await event.answer("Not authorized", alert=True)
    key = event.data.decode().split("_", 1)[1]
    s = sessions.get(event.sender_id)
    if not s or "target" not in s:
        return await event.answer("Session expired. /start again.", alert=True)

    label, cls = REPORT_REASONS[key]
    s["reason"] = cls
    s["reason_label"] = label
    s["step"] = "await_count"

    rows, row = [], []
    for n in range(1, 11):
        row.append(Button.inline(str(n), f"count_{n}".encode()))
        if len(row) == 5:
            rows.append(row); row = []
    if row: rows.append(row)
    rows.append([Button.inline("20", b"count_20"),
                 Button.inline("30", b"count_30"),
                 Button.inline("50", b"count_50")])
    rows.append(back_btn())

    await event.edit(
        "✅ " + 𝐛("REASON") + f": {label}\n"
        "🎯 " + 𝐛("TARGET") + f": " + 𝐦(s['target']) + "\n"
        "────────────────────────────\n" +
        𝐬("how many reports?"),
        buttons=rows,
    )


@bot.on(events.CallbackQuery(pattern=b"count_"))
async def count_cb(event):
    if not is_admin(event.sender_id):
        return await event.answer("Not authorized", alert=True)
    try:
        count = int(event.data.decode().split("_")[1])
    except ValueError:
        return await event.answer("Invalid count", alert=True)

    s = sessions.get(event.sender_id)
    if not s or "reason" not in s:
        return await event.answer("Session expired. /start again.", alert=True)

    s["count"] = count
    await event.edit(
        "🚀 " + 𝐛("STARTING REPORTS") + "\n"
        "────────────────────────────\n"
        "🎯 " + 𝐛("Target") + ": " + 𝐦(s['target']) + "\n"
        "📝 " + 𝐛("Reason") + ": " + s['reason_label'] + "\n"
        "🔢 " + 𝐛("Count") + ": " + str(count) + "\n\n"
        "⏳ " + 𝐬("please wait...")
    )
    await execute_reports(event.sender_id, s)
    sessions.pop(event.sender_id, None)


# ───────────── TEXT HANDLER ─────────────
@bot.on(events.NewMessage)
async def text_handler(event):
    if not is_admin(event.sender_id):
        return
    if event.text.startswith("/"):
        return

    s = sessions.get(event.sender_id)
    if not s:
        return

    step = s.get("step")

    # ==== ADD ACCOUNT: phone ====
    if step == "add_await_phone":
        phone = event.text.strip().replace(" ", "")
        if not phone.startswith("+"):
            return await event.reply("❌ " + 𝐛("Phone must start with +") + "\n   " + 𝐦("+919876543210"))
        if phone in list_accounts():
            return await event.reply("⚠️ " + 𝐛("Account already added"))

        s["phone"] = phone
        s["step"] = "add_await_otp_waiting"

        msg = await event.reply("📩 " + 𝐛("Sending OTP...") + "\n⏳ " + 𝐬("please wait"))

        try:
            client = TelegramClient(f"user_{phone.replace('+','')}", BOT_API_ID, BOT_API_HASH)
            await client.connect()
            sent = await client.send_code_request(phone)
            login_clients[event.sender_id] = client
            s["phone_code_hash"] = sent.phone_code_hash
            s["step"] = "add_await_otp"
            await msg.edit(
                "✅ " + 𝐛("OTP SENT") + "\n"
                "────────────────────────────\n"
                "📱 " + 𝐛("Phone") + ": " + 𝐦(phone) + "\n\n" +
                𝐬("send the otp code received on telegram") + "\n"
                "⚠️ " + 𝐬("format: 12345 (no spaces)"),
                buttons=[back_btn()],
            )
        except Exception as e:
            log.exception("send_code failed")
            await msg.edit("❌ " + 𝐛("Failed to send OTP") + f": " + 𝐦(str(e)), buttons=[back_btn()])
            sessions.pop(event.sender_id, None)
            cl = login_clients.pop(event.sender_id, None)
            if cl:
                try: await cl.disconnect()
                except Exception: pass
        return

    # ==== ADD ACCOUNT: OTP ====
    if step == "add_await_otp":
        code = event.text.strip().replace(" ", "")
        client = login_clients.get(event.sender_id)
        if not client:
            sessions.pop(event.sender_id, None)
            return await event.reply("❌ " + 𝐛("Session expired. /start again"))

        try:
            await client.sign_in(
                phone=s["phone"],
                code=code,
                phone_code_hash=s["phone_code_hash"],
            )
        except SessionPasswordNeededError:
            s["step"] = "add_await_2fa"
            return await event.reply(
                "🔐 " + 𝐛("2FA PASSWORD REQUIRED") + "\n"
                "────────────────────────────\n" +
                𝐬("send your telegram 2fa password"),
                buttons=[back_btn()],
            )
        except PhoneCodeInvalidError:
            return await event.reply("❌ " + 𝐛("Invalid OTP") + "\n" + 𝐬("try again:"))
        except PhoneCodeExpiredError:
            sessions.pop(event.sender_id, None)
            return await event.reply("❌ " + 𝐛("OTP expired") + "\n" + 𝐬("try /start again"))
        except Exception as e:
            log.exception("sign_in failed")
            return await event.reply("❌ " + 𝐛("Login error") + f": " + 𝐦(str(e)))

        await finish_add_account(event, s, client)
        return

    # ==== ADD ACCOUNT: 2FA ====
    if step == "add_await_2fa":
        pwd = event.text.strip()
        client = login_clients.get(event.sender_id)
        if not client:
            sessions.pop(event.sender_id, None)
            return await event.reply("❌ " + 𝐛("Session expired. /start again"))

        try:
            await client.sign_in(password=pwd)
        except PasswordHashInvalidError:
            return await event.reply("❌ " + 𝐛("Wrong 2FA password") + "\n" + 𝐬("try again:"))
        except Exception as e:
            log.exception("2fa failed")
            return await event.reply("❌ " + 𝐛("2FA error") + f": " + 𝐦(str(e)))

        await finish_add_account(event, s, client)
        return

    # ==== REPORT: target ====
    if step == "await_target":
        target = event.text.strip()
        if not target:
            return await event.reply("❌ " + 𝐛("Empty input"))
        s["target"] = target
        s["step"] = "await_reason"

        rows = []
        for key, (label, _) in REPORT_REASONS.items():
            rows.append([Button.inline(label, f"reason_{key}".encode())])
        rows.append(back_btn())

        await event.reply(
            "🎯 " + 𝐛("TARGET") + ": " + 𝐦(target) + "\n"
            "────────────────────────────\n" +
            𝐬("choose a report reason") + " 👇",
            buttons=rows,
        )
        return


async def finish_add_account(event, s, client):
    phone = s["phone"]
    try:
        me = await client.get_me()
        add_account(phone, f"user_{phone.replace('+','')}")
        await event.reply(
            "✅ " + 𝐛("ACCOUNT ADDED SUCCESSFULLY") + "\n"
            "────────────────────────────\n"
            "📱 " + 𝐛("Phone") + ": " + 𝐦(phone) + "\n"
            "👤 " + 𝐛("Name") + f": {me.first_name or ''} {me.last_name or ''}\n"
            "🔗 " + 𝐛("Username") + f": @" + (me.username or "N/A") + "\n\n" +
            𝐬("you can now report using this account"),
            buttons=[[Button.inline("🏠 " + 𝐛("Main Menu"), b"back_home")]],
        )
    except Exception as e:
        await event.reply("⚠️ " + 𝐛("Login ok but info failed") + f": " + 𝐦(str(e)))
    finally:
        sessions.pop(event.sender_id, None)
        try: await client.disconnect()
        except Exception: pass
        login_clients.pop(event.sender_id, None)


# ───────────── EXECUTE REPORTS ─────────────
async def execute_reports(user_id: int, s: dict):
    target = s["target"]
    reason = REASON_MAP[s["reason"]]()
    count = s["count"]

    accounts = list_accounts()
    if not accounts:
        return await bot.send_message(user_id, "❌ " + 𝐛("No accounts available"))

    phone = accounts[0]
    session_name = load_accounts()[phone]["session"]

    client = TelegramClient(session_name, BOT_API_ID, BOT_API_HASH)
    try:
        await client.connect()
        if not await client.is_user_authorized():
            await bot.send_message(user_id, "❌ " + 𝐛("Session expired") + f": " + 𝐦(phone))
            return await client.disconnect()
        entity = await client.get_entity(target)
    except Exception as e:
        try: await client.disconnect()
        except Exception: pass
        return await bot.send_message(
            user_id, "❌ " + 𝐛("Cannot find target") + f": " + 𝐦(target) + "\n" + 𝐦(str(e))
        )

    success = failed = 0
    status = await bot.send_message(
        user_id, "⏳ " + 𝐛("Reporting") + f"... 0/{count} " + 𝐬("via") + f" " + 𝐦(phone)
    )

    for i in range(1, count + 1):
        try:
            await client(functions.account.ReportPeerRequest(
                peer=entity,
                reason=reason,
                message="Reported via GOD COMEBACK Bot",
            ))
            success += 1
        except Exception as e:
            failed += 1
            log.warning(f"Report {i} failed: {e}")
        if i % 5 == 0 or i == count:
            try: await status.edit(f"⏳ " + 𝐛("Reporting") + f"... {i}/{count}")
            except Exception: pass
        await asyncio.sleep(2)

    try: await client.disconnect()
    except Exception: pass

    await bot.send_message(
        user_id,
        "✅ " + 𝐛("REPORT COMPLETE") + "\n"
        "────────────────────────────\n"
        "🎯 " + 𝐛("Target") + ": " + 𝐦(target) + "\n"
        "📝 " + 𝐛("Reason") + f": {s['reason_label']}\n"
        "👤 " + 𝐛("Account") + ": " + 𝐦(phone) + "\n"
        "✔️ " + 𝐛("Success") + f": {success}\n"
        "❌ " + 𝐛("Failed") + f": {failed}",
        buttons=[[Button.inline("🏠 " + 𝐛("Main Menu"), b"back_home")]],
    )


if __name__ == "__main__":
    log.info("🔥 GOD COMEBACK Bot running...")
    bot.run_until_disconnected()