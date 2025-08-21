import app.database.requests as db
from config import API_KEY, SHOP_ID

from AsyncPayments.freeKassa import AsyncFreeKassa


async def create_payment_link(user_id: int, amount: int) -> dict | None:
    freeKassa = AsyncFreeKassa(API_KEY, SHOP_ID)
    order = await freeKassa.create_order(
        44, 
        "examplfdsjkgfdv@gmail.com", 
        "45.83.141.169", 
        amount, 
        "RUB"
    )

    if order:
        await db.save_pending_payment(
            user_id=user_id, 
            transaction_id=order.orderId, 
            amount=amount
        )
        return {
            "url": order.location,
            "uuid": order.orderId
        } 

    return None

async def check_transaction_status(uuid: str):
    freeKassa = AsyncFreeKassa(API_KEY, SHOP_ID)
    if uuid:
        try:
            info_freeKassa = await freeKassa.get_orders(uuid)
            if info_freeKassa:
                return info_freeKassa.orders[0]
        except Exception as e:
            print(f"Ошибка при проверке транзакции {uuid}: {e}")
            return None
        
    return None


# async def create_payment_link(user_id: int, amount: int, purpose: str = "balance", country: str = None, period: str = None, botUsername: str = None) -> dict | None:
#     description = f"user_id:{user_id};purpose:{purpose}"
    
#     if purpose == "vpn_subscription" and country and period:
#         description += f";country:{country};period:{period}"

#     post_data = {
#         "amount": amount,
#         "description": description,
#         "success_url": f"https://t.me/@{botUsername}"
#     }

#     headers = {
#         "Content-Type": "application/json",
#         "Authorization": f"Bearer {API_KEY}"
#     }

#     async with aiohttp.ClientSession() as session:
#         async with session.post('https://acquiring.foreignpay.ru/webhook/partner_sbp/transaction', json=post_data, headers=headers) as response:
#             if response.status == 200:
#                 data = await response.json()
#                 if "acquiring_page" in data and "transaction_uuid" in data:
#                     return {
#                         "url": data["acquiring_page"],
#                         "uuid": data["transaction_uuid"]
#                     }
#             else:
#                 text = await response.text()
#                 print(f"Ошибка создания платежа. Код: {response.status}, Ответ: {text}")
    
#     return None


# async def check_transaction_status(uuid: str) -> dict | None:
#     payload = {
#         "transaction_uuid": uuid
#     }

#     headers = {
#         "Content-Type": "application/json",
#         "Authorization": f"Bearer {API_KEY}"
#     }

#     try:
#         async with aiohttp.ClientSession() as session:
#             async with session.post('https://acquiring.foreignpay.ru/webhook/check_transaction', json=payload, headers=headers, timeout=10) as response:
#                 if response.status == 200:
#                     return await response.json()
#                 else:
#                     print(f"[ERROR] ForeignPay HTTP {response.status}")
#                     return None
#     except aiohttp.ClientError as e:
#         print(f"[ERROR] Ошибка при проверке транзакции: {e}")
#         return None