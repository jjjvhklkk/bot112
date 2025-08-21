from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime, timedelta, timezone
from dateutil.relativedelta import relativedelta

import app.keyboards as kb
import app.database.requests as db

admin_router = Router()

class findUser(StatesGroup):
    user_id = State()
    balance = State()
    message = State()

class addVPN(StatesGroup):
    country = State()
    protocol = State()
    period = State()
    key = State()

class addUserVPN(StatesGroup):
    country = State()
    protocol = State()
    period = State()
    key = State()

class addKey(StatesGroup):
    wait = State()

@admin_router.message(Command('admin'), flags={"admin_only": True})
async def admin_menu(message: Message):
    await message.answer('👑 *Панель администратора*\n\nВыберите действие', reply_markup=kb.get_admin_keyboard())

@admin_router.callback_query(kb.AddVpnKeyCallback.filter())
async def on_add_vpn_key_click(callback: CallbackQuery, callback_data: kb.AddVpnKeyCallback, state: FSMContext):
    await state.update_data(
        user_id=callback_data.user_id,
        country=callback_data.country,
        protocol=callback_data.protocol,
        period=callback_data.period
    )
    await state.set_state(addKey.wait)
    await callback.message.edit_text(
        'Введите ключ'
    )

@admin_router.callback_query(F.data.startswith('keys_admin'))
async def admin_handler(callback: CallbackQuery):
    await callback.message.edit_text("🌍 Выберите страну:", reply_markup=kb.viewkeys_countries_kb())

# @admin_router.callback_query(kb.KeyMenu.filter(F.step == "country"))
# async def country_step(callback: CallbackQuery):
#     await callback.message.edit_text("🌍 Выберите страну:", reply_markup=kb.viewkeys_countries_kb())

# @admin_router.callback_query(kb.KeyMenu.filter(F.step == "protocol"))
# async def protocol_step(callback: CallbackQuery, callback_data: kb.KeyMenu):
#     await callback.message.edit_text(
#         f"🌍 Страна: {callback_data.country}\n🔌 Выберите протокол:",
#         reply_markup=kb.viewkeys_protocols_kb(callback_data.country)
#     )

# @admin_router.callback_query(kb.KeyMenu.filter(F.step == "period"))
# async def period_step(callback: CallbackQuery, callback_data: kb.KeyMenu):
#     await callback.message.edit_text(
#         f"🌍 Страна: {callback_data.country}\n🔌 Протокол: {callback_data.protocol}\n📆 Выберите период:",
#         reply_markup=kb.viewkeys_period_kb(callback_data.country, callback_data.protocol)
#     )

# @admin_router.callback_query(kb.KeyMenu.filter(F.step == "done"))
# async def show_keys(callback: CallbackQuery, callback_data: kb.KeyMenu):
#     keys = await db.get_vpn_key_by_params(
#         vpn_type=db.VpnType(callback_data.protocol),
#         country=callback_data.country,
#         months=int(callback_data.months)
#     )

#     if not keys:
#         await callback.message.edit_text("❌ Ключей не найдено по заданным параметрам.")
#         return

#     builder = InlineKeyboardBuilder()
#     for key in keys:
#         builder.button(
#             text=f"{key.key[:6]}...🔑",  # или часть ключа/номер
#             callback_data=kb.VpnKeyShowCallback(key_id=key.id)
#         )

#     builder.adjust(1)

