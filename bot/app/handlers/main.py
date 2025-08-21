from uuid import uuid4
from aiogram import F, Router
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import Message, CallbackQuery, InlineQuery, InlineQueryResultArticle, InputTextMessageContent, LabeledPrice, PreCheckoutQuery
from aiogram.utils.deep_linking import create_start_link
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from datetime import datetime, timedelta, timezone
from dateutil.relativedelta import relativedelta

import app.keyboards as kb
import app.database.requests as db
from config import ADMIN_ID
from payment import create_payment_link, check_transaction_status
from bot_instance import cp

router = Router()

class buyVpn(StatesGroup):
    country = State()
    period = State()
    protocol = State()

class promocode(StatesGroup):
    wait = State()

class balance(StatesGroup):
    wait = State()

@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject):
    ref_id = None
    args = command.args

    if args and args.isdigit():
        ref_id = int(args)

    await db.set_user(message.from_user.id, message.from_user.username, ref_id)
    
    first_name = message.from_user.first_name

    await message.answer(
        f'🌟 *Добро пожаловать в ReductoVPN, {first_name}!* 🌟\n\n'
        '*ReductoVPN — Ваш надежный защитник онлайн-жизни*\n\n✅'
        '*Наши преимущества:*\n'
        '• Высокая пропускная способность, никогда не тормозит\n'
        '• Все сервисы относятся к нашему IP как к реальному\n'
        '• Никаких блокировок\n'
        '• Работа с банками без каких-либо проблем\n'
        '• Множество локаций по всему миру\n'
        '• Самая низкая цена на рынке с отличным качеством\n'
        '• Надежность и высокая скорость соединения\n'
        '• Не храним логи ваших действий\n'
        '• Одновременное использование на 20 устройствах\n'
        '• Простая установка и настройка\n'
        '• Поддержка 24/7\n\n'
        '🔥 Приобретайте подписку ReductoVPN от 199₽ и верните положенный Вам доступ к свободному интернету!',
        reply_markup=kb.get_main_keyboard()
    )

@router.message(F.text == '🌐 Купить VPN')
async def buy_vpn(message: Message):
    await message.answer('🗺 Выберите страну, IP адрес которой вы хотите получить после покупки VPN:', reply_markup=kb.get_counties_keyboard())

@router.message(F.text == '💰 Пополнить баланс')
async def add_balance(message: Message):
    await message.answer('💰 Выберите или укажите сумму пополнения:', reply_markup=kb.get_balance_keyboard())

@router.callback_query(F.data == "back_to_add_balance")
async def back_to_add_balance(callback: CallbackQuery):
    await callback.message.edit_text(
        '💰 Выберите или укажите сумму пополнения:',
        reply_markup=kb.get_balance_keyboard()
    )

@router.message(F.text == '👤 Профиль')
async def profile(message: Message):
    username = message.from_user.username or 'Нет имени пользователя'
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    await message.answer(
        '🧑 Ваш профиль\n\n'
        f'👤 Имя: {username}\n'
        f'🆔 ID: <code>{user_id}</code>\n\n'
        f'💰 Баланс: {user.balance}₽',
        parse_mode="HTML",
        reply_markup=kb.get_profile_keyboard()
    )
    
@router.message(F.text == '🛠 Поддержка')
async def support(message: Message):
    await message.answer(
        '*📞 Техническая поддержка ReductoVPN*\n\n'
        '✅ Наша служба поддержки доступна 24/7\n\n'
        '🔹 *Вопросы по оплате*\n'
        '🔹 *Помощь с настройкой*\n'
        '🔹 *Технические проблемы*\n'
        '🔹 *Консультации по выбору тарифа*\n\n'
        '*Для связи с нами напишите нашему специалисту:* \n'
        '@reductosupbot'
    )

@router.message(F.text == '🔸 Помощь (FAQ)')
async def faq(message: Message):
    await message.answer(
        '*❓ Часто задаваемые вопросы*\n\n'
        'Все ответы на часто задаваемые вопросы вы можете найти, нажав на кнопки ниже. Если вы не нашли ответ на свой вопрос, пожалуйста, обратитесь в раздел Поддержка.',
        reply_markup=kb.get_faq_keyboard()
    )


@router.callback_query(F.data == 'back_to_main')
async def back_menu(callback: CallbackQuery):
    await callback.message.edit_text('Главное меню', reply_markup=None)

