from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters.callback_data import CallbackData


class PaymentMethodCallback(CallbackData, prefix="paymethod"):
    amount: int
    method: str

class AddVpnKeyCallback(CallbackData, prefix="addvpn"):
    user_id: int
    country: str
    protocol: str
    period: int

class KeyMenu(CallbackData, prefix="keymenu"):
    step: str
    country: str = ""
    protocol: str = ""
    months: int = 0
    page: int = 1

class VpnKeyShowCallback(CallbackData, prefix="showkey"):
    key_id: int

class DeleteKeyCallback(CallbackData, prefix="deletekey"):
    key_id: int

countries = {
    "netherlands": "Нидерланды 🇳🇱",
    "usa": "США 🇺🇸",
    "germany": "Германия 🇩🇪",
    "latvia": "Латвия 🇱🇻",
    "finland": "Финляндия 🇫🇮",
    "switzerland": "Швейцария 🇨🇭",
    "kazakhstan": "Казахстан 🇰🇿",
    "poland": "Польша 🇵🇱",
    "ukraine": "Украина 🇺🇦",
    "turkey": "Турция 🇹🇷",
    "argentina": "Аргентина 🇦🇷",
    "sweden": "Швеция 🇸🇪",
    "singapore": "Сингапур 🇸🇬",
    "japan": "Япония 🇯🇵"
}

protocols = {
    'vless': 'VLESS',
    'outline': 'Outline (ShadowSocks)',
    'trojan': 'Trojan',
    'wireguard': 'WireGuard'
}

# 🟩 Главное меню
def get_main_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()

    builder.button(text="🌐 Купить VPN")
    builder.button(text="💰 Пополнить баланс")
    builder.button(text="👤 Профиль")
    builder.button(text="🛠 Поддержка")
    builder.button(text="🔸 Помощь (FAQ)")

    builder.adjust(1, 2, 2)

    return builder.as_markup(resize_keyboard=True)

# Выбор страны
def get_counties_keyboard(is_admin: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    prefix = "add_vpn_country_" if is_admin else "country_"

    for code, text in countries.items():
        if code in {"germany", "netherlands"}:
            text = f"🔥 {text}"
        builder.button(text=text, callback_data=f"{prefix}{code}")

    builder.adjust(2)
    return builder.as_markup()

# Выбор протокола
def get_protocols_keyboard(is_admin: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    prefix = "add_vpn_protocol_" if is_admin else "protocol_"

    for code, text in protocols.items():
        if code == "vless":
            text = f"🔥 {text}"
        builder.button(text=text, callback_data=f"{prefix}{code}")

    builder.button(text="В чём разница протоколов?", callback_data="protocols_difference")
    builder.adjust(1)
    return builder.as_markup()

# Пополнение баланса
def get_balance_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for amount in [200, 400, 820, 1340]:
        builder.button(text=f"{amount} ₽", callback_data=f"amount_{amount}")

    builder.button(text="🎁 Активировать промокод", callback_data="activate_promo_code")
    builder.button(text="💵 Ввести другую сумму", callback_data="custom_amount")
    builder.button(text="◀️ Назад", callback_data="back_to_main")

    builder.adjust(3, 1)
    return builder.as_markup()

# Профиль пользователя
def get_profile_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text="🌐 Мои VPN", callback_data="my_vpn")
    builder.button(text="🏆 Рефералы (бонусы)", callback_data="referrals")
    builder.button(text="🎁 Активировать промокод", callback_data="activate_promo_code")
    builder.button(text="◀️ Назад", callback_data="back_to_main")

    builder.adjust(1)
    return builder.as_markup()

# FAQ и ссылки
def get_faq_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text="📋 Ответы на вопросы", url='https://teletype.in/@ddonate/NvQlbH_TBh6')
    builder.button(text="⚖️ Пользовательское соглашение", url='https://reductovpn.pro/terms.pdf')
    builder.button(text="🚫 Нет моего вопроса", url='https://t.me/reductosupbot')

    builder.adjust(1)
    return builder.as_markup()