#     await callback.message.edit_text(
#         f"🔑 Найдено ключей: {len(keys)}\nНажмите на нужный ключ, чтобы его посмотреть:",
#         reply_markup=builder.as_markup()
#     )
@admin_router.callback_query(kb.KeyMenu.filter(), flags={"admin_only": True})
async def handle_all(callback: CallbackQuery, callback_data: kb.KeyMenu):
    step = callback_data.step

    if step == "country":
        await callback.message.edit_text("🌍 Выберите страну:", reply_markup=kb.viewkeys_countries_kb())

    elif step == "protocol":
        await callback.message.edit_text(
            f"🌍 Страна: {kb.countries.get(callback_data.country)}\n\n🔐 Выберите протокол:",
            reply_markup=kb.viewkeys_protocols_kb(callback_data.country)
        )

    elif step == "period":
        await callback.message.edit_text(
            f"🌍 Страна: {kb.countries.get(callback_data.country)}\n🔐 Протокол: {kb.protocols.get(callback_data.protocol)}\n\n📆 Выберите период:",
            reply_markup=kb.viewkeys_period_kb(callback_data.country, callback_data.protocol)
        )

    elif step == "done":
        print(db.VpnType(callback_data.protocol), callback_data.country, int(callback_data.months))
        keys = await db.get_vpn_keys_by_params(
            vpn_type=db.VpnType(callback_data.protocol),
            country=kb.countries.get(callback_data.country),
            months=int(callback_data.months)
        )

        if not keys:
            await callback.message.edit_text("❌ Ключей не найдено по заданным параметрам.")
            await admin_menu(callback.message)
            return

        current_page = callback_data.page or 1
        await callback.message.edit_text(
            f"🔑 Найдено ключей: {len(keys)}\n\n"
            f"Страница: {current_page}\n"
            f"Нажмите на нужный ключ, чтобы его посмотреть:",
            reply_markup=kb.get_paginated_keyboard(keys, current_page=current_page)
        )

    await callback.answer()


@admin_router.callback_query(kb.VpnKeyShowCallback.filter())
async def show_selected_key(callback: CallbackQuery, callback_data: kb.VpnKeyShowCallback):
    key = await db.get_vpn_key_by_id(callback_data.key_id)

    expires = key.expires_at.astimezone().strftime('%d.%m.%Y %H:%M')
    protocol = kb.protocols.get(key.type.value, key.type.value.upper())
    country = kb.countries.get(key.country, key.country)

    builder = InlineKeyboardBuilder()
    builder.button(text="🗑 Удалить ключ", callback_data=kb.DeleteKeyCallback(key_id=key.id))

    await callback.message.answer(
        f"🔑 {country} - {protocol}\n\n"
        f"Срок действия до {expires} (МСК UTC+3)\n\n"
        f"<code>{key.key}</code>",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )
    await callback.answer()

@admin_router.callback_query(kb.DeleteKeyCallback.filter(), flags={"admin_only": True})
async def delete_key(callback: CallbackQuery, callback_data: kb.DeleteKeyCallback):
    await db.delete_vpn_key(callback_data.key_id)
    await callback.message.edit_text("✅ Ключ удалён.")
    await admin_menu(callback.message)


