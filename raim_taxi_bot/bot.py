import asyncio
import logging
import math
import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from config import BOT_TOKEN, ADMIN_IDS
import database as db
import keyboards as kb
from locales import TEXTS
from states import RegisterState, OrderState, SettingsState, AdminState

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 1)


async def get_user_lang(telegram_id: int) -> str:
    user = await db.get_user(telegram_id)
    if user and user[4] in TEXTS:
        return user[4]
    return "uz"


# --- 1. START, ID VA RO'YXATDAN O'TISH ---
@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user = await db.get_user(message.from_user.id)
    if user:
        lang = user[4] if user[4] in TEXTS else "uz"
        await message.answer(
            TEXTS[lang]["welcome"].format(name=user[2]),
            reply_markup=kb.main_menu_kb(lang)
        )
    else:
        await message.answer(
            "Assalomu alaykum! Taksi botiga xush kelibsiz.\nЗдравствуйте! Добро пожаловать в такси-бот.\n\nTilni tanlang / Выберите язык:",
            reply_markup=kb.lang_kb()
        )
        await state.set_state(RegisterState.language)


@dp.message(Command("id"))
async def get_my_id(message: Message):
    await message.answer(f"Sizning Telegram ID / Ваш Telegram ID: `{message.from_user.id}`", parse_mode="Markdown")


@dp.callback_query(RegisterState.language, F.data.startswith("lang_"))
async def process_lang(call: CallbackQuery, state: FSMContext):
    lang = call.data.split("_")[1]
    await state.update_data(language=lang)
    await call.message.answer(TEXTS[lang]["send_phone_prompt"], reply_markup=kb.phone_kb(lang))
    await state.set_state(RegisterState.phone)
    await call.answer()


