"""Тесты доступа к командам /start, /info, /dailydb

В личке chat.id — это id пользователя, а developers в конфиге — словари
{username, id}: доступ проверяется по username отправителя, а не по chat.id.
"""

import datetime as dt
import json

import pytest
from aiogram.types import (
    Chat,
    Message,
    User,
)

from goga import config
from goga.ui.telegram.aiogram.messages import commands

pytestmark = pytest.mark.asyncio

_DEV_CHAT_ID = 101
_DEV_USER_ID = 161423914


@pytest.fixture
def base_config(monkeypatch, tmp_path):
    """Конфиг с чатом разработки и разработчиком Kademn

    Args:
        monkeypatch: фикстура pytest для подмены атрибутов
        tmp_path: фикстура pytest для временного каталога

    Returns:
        словарь конфига
    """
    daily = tmp_path / 'daily.json'
    daily.write_text(json.dumps({'moderator': 'pavel_bass'}), encoding='utf-8')
    cfg = {
        'chats': {'development': [_DEV_CHAT_ID], 'production': [202]},
        'users': {'developers': [{'username': 'Kademn', 'id': _DEV_USER_ID}]},
        'db': {'daily': str(daily)},
    }
    monkeypatch.setattr(config, 'CONFIG', cfg)
    return cfg


@pytest.fixture
def welcome_mock(mocker):
    """Мок отправки приветствия с фото"""
    return mocker.patch.object(commands, 'send_message_with_photo', mocker.AsyncMock())


@pytest.fixture
def send_mock(mocker):
    """Мок отправки текстового сообщения ботом"""
    return mocker.patch.object(commands.bot, 'send_message', mocker.AsyncMock())


def _message(chat_id: int, chat_type: str, username: str, user_id: int) -> Message:
    """Сообщение-команда от заданного пользователя в заданном чате

    Args:
        chat_id: telegram id чата
        chat_type: тип чата (private/supergroup)
        username: username отправителя
        user_id: telegram id отправителя
    """
    return Message(
        message_id=1,
        date=dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.UTC),
        chat=Chat(id=chat_id, type=chat_type),
        from_user=User(id=user_id, is_bot=False, first_name='Тест', username=username),
        text='/info',
    )


async def test_info_private_developer(base_config, welcome_mock):
    """/info в личке разработчика получает ответ"""
    await commands.send_welcome(_message(_DEV_USER_ID, 'private', 'Kademn', _DEV_USER_ID))
    welcome_mock.assert_awaited_once()


async def test_dailydb_private_developer(base_config, send_mock):
    """/dailydb в личке разработчика отправляет содержимое базы ведущих"""
    await commands.show_dailydb(_message(_DEV_USER_ID, 'private', 'Kademn', _DEV_USER_ID))
    send_mock.assert_awaited_once()
    assert 'pavel_bass' in send_mock.call_args.args[1]


@pytest.mark.parametrize('handler', [commands.send_welcome, commands.show_dailydb])
async def test_private_stranger_silent(base_config, welcome_mock, send_mock, handler):
    """Команды в личке пользователя вне developers игнорируются"""
    await handler(_message(777, 'private', 'stranger', 777))
    welcome_mock.assert_not_awaited()
    send_mock.assert_not_awaited()


async def test_dev_chat_allowed_for_any_user(base_config, welcome_mock):
    """В чате разработки команды доступны любому пользователю"""
    await commands.send_welcome(_message(_DEV_CHAT_ID, 'supergroup', 'stranger', 777))
    welcome_mock.assert_awaited_once()


@pytest.mark.parametrize('handler', [commands.send_welcome, commands.show_dailydb])
async def test_production_group_silent(base_config, welcome_mock, send_mock, handler):
    """Команды в боевой группе игнорируются даже от разработчика"""
    await handler(_message(202, 'supergroup', 'Kademn', _DEV_USER_ID))
    welcome_mock.assert_not_awaited()
    send_mock.assert_not_awaited()