@admin_router.callback_query(F.data.startswith('admin_'), flags={"admin_only": True})
async def admin_handler(callback: CallbackQuery, state: FSMContext):
    data = callback.data
    command = data.removeprefix('admin_')
    await callback.answer()

    if command == 'main':
        await callback.message.edit_text('👑 *Панель администратора*\n\nВыберите действие', reply_markup=kb.get_admin_keyboard())
    elif command == 'find_user':
        await state.set_state(findUser.user_id)
        await callback.message.answer('🔍 *Поиск пользователя*\n\nВведите ID пользователя:')
    elif command == 'stats':
        stats_users = await db.get_user_stats()
        stats_payments = await db.get_payment_stats()

        await callback.message.edit_text(
            f"👥 Пользователи:\n"
            f"— За день: {stats_users['today']}\n"
            f"— За месяц: {stats_users['month']}\n"
            f"— Всего: {stats_users['total']}\n\n"
            f"💸 Выручка:\n"
            f"— За день: {stats_payments['revenue']['day']} ₽\n"
            f"— За неделю: {stats_payments['revenue']['week']} ₽\n"
            f"— За месяц: {stats_payments['revenue']['month']} ₽\n"
            f"— Всего: {stats_payments['revenue']['total']} ₽\n\n"
            f"📈 Пополнений:\n"
            f"— За день: {stats_payments['payments']['day']}\n"
            f"— За месяц: {stats_payments['payments']['month']}",
            reply_markup=kb.get_back_admin_keyboard()
        )
    elif command == 'add_keys':
        await state.set_state(addVPN.country)
        await callback.message.edit_text(
            '🌍 Выберите страну:',
            reply_markup=kb.get_counties_keyboard(is_admin=True)
        )
    elif command.startswith('add_balance_'):
        user_id = command.removeprefix('add_balance_')

        await state.update_data(user_id=user_id)
        await state.set_state(findUser.balance)
        await callback.message.edit_text(
            '💰 *Пополнение баланса*\n\n'
            f'Введите сумму для изменения баланса пользователя ID: {user_id}')
    elif command.startswith('add_vpn_'):
        user_id = command.removeprefix('add_vpn_')

        await state.update_data(user_id=user_id)
        await state.set_state(addUserVPN.country)
        await callback.message.edit_text('🌐 *Выдача VPN доступа*\n\nВыберите страну', reply_markup=kb.get_counties_keyboard(is_admin=True))
    elif command.startswith('manage_vpn_'):
        user_id = command.removeprefix('manage_vpn_')

        user = await db.get_user(user_id)

        if not user.vpn_keys:
            await callback.message.edit_text("У пользователя нет активных VPN ключей")
            await callback.message.answer(
                '👤 *Профиль пользователя*\n\n'
                f'🆔 ID: `{user_id}`\n'
                f'👤 Имя: {user.username}\n'
                f'💰 Баланс: {user.balance}₽\n'
                f'👥 Рефералов: {len(user.referrals)}\n'
                f'🌐 VPN ключей: {len(user.vpn_keys)}',
                reply_markup=kb.get_user_profile_keyboard(user_id)
            )
            return
        
        await callback.message.edit_text(
            '🌐 *Управление VPN ключами*\n\n'
            'Выберите ключ для просмотра',
            reply_markup=kb.get_vpn_keys_keyboard(user.vpn_keys, is_admin=True, user_id=user_id)
        )
    elif command.startswith('user_profile_'):
        user_id = command.removeprefix('user_profile_')
        user = await db.get_user(user_id)

        if user:
            await callback.message.edit_text(
                '👤 *Профиль пользователя*\n\n'
                f'🆔 ID: `{user_id}`\n'
                f'👤 Имя: {user.username}\n'
                f'💰 Баланс: {user.balance}₽\n'
                f'👥 Рефералов: {len(user.referrals)}\n'
                f'🌐 VPN ключей: {len(user.vpn_keys)}',
                reply_markup=kb.get_user_profile_keyboard(user_id)
            )
    elif command.startswith('vpn_key_'):
        key_id = command.removeprefix('vpn_key_')

        key = await db.get_vpn_key_by_id(key_id)

        expires_at = (key.expires_at + timedelta(hours=3)).strftime("%d.%m.%Y %H:%M")

        protocol = kb.protocols.get(key.type.value)

        await callback.message.edit_text(
            f"🔑 Ключ пользователя `{key.user_id}`\n\n"
            f"Страна: {key.country}\n"
            f"Протокол: {protocol}\n"
            f"Срок действия до {expires_at} (МСК UTC+3)\n\n"
            f"`{key.key}`",
            reply_markup=kb.get_vpn_manage_keyboard(key.user_id, key.id)
        )
    elif command.startswith('vpn_delete_'):
        key_id = command.removeprefix('vpn_delete_')

        try:
            key = await db.get_vpn_key_by_id(key_id)
            await db.delete_vpn_key_by_id(key_id)
            await callback.message.edit_text('Ключ успешно удален', reply_markup=kb.get_back_user_profile_keyboard(key.user_id))
        except:
            pass
    elif command.startswith('message_'):
        user_id = command.removeprefix('message_')
        
        await state.update_data(user_id=user_id)
        await state.set_state(findUser.message)
        await callback.message.edit_text(
            '📝 *Отправка сообщения*\n\n'
            f'Введите текст сообщения для пользователя ID: {user_id}')
    else:
        return
    
