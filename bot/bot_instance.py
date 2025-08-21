from config import TOKEN, CRYPTOBOT_TOKEN
from aiosend import CryptoPay, TESTNET
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode='Markdown'))
cp = CryptoPay(CRYPTOBOT_TOKEN)