# Админка
def get_admin_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text="🔍 Найти пользователя по ID", callback_data='admin_find_user')
    builder.button(text="📊 Статистика", callback_data='admin_stats')
    builder.button(text="🔑 Ключи для автовыдачи", callback_data='keys_admin')
    builder.button(text="➕ Добавить ключ", callback_data='admin_add_keys')

    builder.adjust(1)
    return builder.as_markup()

# Клавиатура профиля юзера для админа
def get_user_profile_keyboard(user_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text='💰 Изменить баланс', callback_data=f'admin_add_balance_{user_id}')
    builder.button(text='🌐 Выдать VPN', callback_data=f'admin_add_vpn_{user_id}')
    builder.button(text='🗂 Управление VPN', callback_data=f'admin_manage_vpn_{user_id}')
    builder.button(text='📝 Отправить сообщение', callback_data=f'admin_message_{user_id}')
    builder.button(text='◀️ Назад', callback_data='admin_main')

    builder.adjust(1)
    return builder.as_markup()

def get_back_admin_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text='◀️ Назад', callback_data='admin_main')
    return builder.as_markup()

def get_vpn_manage_keyboard(user_id: int, key_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text='❌ Удалить ключ', callback_data=f'admin_vpn_delete_{key_id}')
    builder.button(text='◀️ Назад', callback_data=f'admin_user_profile_{user_id}')

    builder.adjust(1)
    return builder.as_markup()

def get_back_user_profile_keyboard(user_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text='◀️ Назад', callback_data=f'admin_user_profile_{user_id}')
    return builder.as_markup()

def get_subscription_plans_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text=f"1 месяц - 199 ₽", callback_data=f"plan_1_199")
    builder.button(text=f"3 месяца - 399 ₽ (-7%)", callback_data=f"plan_3_399")

    builder.button(text=f"6 месяцев - 819 ₽ (-15%)", callback_data=f"plan_6_819")
    builder.button(text=f"1 год - 1339 ₽ (-30%)", callback_data=f"plan_12_1339")

    builder.button(text="◀️ Назад", callback_data="back_to_main")

    builder.adjust(2)
    return builder.as_markup()

def get_period_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text=f"1 месяц", callback_data=f"period_1")
    builder.button(text=f"3 месяца", callback_data=f"period_3")

    builder.button(text=f"6 месяцев", callback_data=f"period_6")
    builder.button(text=f"1 год", callback_data=f"period_12")

    builder.adjust(2)
    return builder.as_markup()

def get_vpn_keys_keyboard(vpn_keys: list, is_admin: bool = False, user_id: int | None = None) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for key in vpn_keys:
        text = f"{key.country} - {protocols[key.type.value]}"
        callback_prefix = "admin_vpn_key" if is_admin else "vpn_key"
        callback_data = f"{callback_prefix}_{key.id}"
        builder.button(text=text, callback_data=callback_data)
    
    if is_admin and user_id is not None:
        builder.button(text="◀️ Назад", callback_data=f'admin_user_profile_{user_id}')
    else:
        builder.button(text="◀️ Назад", callback_data='back_to_profile')

    builder.adjust(1)
    return builder.as_markup()

def get_cancel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отмена", callback_data="cancel")
    return builder.as_markup()

def get_payment_keyboard(payment_url: str, transactionId: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Перейти к оплате", url=payment_url)
    builder.button(text="🔄 Проверить платёж", callback_data=f'check_payment_{transactionId}')
    builder.adjust(1)
    return builder.as_markup()

def get_support_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text="Вывести", url="https://t.me/reductosupbot")
    builder.button(text="◀️ Назад", callback_data='back_to_profile')

    builder.adjust(1)
    return builder.as_markup()

def get_back_profile_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад", callback_data='back_to_profile')

    return builder.as_markup()

def get_back_protocols() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text='◀️ Назад', callback_data=f'to_protocols')
    return builder.as_markup()

def faq_key() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text='Как использовать ключ?', callback_data=f'how_use_key')
    return builder.as_markup()