@dp.message(RegisterState.phone, F.contact)
async def process_phone(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("language", "uz")
    phone = message.contact.phone_number
    await db.add_user(
        telegram_id=message.from_user.id,
        full_name=message.from_user.full_name,
        phone=phone,
        language=lang
    )
    await state.clear()
    await message.answer(TEXTS[lang]["registered"], reply_markup=kb.main_menu_kb(lang))


@dp.message(F.text.in_(["❌ Bekor qilish", "❌ Отмена"]))
async def cancel_action(message: Message, state: FSMContext):
    await state.clear()
    lang = await get_user_lang(message.from_user.id)
    await message.answer(TEXTS[lang]["cancelled"], reply_markup=kb.main_menu_kb(lang))


# --- 2. ASOSIY MENYU FUNKSIYALARI ---
@dp.message(F.text.in_(["💰 Tariflar", "💰 Тарифы"]))
async def show_tariffs(message: Message):
    lang = await get_user_lang(message.from_user.id)
    t = TEXTS[lang]
    tariffs = await db.get_tariffs()
    text = t["tariffs_title"]
    for item in tariffs:
        text += t["tariff_row"].format(name=item[1], base=int(item[2]), km=int(item[3]))
    await message.answer(text, parse_mode="Markdown")


@dp.message(F.text.in_(["📋 Mening buyurtmalarim", "📋 Мои заказы"]))
async def my_orders(message: Message):
    lang = await get_user_lang(message.from_user.id)
    t = TEXTS[lang]
    async with aiosqlite.connect(db.DB_NAME) as conn:
        cursor = await conn.execute(
            "SELECT id, pickup_address, dropoff_address, total_price, status, created_at FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 5",
            (message.from_user.id,)
        )
        orders = await cursor.fetchall()
    if not orders:
        await message.answer(t["no_orders"])
        return
    text = t["orders_title"]
    for o in orders:
        text += t["order_row"].format(
            id=o[0], status=o[4], pickup=o[1], dropoff=o[2], price=int(o[3]), date=o[5]
        )
    await message.answer(text, parse_mode="Markdown")


@dp.message(F.text.in_(["ℹ️ Yordam", "ℹ️ Помощь"]))
async def help_cmd(message: Message):
    lang = await get_user_lang(message.from_user.id)
    await message.answer(TEXTS[lang]["help_text"])


# --- 3. SOZLAMALAR BO'LIMI ---
@dp.message(F.text.in_(["⚙️ Sozlamalar", "⚙️ Настройки"]))
async def settings_menu(message: Message):
    user = await db.get_user(message.from_user.id)
    if not user:
        await message.answer(TEXTS["uz"]["register_first"])
        return

    lang = user[4] if user[4] in TEXTS else "uz"
    text = TEXTS[lang]["settings_info"].format(name=user[2], phone=user[3])
    await message.answer(text, parse_mode="Markdown", reply_markup=kb.settings_kb(lang))


@dp.callback_query(F.data == "set_lang")
async def change_lang_start(call: CallbackQuery):
    lang = await get_user_lang(call.from_user.id)
    await call.message.edit_text(TEXTS[lang]["choose_lang"], reply_markup=kb.lang_kb())
    await call.answer()


@dp.callback_query(F.data.startswith("lang_"))
async def change_lang_finish(call: CallbackQuery):
    new_lang = call.data.split("_")[1]
    async with aiosqlite.connect(db.DB_NAME) as conn:
        await conn.execute("UPDATE users SET language = ? WHERE telegram_id = ?", (new_lang, call.from_user.id))
        await conn.commit()

    await call.message.delete()
    await call.message.answer(TEXTS[new_lang]["lang_changed"], reply_markup=kb.main_menu_kb(new_lang))
    await call.answer()


@dp.callback_query(F.data == "set_phone")
async def change_phone_start(call: CallbackQuery, state: FSMContext):
    lang = await get_user_lang(call.from_user.id)
    await call.message.answer(TEXTS[lang]["send_new_phone"], reply_markup=kb.phone_kb(lang))
    await state.set_state(SettingsState.change_phone)
    await call.answer()


@dp.message(SettingsState.change_phone, F.contact)
async def change_phone_finish(message: Message, state: FSMContext):
    new_phone = message.contact.phone_number
    async with aiosqlite.connect(db.DB_NAME) as conn:
        await conn.execute("UPDATE users SET phone = ? WHERE telegram_id = ?", (new_phone, message.from_user.id))
        await conn.commit()

    lang = await get_user_lang(message.from_user.id)
    await state.clear()
    await message.answer(TEXTS[lang]["phone_updated"], reply_markup=kb.main_menu_kb(lang))


# --- 4. TAKSI CHAQIRISH JARAYONI ---
@dp.message(F.text.in_(["🚖 Taksi chaqirish", "🚖 Заказать такси"]))
async def start_order(message: Message, state: FSMContext):
    user = await db.get_user(message.from_user.id)
    if not user:
        await message.answer(TEXTS["uz"]["register_first"])
        return
    lang = user[4] if user[4] in TEXTS else "uz"
    await state.update_data(lang=lang)
    await message.answer(TEXTS[lang]["ask_pickup"], reply_markup=kb.location_kb(lang))
    await state.set_state(OrderState.pickup)


@dp.message(OrderState.pickup)
async def process_pickup(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "uz")
    if message.location:
        pickup_text = f"Lokatsiya ({message.location.latitude}, {message.location.longitude})"
        await state.update_data(pickup=pickup_text, lat1=message.location.latitude, lon1=message.location.longitude)
    else:
        await state.update_data(pickup=message.text, lat1=None, lon1=None)

    await message.answer(TEXTS[lang]["ask_dropoff"], reply_markup=kb.location_kb(lang))
    await state.set_state(OrderState.dropoff)


@dp.message(OrderState.dropoff)
async def process_dropoff(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "uz")
    distance = 5.0

    if message.location:
        dropoff_text = f"Lokatsiya ({message.location.latitude}, {message.location.longitude})"
        if data.get("lat1") is not None:
            distance = max(
                1.0,
                calculate_distance(data["lat1"], data["lon1"], message.location.latitude, message.location.longitude)
            )
    else:
        dropoff_text = message.text

    await state.update_data(dropoff=dropoff_text, distance=distance)
    await message.answer(TEXTS[lang]["ask_notes"], reply_markup=kb.skip_notes_kb(lang))
    await state.set_state(OrderState.notes)


@dp.message(OrderState.notes)
async def process_notes(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "uz")
    notes = TEXTS[lang]["no_notes"] if message.text in ["➡️ O'tkazib yuborish", "➡️ Пропустить"] else message.text
    await state.update_data(notes=notes)

    tariffs = await db.get_tariffs()
    await message.answer(TEXTS[lang]["choose_tariff"], reply_markup=kb.tariffs_inline_kb(tariffs, lang))
    await state.set_state(OrderState.tariff)


@dp.callback_query(OrderState.tariff, F.data.startswith("tariff_"))
async def process_tariff(call: CallbackQuery, state: FSMContext):
    tariff_id = int(call.data.split("_")[1])
    data = await state.get_data()
    lang = data.get("lang", "uz")

    async with aiosqlite.connect(db.DB_NAME) as conn:
        cursor = await conn.execute("SELECT * FROM tariffs WHERE id = ?", (tariff_id,))
        tariff = await cursor.fetchone()

    distance = data["distance"]
    total_price = round(tariff[2] + (distance * tariff[3]), -2)

    await state.update_data(tariff_id=tariff_id, tariff_name=tariff[1], total_price=total_price)

    summary = TEXTS[lang]["order_summary"].format(
        pickup=data["pickup"],
        dropoff=data["dropoff"],
        distance=distance,
        tariff=tariff[1],
        notes=data["notes"],
        price=int(total_price)
    )
    await call.message.edit_text(summary, parse_mode="Markdown", reply_markup=kb.confirm_order_kb(lang))
    await state.set_state(OrderState.confirm)
    await call.answer()


@dp.callback_query(OrderState.confirm, F.data == "cancel_order")
async def cancel_order_cb(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "uz")
    await state.clear()
    await call.message.edit_text(TEXTS[lang]["order_cancelled"])
    await call.message.answer(TEXTS[lang]["main_menu"], reply_markup=kb.main_menu_kb(lang))
    await call.answer()


@dp.callback_query(OrderState.confirm, F.data == "confirm_order")
async def confirm_order_cb(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "uz")
    user = await db.get_user(call.from_user.id)

    order_id = await db.create_order(
        user_id=call.from_user.id,
        tariff_id=data["tariff_id"],
        pickup=data["pickup"],
        dropoff=data["dropoff"],
        notes=data["notes"],
        distance=data["distance"],
        price=data["total_price"]
    )
    await state.clear()
    await call.message.edit_text(TEXTS[lang]["order_accepted_client"].format(id=order_id))
    await call.message.answer(TEXTS[lang]["main_menu"], reply_markup=kb.main_menu_kb(lang))
    await call.answer()

    order_msg = (
        f"🚨 **YANGI BUYURTMA #{order_id}**\n\n"
        f"👤 Mijoz: {user[2]} ({user[3]})\n"
        f"📍 Qayerdan: {data['pickup']}\n"
        f"🏁 Qayerga: {data['dropoff']}\n"
        f"🚘 Tarif: {data['tariff_name']}\n"
        f"📝 Izoh: {data['notes']}\n"
        f"💵 Narx: {int(data['total_price'])} so'm"
    )

    async with aiosqlite.connect(db.DB_NAME) as conn:
        cursor = await conn.execute("SELECT telegram_id FROM drivers WHERE is_active = 1")
        drivers = await cursor.fetchall()

    for d in drivers:
        try:
            await bot.send_message(d[0], order_msg, parse_mode="Markdown", reply_markup=kb.driver_order_kb(order_id))
        except Exception as e:
            logging.error(f"Haydovchiga yuborishda xatolik: {e}")

    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, f"[ADMIN XABARNOMA]\n{order_msg}", parse_mode="Markdown")
        except Exception:
            pass


