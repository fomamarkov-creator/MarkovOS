#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
BANACHOS v8.3 — AUTONOMOUS AI EMULATOR & SELF-EVOLVING RUNTIME (bAI_EMULATOR)
Author: Efim S. Markov & AI Collaborator (2026)
Repository: https://github.com
Formalism: In-OS Qwen2.5-Coder-1.5B Integration, Safe Sandbox File Evolution
================================================================================
"""

import os
import re
import sys
import json
import shutil
import urllib.request
import subprocess

# Автоопределение корневой директории репозитория MarkovOS
REPO_DIR = os.path.dirname(os.path.abspath(__file__))
BACKUP_DIR = os.path.join(REPO_DIR, ".bbackup")
os.makedirs(BACKUP_DIR, exist_ok=True)

LLM_URL = os.environ.get("BANACHOS_LLM_URL", "http://127.0.0")

def load_os_instructions() -> str:
    """Читает AI_INSTRUCTIONS.md из репозитория для погружения модели в среду MarkovOS."""
    instr_path = os.path.join(REPO_DIR, "AI_INSTRUCTIONS.md")
    core_rules = ""
    if os.path.exists(instr_path):
        with open(instr_path, "r", encoding="utf-8") as f:
            core_rules = f.read()[:3200]

    return f"""Ты — встроенное ИИ-ядро bEVOLUTION / bNEURAL операционной системы MarkovOS (BanachOS v8.3).
Ты находишься внутри живой файловой системы ОС. Все алгоритмы подчиняются Новой Физической Математике:
- Кольцо вычетов Z/256Z (256 ≡ 0)
- Базовый Липшицев зазор упругости LE_BASE = 0.024
- Шаг винтовой фазы ZETA = 1.024

Контекст архитектуры из репозитория:
{core_rules}

Инструменты для работы с файлами ОС (используй строго по одному тегу за шаг):
1. Прочитать модуль ОС: [READ_FILE: имя_файла]
2. Обновить/создать модуль ОС (пиши файл целиком):
[WRITE_FILE: имя_файла]
полный код файла
[/WRITE_FILE]
3. Запустить верификацию ядра (pytest): [RUN_TEST]

Правила:
- Перед изменением файла обязательно прочитай его через [READ_FILE].
- Не нарушай инвариант 0.024 и проверку pytest.
- Когда задача выполнена, дай финальный ответ текстом без тегов."""

def query_model(messages: list) -> str:
    """Отправка запроса к локальному llama-server (Windows ПК или Google Colab)."""
    payload = {
        "messages": messages,
        "temperature": 0.15,
        "max_tokens": 2048
    }
    req = urllib.request.Request(
        LLM_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["choices"]["message"]["content"]

def safe_repo_path(filename: str) -> str:
    """Липшицев барьер путей: запрещает выход за пределы папки MarkovOS."""
    target = os.path.abspath(os.path.join(REPO_DIR, filename.strip()))
    if not target.startswith(REPO_DIR):
        raise PermissionError(f"БЛОКИРОВКА (256 ≡ 0): Попытка выхода за пределы репозитория -> {filename}")
    return target

def execute_ai_cycle(task: str, max_steps: int = 6):
    os_files = sorted([f for f in os.listdir(REPO_DIR) if f.endswith((".py", ".hpp", ".cpp", ".md"))])
    messages = [
        {"role": "system", "content": load_os_instructions() + f"\nФайлы в ОС: {', '.join(os_files)}"},
        {"role": "user", "content": task}
    ]
    last_written_file = None

    for step in range(max_steps):
        try:
            reply = query_model(messages)
        except Exception as e:
            print(f"[ERROR] Сервер llama-server недоступен по адресу {LLM_URL}: {e}")
            return

        messages.append({"role": "assistant", "content": reply})
        print(f"\n[bNEURAL | Шаг {step + 1}]:\n{reply}\n")

        # 1. Чтение файла из репозитория
        m_read = re.search(r"\[READ_FILE:\s*(.*?)\]", reply)
        if m_read:
            fname = m_read.group(1)
            try:
                fpath = safe_repo_path(fname)
                with open(fpath, "r", encoding="utf-8") as f:
                    content = f.read()
                messages.append({"role": "user", "content": f"Содержимое {fname}:\n```\n{content}\n```"})
            except Exception as e:
                messages.append({"role": "user", "content": f"Ошибка чтения {fname}: {e}"})
            continue

        # 2. Запись/обновление файла с резервным копированием
        m_write = re.search(r"\[WRITE_FILE:\s*(.*?)\](.*?)\[/WRITE_FILE\]", reply, re.DOTALL)
        if m_write:
            fname = m_write.group(1)
            code_body = re.sub(r"^```[a-zA-Z]*\n|\n```$", "", m_write.group(2).strip())
            try:
                fpath = safe_repo_path(fname)
                if os.path.exists(fpath):
                    shutil.copy2(fpath, os.path.join(BACKUP_DIR, os.path.basename(fname) + ".bak"))
                with open(fpath, "w", encoding="utf-8") as f:
                    f.write(code_body + "\n")
                last_written_file = fpath
                print(f"[bFS] Модуль '{fname}' обновлен (бэкап в .bbackup/).")
                messages.append({"role": "user", "content": f"Файл {fname} сохранен. Вызови [RUN_TEST] для проверки."})
            except Exception as e:
                messages.append({"role": "user", "content": f"Ошибка записи {fname}: {e}"})
            continue

        # 3. Верификация через pytest (при сбое срабатывает откат 256 ≡ 0)
        if "[RUN_TEST]" in reply:
            print("[bDEBUG] Запуск верификации ядра (pytest)...")
            res = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=REPO_DIR, capture_output=True, text=True)
            if res.returncode == 0:
                print("[bDEBUG] ВЕРИФИКАЦИЯ ПРОЙДЕНА (100% PASSED).")
                messages.append({"role": "user", "content": "Все тесты pytest прошли на 100%. Заверши ответ."})
            else:
                print("[bHEALER] СБОЙ ТЕСТОВ! Откат изменений из .bbackup (триггер 256 ≡ 0)...")
                if last_written_file:
                    bak = os.path.join(BACKUP_DIR, os.path.basename(last_written_file) + ".bak")
                    if os.path.exists(bak):
                        shutil.copy2(bak, last_written_file)
                messages.append({"role": "user", "content": f"Тесты упали, файл откачен:\n{res.stdout}\n{res.stderr}\nИсправь ошибку."})
            continue

        break

if __name__ == "__main__":
    print("================================================================================")
    print("   MARKOVOS / BANACHOS v8.3 — СРЕДА ЭМУЛЯЦИИ С АВТОНОМНЫМ ИИ (bAI_EMULATOR)     ")
    print("================================================================================")

    # Режим автоматической проверки для Google Colab или GitHub Actions
    if "--auto-test" in sys.argv:
        execute_ai_cycle("Прочитай файл banachos_mem.py, проверь соблюдение инварианта LE_BASE = 0.024 и дай краткий отчет.")
        sys.exit(0)

    # Интерактивный режим для ПК
    while True:
        user_cmd = input("\nbSHELL [MarkovOS] > ").strip()
        if user_cmd.lower() in ("exit", "quit"):
            break
        if user_cmd:
            execute_ai_cycle(user_cmd)
