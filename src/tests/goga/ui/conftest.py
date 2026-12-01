"""Окружение UI-тестов: модули бота читают токен Telegram при импорте"""

import os

# goga.ui.telegram читает TELEGRAM_BOT_TOKEN на уровне модуля; токен фейковый,
# сеть в тестах мокается
os.environ.setdefault('TELEGRAM_BOT_TOKEN', '123456789:AA-test-token')