@router.callback_query(F.data.startswith('country_'))
async def get_country(callback: CallbackQuery, state: FSMContext):
    current_state = await state.get_state()
    data = callback.data
    country_code = data.removeprefix('country_')
    countryName = kb.countries.get(country_code)
    if countryName:
        await state.update_data(country=country_code)
        await state.set_state(buyVpn.protocol)
        await callback.message.edit_text(f"📍 Выбранная Вами локация: {countryName}\n\nВыберите протокол", reply_markup=kb.get_protocols_keyboard())
    else:
        await callback.message.edit_text("Неизвестная страна", reply_markup=None)

@router.callback_query(buyVpn.protocol, F.data.startswith('protocol_'))
async def get_period(callback: CallbackQuery, state: FSMContext):
    protocol_code = callback.data.removeprefix('protocol_')
    protocol = kb.protocols.get(protocol_code)

    await state.update_data(protocol=protocol_code)

    data = await state.get_data()

    countryName = kb.countries.get(data['country'])

    await state.set_state(buyVpn.period)

    await callback.message.edit_text(
        f'📍 Выбранная Вами локация: {countryName}\n\n'
        f'Протокол: {protocol}\n\n'
        'Выберите период',
        reply_markup=kb.get_subscription_plans_keyboard()
    )


@router.callback_query(buyVpn.period, F.data.startswith('plan_'))
async def get_period(callback: CallbackQuery, state: FSMContext):
    _, period, amount = callback.data.split("_")

    data = await state.get_data()

    user = await db.get_user(callback.from_user.id)

    if user.balance < int(amount):
        await callback.answer(f'Не хватает средств на балансе. Для начала пополните свой баланс')
        return

    countryName = kb.countries.get(data['country'])
    protocol = kb.protocols.get(data['protocol'])
    vpn_type_enum = db.VpnType(data['protocol'])
    expires_at = (datetime.now(timezone.utc) + relativedelta(months=int(period)) + timedelta(hours=3)).strftime("%d.%m.%Y %H:%M")

    await db.change_user_balance(callback.from_user.id, -int(amount))

    vpn_key = await db.get_vpn_key_by_params(vpn_type_enum, countryName, int(period))
    title_str = '🎉 Вам выдан новый VPN доступ!\n\n' if vpn_key else '🌐 *Покупка VPN*\n\n'
    key_str = f'Ключ: `{vpn_key.key}`' if vpn_key else 'Ключ создается... Ожидайте готовности ключа'
    await callback.message.edit_text(
        title_str +
        f'🌍 Страна: {countryName}\n'
        f'🔐 Протокол: {protocol}\n'
        f'Срок действия: до {expires_at} (МСК UTC+3)\n\n'
        + key_str,
        reply_markup=kb.faq_key() if vpn_key else None
    )
    if not vpn_key:
        await callback.bot.send_message(ADMIN_ID,
            f'Пользователь (`{callback.from_user.id}`) купил ключ\n\n'
            f'Страна: {countryName}\n'
            f'Протокол: {protocol}\n'
            f'Срок действия: {period} мес.',
            reply_markup=kb.get_vpn_add_keyboard(
                user_id=callback.from_user.id,
                country=countryName,
                protocol=data['protocol'],
                period=int(period)
            )
        )
    else:
        await db.update_vpn_key_user_id(vpn_key.id, user.user_id)

@router.callback_query(F.data == 'my_vpn')
async def user_vpn(callback: CallbackQuery):
    vpn_keys = await db.get_user_keys(callback.from_user.id)

    if not vpn_keys:
        await callback.message.edit_text("У вас пока нет активных VPN подписок.", reply_markup=kb.get_back_profile_keyboard())
        return

    await callback.message.edit_text(
        "🌐 *Ваши VPN подписки*\n\nВыберите подписку для просмотра ключа:",
        reply_markup=kb.get_vpn_keys_keyboard(vpn_keys)
    )

@router.callback_query(F.data.startswith("vpn_key_"))
async def send_vpn_connection(callback: CallbackQuery):
    key_id = int(callback.data.split("_")[-1])
    user_id = callback.from_user.id

    key = await db.get_vpn_key_by_id(key_id)

    expires_at = (key.expires_at + timedelta(hours=3)).strftime("%d.%m.%Y %H:%M")

    if not key or key.user_id != user_id:
        await callback.answer("❌ Ключ не найден", show_alert=True)
        return

    await callback.message.answer(
        f"🔑 Ваш ключ\n\n"
        f"Срок действия до {expires_at} (МСК UTC+3)\n\n"
        f"`{key.key}`",
    )
    await callback.answer()