@admin_router.message(addKey.wait, flags={"admin_only": True})
async def set_key(message: Message, state: FSMContext):
    key = message.text
    data = await state.get_data()
    vpn_type_enum = db.VpnType(data['protocol'])

    try:
        key_id = await db.add_vpn_key(
            data["user_id"],
            vpn_type_enum,
            key,
            data["country"],
            data["period"]
        )
        key = await db.get_vpn_key_by_id(key_id)
        protocol = kb.protocols.get(key.type.value)
        expires_at = key.expires_at.astimezone(timezone(timedelta(hours=3))).strftime("%Y-%m-%d %H:%M")

        await message.answer(
            f'Пользователь (`{key.user_id}`) купил ключ\n\n'
            f'Страна: {key.country}\n'
            f'Протокол: {protocol}\n'
            f'Срок действия до: {expires_at} (МСК UTC+3)\n\n'
            '✅ Ключ успешно выдан!',
        )
        await admin_menu(message)

        await message.bot.send_message(
            key.user_id, 
            '🎉 Вам выдан новый VPN доступ!\n\n'
            f'🌍 Страна: {key.country}\n'
            f'🔐 Протокол: {protocol}\n'
            f'Срок действия до {expires_at} (МСК UTC+3)\n'
            f'Ключ доступа:\n`{key.key}`'
        )

        await state.clear()
    except Exception as ex:
        print("Ошибка при выдаче ключа:", ex)
        await message.answer("❌ Не удалось выдать ключ.")
        await admin_menu(message)

@admin_router.message(findUser.user_id, flags={"admin_only": True})
async def find_user(message: Message, state: FSMContext):
    user_id = message.text

    user = await db.get_user(user_id)

    if user:
        await message.answer(
            '👤 <b>Профиль пользователя</b>\n\n'
            f'🆔 ID: <code>{user_id}</code>\n'
            f'👤 Имя: {user.username}\n'
            f'💰 Баланс: {user.balance}₽\n'
            f'👥 Рефералов: {len(user.referrals)}\n'
            f'🌐 VPN ключей: {len(user.vpn_keys)}',
            reply_markup=kb.get_user_profile_keyboard(user_id),
            parse_mode="HTML"
        )
    else:
        await message.answer('❌ Некорректный ID пользователя')
        await admin_menu(message)
    await state.clear()

@admin_router.message(findUser.balance, flags={"admin_only": True})
async def add_balance(message: Message, state: FSMContext):
    data = await state.get_data()
    amount = message.text

    if not amount.isnumeric():
        await message.answer("Введите целое число")
        return

    if int(amount) <= 0:
        await message.answer("Введите число больше 0")
        return
    
    check_balance = await db.change_user_balance(data['user_id'], int(amount), True)

    if check_balance:
        await message.bot.send_message(data['user_id'], f"💰 Ваш баланс изменен на {amount}₽!")
        await message.answer(f'✅ Баланс пользователя ID: {data['user_id']} успешно изменен на {amount}₽')
        
        user = await db.get_user(data['user_id'])
        await message.answer(
            '👤 <b>Профиль пользователя</b>\n\n'
            f'🆔 ID: <code>{data['user_id']}</code>\n'
            f'👤 Имя: {user.username}\n'
            f'💰 Баланс: {user.balance}₽\n'
            f'👥 Рефералов: {len(user.referrals)}\n'
            f'🌐 VPN ключей: {len(user.vpn_keys)}',
            reply_markup=kb.get_user_profile_keyboard(data['user_id']),
            parse_mode="HTML"
        )
    else:
        await message.answer("❌ Возникла ошибка")
        await admin_menu(message)
        
    await state.clear()

@admin_router.message(findUser.message, flags={"admin_only": True})
async def send_message(message: Message, state: FSMContext):
    data = await state.get_data()
    try:
        await message.bot.send_message(data['user_id'], message.text)
        await message.answer(f'✅ Сообщение успешно отправлено пользователю: {data['user_id']}')
        
        user = await db.get_user(data['user_id'])
        await message.answer(
            '👤 <b>Профиль пользователя</b>\n\n'
            f'🆔 ID: <code>{data['user_id']}</code>\n'
            f'👤 Имя: {user.username}\n'
            f'💰 Баланс: {user.balance}₽\n'
            f'👥 Рефералов: {len(user.referrals)}\n'
            f'🌐 VPN ключей: {len(user.vpn_keys)}',
            reply_markup=kb.get_user_profile_keyboard(data['user_id']),
            parse_mode="HTML")
    except:
        await message.answer("❌ Возникла ошибка. Возможно, пользователь заблокировал бота.")
        await admin_menu(message)
        
    await state.clear()