# --- 5. HAYDOVCHI FUNKSIYALARI ---
@dp.callback_query(F.data.startswith("accept_"))
async def driver_accept_order(call: CallbackQuery):
    order_id = int(call.data.split("_")[1])
    driver_tg_id = call.from_user.id

    async with aiosqlite.connect(db.DB_NAME) as conn:
        cursor = await conn.execute("SELECT status, user_id FROM orders WHERE id = ?", (order_id,))
        order = await cursor.fetchone()

        if not order or order[0] != "Kutilmoqda":
            await call.answer("⚠️ Bu buyurtma allaqachon olingan yoki bekor qilingan!", show_alert=True)
            return

        cursor_d = await conn.execute(
            "SELECT full_name, phone, car_model, car_number FROM drivers WHERE telegram_id = ?",
            (driver_tg_id,)
        )
        driver = await cursor_d.fetchone()

        await conn.execute(
            "UPDATE orders SET driver_id = ?, status = 'Haydovchi biriktirildi' WHERE id = ?",
            (driver_tg_id, order_id)
        )
        await conn.commit()

    await call.message.edit_text(
        f"✅ Siz #{order_id} buyurtmani qabul qildingiz!\nHolatni o'zgartirish uchun quyidagi tugmalardan foydalaning:",
        reply_markup=kb.driver_status_kb(order_id)
    )
    await call.answer()

    if driver:
        client_lang = await get_user_lang(order[1])
        car_info = f"{driver[2]} {driver[3]}".strip()
        client_msg = TEXTS[client_lang]["driver_assigned"].format(
            id=order_id, name=driver[0], phone=driver[1], car=car_info
        )
        await bot.send_message(order[1], client_msg, parse_mode="Markdown")


