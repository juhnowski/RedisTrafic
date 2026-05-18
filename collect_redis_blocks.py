import os
import shutil
import time
import random
import redis

OUTPUT_DIR = "./redis_bench_blocks"
REDIS_DATA_DIR = "./redis_data"
PORT = 6379

def run_scenario(r, name, generator_func):
    print(f"\n--- Сценарий: {name} ---")
    
    # Очищаем базу данных перед каждым тестом
    r.flushdb()
    
    # Генерируем данные
    generator_func(r)
    
    # Синхронно сохраняем данные на диск (команда SAVE блокирует Redis, пока дамп не запишется)
    print("    Сброс данных из оперативной памяти на диск...")
    r.save()
    
    # Копируем полученный дамп под уникальным именем
    src_file = os.path.join(REDIS_DATA_DIR, "dump.rdb")
    dest_file = os.path.join(OUTPUT_DIR, f"redis_{name}.rdb.raw")
    
    if os.path.exists(src_file):
        shutil.copy(src_file, dest_file)
        size_kb = os.path.getsize(dest_file) // 1024
        print(f"    Сохранено: {dest_file} ({size_kb} KB)")
    else:
        print("    Ошибка: Файл dump.rdb не найден!")

# --- ГЕНЕРАТОРЫ ДАННЫХ ---

def gen_duplicates(r):
    """Сценарий 1: Множество дубликатов строк в значениях"""
    payloads = [
        b"X" * 1000 + b"_CONSTANT_PATTERN_A_" + b"X" * 1000,
        b"Y" * 1000 + b"_CONSTANT_PATTERN_B_" + b"Y" * 1000,
        b"Z" * 1000 + b"_CONSTANT_PATTERN_C_" + b"Z" * 1000
    ]
    # Записываем 10 000 ключей с повторяющимися длинными значениями
    for i in range(10000):
        r.set(f"key:dup:{i}", random.choice(payloads))

def gen_denormalized_hashes(r):
    """Сценарий 2: Денормализованные структуры данных (Hashes)"""
    regions = ["Москва", "СПб", "Сибирь", "Урал"]
    managers = ["Иванов И.И.", "Петров П.П.", "Сидоров С.С."]
    
    # В Redis денормализованные витрины часто хранят в виде хэш-таблиц (HSET)
    for i in range(15000):
        r.hset(f"order:{i}", mapping={
            "region": regions[i % len(regions)],
            "manager": managers[i % len(managers)],
            "status": "DELIVERED",
            "amount": str(random.randint(100, 100000))
        })

def gen_json_strings(r):
    """Сценарий 3: JSON-документы в строках"""
    # Имитируем хранение тяжелых повторяющихся JSON-структур
    for i in range(5000):
        json_str = f'{{"user_id": {i % 100}, "role": "admin", "dump": "{"A" * 1500}"}}'
        r.set(f"user:json:{i}", json_str)

def gen_binary_compressed(r):
    """Сценарий 4: Бинарные сжатые данные (высокая энтропия)"""
    # Генерируем случайные байты, имитирующие картинки или зашифрованные сессии
    for i in range(1000):
        random_bytes = os.urandom(4000)
        r.set(f"binary:file:{i}", random_bytes)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Подключаемся к локальному инстансу Redis
    r = redis.Redis(host='127.0.0.1', port=PORT)
    
    try:
        run_scenario(r, "1_duplicates", gen_duplicates)
        run_scenario(r, "2_denormalized", gen_denormalized_hashes)
        run_scenario(r, "3_json", gen_json_strings)
        run_scenario(r, "4_binary", gen_binary_compressed)
    except redis.exceptions.ConnectionError:
        print("[!] Ошибка: Не удалось подключиться к Redis. Убедитесь, что выполнили 'start-redis'.")
    finally:
        r.close()

if __name__ == "__main__":
    main()