@admin_router.callback_query(addVPN.country, flags={"admin_only": True})
async def select_country(callback: CallbackQuery, state: FSMContext):
    data = callback.data
    country_code = data.removeprefix('add_vpn_country_')
    countryName = kb.countries.get(country_code)

    if countryName:
        await callback.message.edit_text(
            '🔐 Выберите протокол:',
            reply_markup=kb.get_protocols_keyboard(is_admin=True)
        )
        await state.update_data(country=countryName)
        await state.set_state(addVPN.protocol)
    else:
        await callback.message.edit_text("Неизвестная страна", reply_markup=None)
        await state.clear()

@admin_router.callback_query(addVPN.protocol, flags={"admin_only": True})
async def select_country(callback: CallbackQuery, state: FSMContext):
    protocol_code = callback.data.removeprefix('add_vpn_protocol_')
    protocol = kb.protocols.get(protocol_code)
    
    await state.update_data(protocol=protocol_code)
    data = await state.get_data()

    await callback.message.edit_text(
        f'🌍 Страна: {data['country']}\n'
        f'🔐 Протокол: {protocol}\n\n'
        '⏳ Выберите период', reply_markup=kb.get_period_keyboard())
    await state.set_state(addVPN.period)

@admin_router.callback_query(addVPN.period, flags={"admin_only": True})
async def select_country(callback: CallbackQuery, state: FSMContext):
    period = callback.data.removeprefix('period_')
    data = await state.get_data()
    
    await callback.message.edit_text(
        f'🌍 Страна: {data['country']}\n'
        f'🔐 Протокол: {data['protocol']}\n'
        f'⏳ Период: {period} мес.\n\n'
        '🔑 Введите ключ'
    )

    await state.update_data(period=period)
    await state.set_state(addVPN.key)

@admin_router.message(addVPN.key, flags={"admin_only": True})
async def set_keys(message: Message, state: FSMContext):
    data = await state.get_data()

    vpn_type_enum = db.VpnType(data['protocol'])
    expires_at = (
        datetime.now(timezone.utc) + relativedelta(months=int(data['period'])) + timedelta(hours=3)
    ).strftime("%d.%m.%Y %H:%M")

    raw_keys = message.text.strip().splitlines()
    clean_keys = [key.strip() for key in raw_keys if key.strip()]

    if not clean_keys:
        await message.answer("❌ Вы не ввели ни одного ключа.")
        return

    added = 0
    failed = 0

    for key in clean_keys:
        try:
            await db.add_vpn_key(
                user_id=message.from_user.id,
                vpn_type=vpn_type_enum,
                key=key,
                country=data['country'],
                months=int(data['period'])
            )
            added += 1
        except Exception as e:
            print(f"Ошибка при добавлении ключа '{key}': {e}")
            failed += 1

    summary = (
        f"✅ Успешно добавлено: {added} ключей\n"
        f"❌ Не удалось добавить: {failed} ключей\n\n"
        f"🌍 Страна: {data['country']}\n"
        f"🔐 Протокол: {data['protocol']}\n"
        f"⏳ Период: {data['period']} мес.\n"
        f"🕒 Срок действия до: {expires_at} (МСК UTC+3)"
    )

    await message.answer(summary)
    await admin_menu(message)
    await state.clear()
    # try:
    #     user = await db.get_user(data['user_id'])
    #     await db.add_vpn_key(data['user_id'], vpn_type_enum, message.text, data['country'], int(data['period']))
    #     await message.bot.send_message(
    #         data['user_id'], 
    #         '🎉 Вам выдан новый VPN доступ!\n\n'
    #         f'🌍 Страна: {data['country']}\n'
    #         f'🔐 Протокол: {data['protocol']}\n'
    #         f'Срок действия до {expires_at} (МСК UTC+3)\n'
    #         f'Ключ доступа:\n`{message.text}`'
    #     )
    #     await message.answer(f'✅ VPN ключ успешно выдан пользователю: {data['user_id']}')
    #     await message.answer(
    #         '👤 *Профиль пользователя*\n\n'
    #         f'🆔 ID: `{data['user_id']}`\n'
    #         f'👤 Имя: {user.username}\n'
    #         f'💰 Баланс: {user.balance}₽\n'
    #         f'👥 Рефералов: {len(user.referrals)}\n'
    #         f'🌐 VPN ключей: {len(user.vpn_keys)}', reply_markup=kb.get_user_profile_keyboard(data['user_id']))
    # except Exception as ex:
    #     print(ex)
    #     await message.answer("❌ Возникла ошибка. Возможно, пользователь заблокировал бота.")
    await state.clear()