@router.callback_query(F.data == 'referrals')
async def referrals(callback: CallbackQuery):
    referral_link = await create_start_link(callback.bot, callback.from_user.id)
    me = await callback.bot.me()
    user = await db.get_user(callback.from_user.id)
    
    if user:
        await callback.message.edit_text(
            '🏆 *Реферальная программа*\n\n'
            'Поделитесь СВОЕЙ ЛИЧНОЙ ссылкой на нашего бота и получайте на свой баланс 20% КАЖДОГО пополнения от тех, кого вы пригласили!\n\n'
            f'🔗 Ваша реферальная ссылка:\n`{referral_link}`\n\n'
            f'👥 Приглашено пользователей: *{len(user.referrals)}*\n'
            f'💸 Вы заработали: *{user.ref_balance}₽*\n\n'
            f'🔍 В переписке с собеседником вы также можете ввести (или начать вводить) юзернейм бота @{me.username}, и для вас вылезет подсказка, нажав на которую, автоматически будет отправлена ваша скрытая реферальная ссылка. Попробуйте, это очень удобно!',
            reply_markup=kb.get_support_keyboard()
        )

@router.inline_query()
async def inline_referral_handler(query: InlineQuery):
    user_id = query.from_user.id
    referral_link = await create_start_link(query.bot, user_id)

    result = InlineQueryResultArticle(
        id=str(uuid4()),
        title="Пригласить друга в ReductoVPN",
        description="Получи 20% с каждого пополнения твоего друга",
        input_message_content=InputTextMessageContent(
            message_text=
            '🔒 *ReductoVPN* — твой надежный защитник онлайн!\n\n'
            '✅ Высокая скорость\n'
            '✅ Простая настройка\n'
            '✅ Поддержка всех сервисов\n'
            '✅ Низкие цены от 199₽\n\n'
            f'👉 Регистрируйся по ссылке: {referral_link}'
        )
    )

    await query.answer([result], cache_time=1)

@router.callback_query(F.data == 'activate_promo_code')
async def promocode_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(promocode.wait)
    await callback.message.edit_text('🎁 Введите промокод', reply_markup=kb.get_cancel_keyboard())

@router.message(promocode.wait)
async def promocode_wait(message: Message, state: FSMContext):
    promocode = message.text
    await message.answer(f'Промокода `{promocode}` не существует')
    await state.clear()

@router.callback_query(F.data == "cancel")
async def cancel_handler(callback: CallbackQuery, state: FSMContext):
    await state.clear()

    await callback.message.edit_text("❌ Действие отменено.")
    await callback.message.answer("Главное меню")
    await callback.answer()

@router.callback_query(F.data.startswith("amount_"))
async def amount_select(callback: CallbackQuery):
    amount = int(callback.data.removeprefix('amount_'))
    invoice = await cp.create_invoice(amount, currency_type="fiat", fiat="RUB", payload=str(callback.from_user.id))
    invoice.poll(message=callback.message)
    await callback.message.edit_text(
        f"💸 Выберите способ оплаты:",
        reply_markup=kb.get_payment_methods_keyboard(amount, invoice.bot_invoice_url),
    )
    # amount = callback.data.removeprefix('amount_')
    # user_id = callback.from_user.id
    # me = await callback.bot.me()

    # payment = await create_payment_link(user_id=user_id, amount=amount, botUsername=me.username)

    # if payment:
    #     await callback.message.edit_text(
    #         '✅ *Пополнение баланса*\n\n'
    #         f'💰 Сумма: *{amount}₽*\n'
    #         f'🧾 ID счёта: `{payment['uuid']}`',
    #         reply_markup=kb.get_payment_keyboard(payment['url'], payment['uuid'])
    #     )
    # else:
    #     await callback.message.edit_text("❌ Не удалось создать ссылку на оплату. Попробуйте позже.")

@cp.invoice_polling()
async def handle_payment(invoice, message):
    user_id = int(invoice.payload)
    amount = int(invoice.amount)

    await db.change_user_balance(user_id, amount)
    user = await db.get_user(user_id)

    await db.save_payment(user_id=user_id, amount=amount)

    if user.referred_by:
        bonus = int(amount * 0.2)

        await db.change_user_ref_balance(user.referred_by, bonus)

        try:
            await message.bot.send_message(
                user.referred_by,
                f"🎉 Ваш реферал пополнил баланс на {amount} ₽!\n"
                f"💰 Вы получили {bonus} ₽ бонуса"
            )
        except Exception:
            pass

    await message.answer(f'💸 Ваш баланс пополнен на {amount} ₽!\n\nСпасибо за оплату!')

    await message.bot.send_message(ADMIN_ID,
        f'✅ Пополнение: +{amount} ₽\n'
        '├ Метод: Crypto Bot\n'
        f'└ Пользователь: `{user_id}`'
    )