@dp.callback_query(F.data.startswith("status_"))
async def driver_update_status(call: CallbackQuery):
    _, order_id, new_status = call.data.split("_")
    order_id = int(order_id)

    async with aiosqlite.connect(db.DB_NAME) as conn:
        await conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
        cursor = await conn.execute("SELECT user_id FROM orders WHERE id = ?", (order_id,))
        user_id = (await cursor.fetchone())[0]
        await conn.commit()

    client_lang = await get_user_lang(user_id)
    await bot.send_message(
        user_id,
        TEXTS[client_lang]["status_updated"].format(id=order_id, status=new_status),
        parse_mode="Markdown"
    )

    if new_status == "Tugallandi":
        await call.message.edit_text(f"🏁 Buyurtma #{order_id} muvaffaqiyatli tugallandi!")
    await call.answer(f"Holat '{new_status}' ga o'zgartirildi.")


# --- 6. ADMIN PANEL (/admin) ---
@dp.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    await message.answer("🛠 **Admin Panel**", parse_mode="Markdown", reply_markup=kb.admin_menu_kb())


@dp.callback_query(F.data == "admin_stats")
async def admin_stats(call: CallbackQuery):
    if call.from_user.id not in ADMIN_IDS:
        return
    async with aiosqlite.connect(db.DB_NAME) as conn:
        users_cnt = (await (await conn.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
        drivers_cnt = (await (await conn.execute("SELECT COUNT(*) FROM drivers")).fetchone())[0]
        orders_cnt = (await (await conn.execute("SELECT COUNT(*) FROM orders")).fetchone())[0]
        revenue = (await (await conn.execute("SELECT SUM(total_price) FROM orders WHERE status = 'Tugallandi'")).fetchone())[0] or 0

    text = (
        f"📊 **Bot Statistikasi:**\n\n"
        f"👥 Foydalanuvchilar: {users_cnt}\n"
        f"🚖 Haydovchilar: {drivers_cnt}\n"
        f"📦 Jami buyurtmalar: {orders_cnt}\n"
        f"💰 Tugallangan buyurtmalar tushumi: {int(revenue)} so'm"
    )
    await call.message.edit_text(text, parse_mode="Markdown", reply_markup=kb.admin_menu_kb())
    await call.answer()


@dp.callback_query(F.data == "admin_orders")
async def admin_active_orders(call: CallbackQuery):
    if call.from_user.id not in ADMIN_IDS:
        return
    async with aiosqlite.connect(db.DB_NAME) as conn:
        cursor = await conn.execute(
            "SELECT id, pickup_address, dropoff_address, status, total_price FROM orders ORDER BY id DESC LIMIT 10"
        )
        orders = await cursor.fetchall()

    text = "📦 **Oxirgi 10 ta buyurtma:**\n\n"
    for o in orders:
        text += f"#{o[0]} | {o[3]} | {int(o[4])} so'm\n📍 {o[1]} ➡️ {o[2]}\n\n"
    await call.message.edit_text(text if orders else "Buyurtmalar yo'q.", reply_markup=kb.admin_menu_kb())
    await call.answer()


@dp.callback_query(F.data == "admin_add_driver")
async def admin_add_driver_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id not in ADMIN_IDS:
        return
    await call.message.answer("Haydovchining Telegram ID raqamini kiriting:")
    await state.set_state(AdminState.add_driver_id)
    await call.answer()


@dp.message(AdminState.add_driver_id)
async def admin_driver_id(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Iltimos, faqat raqamlardan iborat Telegram ID kiriting:")
        return
    await state.update_data(tg_id=int(message.text))
    await message.answer("Haydovchining ism-familiyasini kiriting:")
    await state.set_state(AdminState.add_driver_name)


@dp.message(AdminState.add_driver_name)
async def admin_driver_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Haydovchining telefon raqamini kiriting:")
    await state.set_state(AdminState.add_driver_phone)


@dp.message(AdminState.add_driver_phone)
async def admin_driver_phone(message: Message, state: FSMContext):
    await state.update_data(phone=message.text)
    await message.answer("Mashina rusumi va davlat raqamini kiriting (masalan: Cobalt 01 A 777 AA):")
    await state.set_state(AdminState.add_driver_car)


@dp.message(AdminState.add_driver_car)
async def admin_driver_finish(message: Message, state: FSMContext):
    data = await state.get_data()
    async with aiosqlite.connect(db.DB_NAME) as conn:
        await conn.execute(
            "INSERT OR REPLACE INTO drivers (telegram_id, full_name, phone, car_model, car_number) VALUES (?, ?, ?, ?, ?)",
            (data["tg_id"], data["name"], data["phone"], message.text, "")
        )
        await conn.commit()
    lang = await get_user_lang(message.from_user.id)
    await state.clear()
    await message.answer("✅ Haydovchi muvaffaqiyatli qo'shildi!", reply_markup=kb.main_menu_kb(lang))


async def main():
    await db.init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