@admin_router.callback_query(addUserVPN.country, flags={"admin_only": True})
async def select_user_country(callback: CallbackQuery, state: FSMContext):
    data = callback.data
    country_code = data.removeprefix('add_vpn_country_')
    countryName = kb.countries.get(country_code)

    if countryName:
        await callback.message.edit_text(
            '🔐 Выберите протокол:',
            reply_markup=kb.get_protocols_keyboard(is_admin=True)
        )
        await state.update_data(country=countryName)
        await state.set_state(addUserVPN.protocol)
    else:
        await callback.message.edit_text("Неизвестная страна", reply_markup=None)
        await state.clear()

@admin_router.callback_query(addUserVPN.protocol, flags={"admin_only": True})
async def select_user_country(callback: CallbackQuery, state: FSMContext):
    protocol_code = callback.data.removeprefix('add_vpn_protocol_')
    protocol = kb.protocols.get(protocol_code)
    
    await state.update_data(protocol=protocol_code)
    data = await state.get_data()

    await callback.message.edit_text(
        f'🌍 Страна: {data['country']}\n'
        f'🔐 Протокол: {protocol}\n\n'
        '⏳ Выберите период', reply_markup=kb.get_period_keyboard())
    await state.set_state(addUserVPN.period)

@admin_router.callback_query(addUserVPN.period, flags={"admin_only": True})
async def select_country(callback: CallbackQuery, state: FSMContext):
    period = callback.data.removeprefix('period_')
    data = await state.get_data()
    
    await callback.message.edit_text(
        f'🌍 Страна: {data['country']}\n'
        f'🔐 Протокол: {data['protocol']}\n'
        f'⏳ Период: {period} мес.\n\n'
        '🔑 Введите ключ'
    )

    await state.update_data(period=period)
    await state.set_state(addUserVPN.key)

@admin_router.message(addUserVPN.key, flags={"admin_only": True})
async def set_key(message: Message, state: FSMContext):
    data = await state.get_data()
    vpn_type_enum = db.VpnType(data['protocol'])
    expires_at = (datetime.now(timezone.utc) + relativedelta(months=int(data['period'])) + timedelta(hours=3)).strftime("%d.%m.%Y %H:%M")
    try:
        user = await db.get_user(data['user_id'])
        await db.add_vpn_key(data['user_id'], vpn_type_enum, message.text, data['country'], int(data['period']))
        await message.bot.send_message(
            data['user_id'], 
            '🎉 Вам выдан новый VPN доступ!\n\n'
            f'🌍 Страна: {data['country']}\n'
            f'🔐 Протокол: {data['protocol']}\n'
            f'Срок действия до {expires_at} (МСК UTC+3)\n'
            f'Ключ доступа:\n`{message.text}`'
        )
        await message.answer(f'✅ VPN ключ успешно выдан пользователю: {data['user_id']}')
        await message.answer(
            '👤 *Профиль пользователя*\n\n'
            f'🆔 ID: `{data['user_id']}`\n'
            f'👤 Имя: {user.username}\n'
            f'💰 Баланс: {user.balance}₽\n'
            f'👥 Рефералов: {len(user.referrals)}\n'
            f'🌐 VPN ключей: {len(user.vpn_keys)}', reply_markup=kb.get_user_profile_keyboard(data['user_id']))
    except Exception as ex:
        print(ex)
        await message.answer("❌ Возникла ошибка. Возможно, пользователь заблокировал бота.")
    await state.clear()



@admin_router.message(F.text.isdigit(), flags={"admin_only": True})
async def quick_user_profile(message: Message, bot, state: FSMContext):
    user_id = message.text
    user = await db.get_user(user_id)
    if user:
        await message.answer(
            '👤 <b>Профиль пользователя</b>\n'
            f'🆔 ID: <code>{user_id}</code>\n'
            f'👤 Имя: {user.username}\n'
            f'💰 Баланс: {user.balance}₽\n'
            f'👥 Рефералов: {len(user.referrals)}\n'
            f'🌐 VPN ключей: {len(user.vpn_keys)}',
            reply_markup=kb.get_user_profile_keyboard(user_id),
            parse_mode="HTML"
        )