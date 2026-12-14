from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from locales import TEXTS


def lang_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang_uz"),
            InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")
        ]
    ])


def phone_kb(lang: str = "uz"):
    t = TEXTS.get(lang, TEXTS["uz"])
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t["send_phone_btn"], request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True
    )


def main_menu_kb(lang: str = "uz"):
    t = TEXTS.get(lang, TEXTS["uz"])
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t["taxi_btn"])],
            [KeyboardButton(text=t["orders_btn"]), KeyboardButton(text=t["tariffs_btn"])],
            [KeyboardButton(text=t["settings_btn"]), KeyboardButton(text=t["help_btn"])]
        ],
        resize_keyboard=True
    )


def location_kb(lang: str = "uz"):
    t = TEXTS.get(lang, TEXTS["uz"])
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t["send_loc_btn"], request_location=True)],
            [KeyboardButton(text=t["cancel_btn"])]
        ],
        resize_keyboard=True
    )


def skip_notes_kb(lang: str = "uz"):
    t = TEXTS.get(lang, TEXTS["uz"])
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t["skip_btn"])],
            [KeyboardButton(text=t["cancel_btn"])]
        ],
        resize_keyboard=True
    )


def tariffs_inline_kb(tariffs, lang: str = "uz"):
    t = TEXTS.get(lang, TEXTS["uz"])
    buttons = []
    for item in tariffs:
        buttons.append([InlineKeyboardButton(
            text=t["tariff_btn_fmt"].format(name=item[1], base=int(item[2])),
            callback_data=f"tariff_{item[0]}"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_order_kb(lang: str = "uz"):
    t = TEXTS.get(lang, TEXTS["uz"])
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=t["confirm_btn"], callback_data="confirm_order"),
            InlineKeyboardButton(text=t["cancel_btn"], callback_data="cancel_order")
        ]
    ])


def settings_kb(lang: str = "uz"):
    t = TEXTS.get(lang, TEXTS["uz"])
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t["change_lang_btn"], callback_data="set_lang")],
        [InlineKeyboardButton(text=t["change_phone_btn"], callback_data="set_phone")]
    ])


def driver_order_kb(order_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Qabul qilish / Принять", callback_data=f"accept_{order_id}")]
    ])


def driver_status_kb(order_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚗 Yo'lda (mijoz oldiga)", callback_data=f"status_{order_id}_Yo'lda")],
        [InlineKeyboardButton(text="📍 Yetib keldim", callback_data=f"status_{order_id}_Yetib keldi")],
        [InlineKeyboardButton(text="🏁 Tugallandi", callback_data=f"status_{order_id}_Tugallandi")]
    ])


def admin_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats")],
        [InlineKeyboardButton(text="📦 Faol buyurtmalar", callback_data="admin_orders")],
        [InlineKeyboardButton(text="➕ Haydovchi qo'shish", callback_data="admin_add_driver")]
    ])