@router.callback_query(kb.PaymentMethodCallback.filter())
async def payment_method_selected(callback: CallbackQuery, callback_data: kb.PaymentMethodCallback):
    user_id = callback.from_user.id
    amount = callback_data.amount
    method = callback_data.method
    me = await callback.bot.me()

    # Создаём ссылку оплаты в зависимости от метода
    # if method == "crypto":
    #     method_name = "Crypto Bot"
    #     invoice = await cp.create_invoice(amount, currency_type="fiat", fiat="RUB", hidden_message=str(user_id))
    #     await callback.message.edit_text(
    #         f'✅ *Пополнение баланса*\n\n'
    #         f'💰 Сумма: *{amount}₽*\n'
    #         f'💳 Метод: {method_name}\n',
    #         reply_markup=kb.get_payment_keyboard_url(invoice.bot_invoice_url)
    #     )
    #     invoice.poll(message=callback.message)
    if method == "stars":
        method_name = "Telegram Stars"
        stars = int(amount * 1.7)
        prices = [LabeledPrice(label="XTR", amount=stars)]
        await callback.message.answer_invoice(  
            title="✅ Пополнение баланса",  
            description=f"💳 Метод: {method_name}",  
            prices=prices,
            provider_token="",  
            payload=f"{user_id}:{stars}:{amount}",  
            currency="XTR",  
            reply_markup=kb.payment_tgstars_keyboard(stars),  
        )
    elif method == "sbp":
        #payment = await create_payment_link(user_id=user_id, amount=amount, botUsername=me.username)
        payment = await create_payment_link(user_id=user_id, amount=amount)
        method_name = "СБП"
        if payment:
           await callback.message.edit_text(
                f'✅ <b>Пополнение баланса</b>\n\n'
                f'💰 Сумма: <b>{amount}₽</b>\n'
                f'💳 Метод: {method_name}\n'
                f'🧾 ID счёта: <code>{payment["uuid"]}</code>\n\n'
                #f'<blockquote>НЕ ЗАБУДЬТЕ НАЖАТЬ <b>ПРОВЕРИТЬ ПЛАТЕЖ</b>, ИНАЧЕ СРЕДСТВА НЕ ЗАЧИСЛЯТСЯ !</blockquote>',
                #reply_markup=kb.get_payment_keyboard(payment['url'], payment['uuid']),
                f'<blockquote>Платёж будет проверен автоматически. После оплаты ожидайте до 15 минут.</blockquote>',
                reply_markup=kb.get_payment_keyboard(payment['url'], payment['uuid']),
                parse_mode="HTML"
            )
        else:
            await callback.message.edit_text("❌ Не удалось создать ссылку на оплату. Попробуйте позже.")
        
@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):  
    await pre_checkout_query.answer(ok=True)

@router.message(F.successful_payment)
async def success_payment_handler(message: Message):
    payload = message.successful_payment.invoice_payload
    user_id, stars, amount = payload.split(":")
    user_id, stars, amount = int(user_id), int(stars), int(amount)

    await db.change_user_balance(user_id, amount)
    user = await db.get_user(user_id)
    await db.save_payment(user_id=user_id, amount=amount)
    if user.referred_by:
        bonus = int(amount * 0.2)
        await db.change_user_ref_balance(user.referred_by, bonus)
        try:
            await message.bot.send_message(
                user.referred_by,
                f"🎉 Ваш реферал пополнил баланс на {amount} ₽!\n"
                f"💰 Вы получили {bonus} ₽ бонуса"
            )
        except Exception:
            pass

    #await message.answer(f"Transaction ID for refund: `{message.successful_payment.telegram_payment_charge_id}`")
    await message.answer(f'💸 Ваш баланс пополнен на {amount} ₽!\n\nСпасибо за оплату!')
    await message.bot.send_message(ADMIN_ID,
        f'✅ Пополнение: +{amount} ₽\n'
        '├ Метод: Telegram Stars\n'
        f'└ Пользователь: `{user_id}`'
    )

