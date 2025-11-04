from telethon import TelegramClient

# Вставьте сюда ваши значения
api_id = 22848098  # Замените на ваш api_id
api_hash = '33de292563da7266759bdd2b5c9f5415'  # Замените на ваш api_hash

# Создаем клиент и подключаемся
client = TelegramClient('session_name', api_id, api_hash)

async def main():
    # Здесь вы можете работать с API
    me = await client.get_me()
    print(f"Вы вошли как: {me.username}")

# Запускаем клиент
with client:
    client.loop.run_until_complete(main())