# test_tinkoff_simple.py
"""
ПРОСТОЙ ТЕСТ TINKOFF API - как в вашем работающем боте
"""

import os
from dotenv import load_dotenv

load_dotenv()

def test_tinkoff_simple():
    """Тест используя тот же подход что и ваш бот"""
    
    token = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not token:
        print("❌ Токен не найден в .env файле")
        return False
    
    print(f"🔐 Тестируем токен: {token[:15]}...")
    
    try:
        from tinkoff.invest import Client
        
        # Используем тот же target что и в вашем работающем боте
        target = "sandbox-invest-public-api.tinkoff.ru:443"
        
        with Client(token, target=target) as client:
            # Простой запрос как в вашем боте
            accounts = client.users.get_accounts()
            print(f"✅ Аутентификация успешна!")
            print(f"📋 Найдено счетов: {len(accounts.accounts)}")
            
            # Простой поиск инструмента
            instruments = client.instruments.find_instrument(query="SBER")
            sber_found = False
            for instrument in instruments.instruments:
                if hasattr(instrument, 'ticker') and instrument.ticker == "SBER":
                    print(f"✅ Найден SBER: {instrument.figi}")
                    sber_found = True
                    break
            
            if not sber_found:
                print("❌ SBER не найден")
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

if __name__ == '__main__':
    test_tinkoff_simple()