def faq_key_instructions() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text='IOS', url="https://teletype.in/@reductovpn/adNX3nsSgTk")
    builder.button(text='ANDROID', url="https://teletype.in/@reductovpn/ljWAcWkALsp")
    builder.button(text='WINDOWS', url="https://teletype.in/@reductovpn/fYdx-rixf3F")
    builder.button(text='MAC', url="https://t.me/reductosupbot")
    builder.adjust(1)
    return builder.as_markup()

def get_vpn_add_keyboard(user_id: int, country: str, protocol: str, period: int):
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🌐 Выдать VPN",
        callback_data=AddVpnKeyCallback(
            user_id=user_id,
            country=country,
            protocol=protocol,
            period=period
        )
    )
    builder.adjust(1)
    return builder.as_markup()

def get_payment_methods_keyboard(amount: int, payment_url: str):
    builder = InlineKeyboardBuilder()
    builder.button(text="СБП", callback_data=PaymentMethodCallback(amount=amount, method="sbp"))
    builder.button(text="Telegram Stars", callback_data=PaymentMethodCallback(amount=amount, method="stars"))
    builder.button(text="Crypto Bot", url=payment_url)#callback_data=PaymentMethodCallback(amount=amount, method="crypto"))    
    builder.button(text="◀️ Назад", callback_data="back_to_add_balance")
    builder.adjust(1)
    return builder.as_markup()

def get_payment_keyboard_url(payment_url: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Перейти к оплате", url=payment_url)
    builder.adjust(1)
    return builder.as_markup()

def payment_tgstars_keyboard(amount: int):  
    builder = InlineKeyboardBuilder()  
    builder.button(text=f"Оплатить {amount} ⭐️", pay=True)
  
    return builder.as_markup()


def viewkeys_countries_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for code, name in countries.items():
        builder.button(
            text=name,
            callback_data=KeyMenu(step="protocol", country=code, protocol="", months=0)
        )
    builder.adjust(2)
    return builder.as_markup()

def viewkeys_protocols_kb(country: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for code, name in protocols.items():
        builder.button(
            text=name,
            callback_data=KeyMenu(step="period", country=country, protocol=code, months=0)
        )
    builder.button(
        text="◀️ Назад",
        callback_data=KeyMenu(step="country", country="", protocol="", months=0)
    )
    return builder.adjust(1).as_markup()


def viewkeys_period_kb(country: str, protocol: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for m in [1, 3, 6, 12]:
        builder.button(
            text=f"{m} мес",
            callback_data=KeyMenu(step="done", country=country, protocol=protocol, months=m)
        )
    builder.button(
        text="◀️ Назад",
        callback_data=KeyMenu(step="protocol", country=country, protocol="", months=0)
    )
    return builder.adjust(2).as_markup()


def get_paginated_keyboard(keys, current_page=1, items_per_page=15):
    builder = InlineKeyboardBuilder()
    total_items = len(keys)
    start_index = (current_page - 1) * items_per_page
    end_index = start_index + items_per_page
    keys_on_page = keys[start_index:end_index]

    for key in keys_on_page:
        builder.button(
            text=f"{key.key[:10]}..." if len(key.key) > 10 else key.key,
            callback_data=VpnKeyShowCallback(key_id=key.id)
        )

    builder.adjust(1)

    reverse_countries = {value: key for key, value in countries.items()}
    country_code = reverse_countries.get(keys[0].country, None)

    nav_buttons = []
    if current_page > 1:
        nav_buttons.append(InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data=KeyMenu(step="done", country=country_code, protocol=keys[0].type.value, months=int(keys[0].months), page=current_page - 1).pack()
        ))
    if end_index < total_items:
        nav_buttons.append(InlineKeyboardButton(
            text="➡️ Вперед",
            callback_data=KeyMenu(step="done", country=country_code, protocol=keys[0].type.value, months=int(keys[0].months), page=current_page + 1).pack()
        ))

    if nav_buttons:
        builder.row(*nav_buttons)


    builder.row(InlineKeyboardButton(
        text="◀️ Назад",
        callback_data=KeyMenu(step="period", country=country_code, protocol=keys[0].type.value, months=int(keys[0].months)).pack()
    ))
    
    return builder.as_markup()