@router.callback_query(F.data.startswith("check_payment_"))
async def check_payment(callback: CallbackQuery):
    transactionId = callback.data.removeprefix('check_payment_')
    user_id = callback.from_user.id

    response = await check_transaction_status(transactionId)
    #if response and response.get("status") == "Paid":
    if response and response.status == 1:
        amount = int(response.amount)


        await db.change_user_balance(user_id, amount)
        user = await db.get_user(user_id)

        await db.save_payment(user_id=user_id, amount=amount)

        if user.referred_by:
            bonus = int(amount * 0.2)

            await db.change_user_ref_balance(user.referred_by, bonus)

            try:
                await callback.bot.send_message(
                    user.referred_by,
                    f"🎉 Ваш реферал пополнил баланс на {amount} ₽!\n"
                    f"💰 Вы получили {bonus} ₽ бонуса"
                )
            except Exception:
                pass

        await callback.message.edit_text(f'💸 Ваш баланс пополнен на {amount} ₽!\n\nСпасибо за оплату!')

        await callback.bot.send_message(ADMIN_ID,
            f'✅ Пополнение: +{amount} ₽\n'
            '├ Метод: СБП\n'
            f'└ Пользователь: `{callback.from_user.id}`'
        )

        await db.update_pending_payment_status(transactionId, "completed")
    else:
        await callback.answer('⌛ Платёж ещё не подтверждён. Попробуйте позже.')

@router.callback_query(F.data == "custom_amount")
async def custom_amount(callback: CallbackQuery, state: FSMContext):
    await state.set_state(balance.wait)
    await callback.message.edit_text('Введите сумму пополнения (минимум 100 ₽)', reply_markup=kb.get_cancel_keyboard())

@router.message(balance.wait)
async def custom_balance_wait(message: Message, state: FSMContext):
    amount = message.text
    user_id = message.from_user.id
    me = await message.bot.me()

    if not amount.isdigit() or int(amount) < 100:
        await message.answer("❌ Введите корректную сумму (минимум 100 ₽)")
        return

    invoice = await cp.create_invoice(amount, currency_type="fiat", fiat="RUB", payload=str(user_id))
    invoice.poll(message=message)
    await message.answer(
        f"💸 Выберите способ оплаты:",
        reply_markup=kb.get_payment_methods_keyboard(int(amount), invoice.bot_invoice_url),
    )
    await state.clear()

@router.callback_query(F.data == "back_to_profile")
async def custom_amount(callback: CallbackQuery):
    username = callback.from_user.username or 'Нет имени пользователя'
    user_id = callback.from_user.id
    user = await db.get_user(user_id)

    await callback.message.edit_text(
        '🧑 Ваш профиль\n\n'
        f'👤 Имя: {username}\n'
        f'🆔 ID: <code>{user_id}</code>\n\n'
        f'💰 Баланс: {user.balance}₽',
        parse_mode="HTML",
        reply_markup=kb.get_profile_keyboard()
    )

@router.callback_query(F.data == "protocols_difference")
async def cancel_handler(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        text=(
            "*VLESS* (🟢 Рекомендовано для России)\n"
            "- Полностью автоматизируется\n"
            "- Невозможно заблокировать\n"
            "- Отличный выбор для РФ — работает стабильно при любом блоке\n"
            "- Нет потери скорости\n\n"

            "*WireGuard*\n"
            "- Полностью автоматизируется\n"
            "- Максимальная скорость соединения\n"
            "- Иногда блокируется у некоторых операторов (например, МТС, Теле2, Мегафон, Домру, Ростелеком и тд)\n"
            "- Подходит тем, кто хочет максимум производительности\n"
            "- Больше подходит для СНГ стран (Не России)\n\n"

            "*Outline*\n"
            "- Минимальная потеря скорости\n"
            "- Большая приватность\n"
            "- Удобен для рабочих задач и защиты трафика\n"
            "- Может блокироваться при массовых ограничениях\n"
            "- Больше подходит для СНГ стран (Не России)\n\n"

            "*Trojan*\n"
            "- Маскируется под обычный HTTPS\n"
            "- Высокая устойчивость к блокировкам\n"
            "- Требует ручной настройки\n"
            "- Работает нестабильно у некоторых провайдеров в РФ\n\n"

            "⸻\n\n"
            "🇷🇺 _Почему это важно для России?_\n"
            "С 2024 года Роскомнадзор усилил DPI-фильтрацию. Протоколы вроде VLESS лучше обходят блокировки, он самый стабильный и безопасный вариант сейчас"
        ),
        parse_mode="Markdown",
        reply_markup=kb.get_back_protocols()
    )

@router.callback_query(F.data == "to_protocols")
async def get_country(callback: CallbackQuery, state: FSMContext):
    state_data = await state.get_data()
    countryName = kb.countries.get(state_data["country"])
    await callback.message.edit_text(f"📍 Выбранная Вами локация: {countryName}\n\nВыберите протокол", reply_markup=kb.get_protocols_keyboard())


@router.callback_query(F.data == "how_use_key")
async def get_country(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer(
        f"📃 Инструкция",
        reply_markup=kb.faq_key_instructions()
    )
