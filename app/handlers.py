from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import CommandStart, Command
from .catalog import search_products, PRODUCTS
from .prompts import SYSTEM_PROMPT
from . import config
import httpx

router = Router()

def main_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="قیمت و خرید"), KeyboardButton(text="ارسال/مرجوعی")],
            [KeyboardButton(text="اپراتور انسانی")],
        ],
        resize_keyboard=True
    )

@router.message(CommandStart())
async def start(m: Message):
    await m.answer(
        "سلام! من «همگفت» هستم 😊\nچطور کمکتون کنم؟",
        reply_markup=main_kb()
    )

@router.message(Command("help"))
async def help_cmd(m: Message):
    await m.answer("دستورات: /start /help\nبرای خرید نام/کد محصول را بفرستید یا از منو استفاده کنید.")

@router.message(F.text.in_(["قیمت و خرید"]))
async def price_flow(m: Message):
    text = (
        "عالی! درباره کدام محصول می‌خواید بدونید؟\n"
        "• تیشرت آبی (SKU-TS-01)\n"
        "• کت مشکی (SKU-JK-02)\n"
        "• کفش اسپرت (SKU-SN-03)\n\n"
        "اگر نام یا کد دیگری مدنظر دارید، همینجا بنویسید."
    )
    await m.answer(text)

@router.message(F.text.in_(["ارسال/مرجوعی"]))
async def faq_flow(m: Message):
    text = (
        "📦 ارسال: تهران ۱–۲ روز کاری، شهرستان ۲–۴ روز.\n"
        "↩️ مرجوعی: تا ۷ روز با بسته‌بندی سالم.\n"
        "💳 پرداخت: فقط لینک امن زرین‌پال/آی‌دی‌پی (کارت‌به‌کارت نداریم).\n"
        "مایلید لینک پرداخت محصول رو بفرستم؟"
    )
    await m.answer(text)

@router.message(F.text.in_(["اپراتور انسانی"]))
async def human_flow(m: Message):
    await m.answer("باشه، شما رو به همکار انسانی وصل می‌کنم. لطفاً موضوع دقیق رو بفرستید.")
    if config.ADMIN_CHAT_ID:
        try:
            await m.bot.send_message(config.ADMIN_CHAT_ID, f"درخواست اپراتور انسانی از @{m.from_user.username or 'بدون_یوزرنیم'} (chat_id={m.chat.id})")
        except Exception:
            pass

async def openai_answer(user_text: str, user_name: str = "", user_city: str = "") -> str:
    catalog = "\n".join([f"- {p.title} ({p.sku}) -- {p.price:,} ت" for p in PRODUCTS]).replace(",", "،")
    content = f"نام: {user_name or 'نامشخص'} / شهر: {user_city or 'نامشخص'} / پیام: {user_text}"
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\nکاتالوگ محصولات:\n" + catalog + "\n\nفرمت پاسخ: فارسی، کوتاه و مرحله‌ای + یک CTA."},
        {"role": "user", "content": content}
    ]
    headers = {
        "Authorization": f"Bearer {config.OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    body = {
        "model": "gpt-4o-mini",
        "temperature": 0.3,
        "messages": messages
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body)
        r.raise_for_status()
        data = r.json()
    return (data.get("choices",[{}])[0].get("message",{}).get("content","") or "متوجه نشدم، لطفاً واضح‌تر بفرمایید.").strip()

@router.message(F.text)
async def any_text(m: Message):
    user_text = (m.text or "").strip()

    hits = search_products(user_text)
    if len(hits) == 1:
        p = hits[0]
        msg = (
            f"{p.title} ({p.sku}) -- {p.price:,} ت\n"
            f"برای پرداخت امن: {p.pay_link}\n"
            f"توضیح: {p.desc}\n"
            f"مایلید لینک رو براتون ارسال کنم یا راهنمای سایزبندی رو ببینید؟"
        ).replace(",", "،")
        await m.answer(msg, reply_markup=main_kb())
        return

    if "ارسال" in user_text or "مرجوع" in user_text or "پرداخت" in user_text:
        await faq_flow(m)
        return

    try:
        answer = await openai_answer(user_text, user_name=(m.from_user.full_name or ""))
        await m.answer(answer, reply_markup=main_kb())
    except Exception:
        await m.answer("مشکلی پیش اومد؛ لطفاً دوباره بپرسید یا «اپراتور انسانی» رو انتخاب کنید.", reply_markup=main_kb())