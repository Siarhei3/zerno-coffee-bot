☕ AI-консультант кофейни «Зерно»

Show Image Show Image Show Image Show Image

Скриншот чата

Веб-чат на Gradio, который отвечает гостям по меню, ценам и часам работы и бронирует столики. Уровень задания: 🟢 База, голый Python-код.

Запуск (Windows)
git clone <ссылка на этот репозиторий>
cd <папка проекта>
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env

Откройте файл .env и впишите ключ Groq (бесплатно: https://console.groq.com/keys).

python app.py

Чат: http://localhost:7860 (светлая тема: http://localhost:7860/?__theme=light)

Функции
Отвечает по базе знаний кофейни (меню, цены, часы, правила).
Бронирует столик через чат или форму: запись в bookings.csv и уведомление владельцу (консоль / Telegram).
Веб-интерфейс с быстрыми кнопками и вкладкой брони.
Паттерны и где они в коде
Паттерн	Где
Контекст (база знаний)	KNOWLEDGE_BASE → SYSTEM_PROMPT
Tool Calling	book_table + TOOLS; цикл в chat() выполняет вызов и отдаёт результат модели
Gradio	gr.Blocks: вкладки «Чат» и «Бронь столика»
Почему голый код

Для базового уровня хватает одного вызова API и одного инструмента — фреймворк добавил бы лишние слои без пользы.

LLM

По умолчанию Groq (openai/gpt-oss-120b), бесплатный тариф. Локально без ключа — Ollama: в .env укажите LLM_BASE_URL=http://localhost:11434/v1 и LLM_MODEL=llama3.1.