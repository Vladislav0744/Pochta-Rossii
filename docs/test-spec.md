# Тест-спецификация

Инструмент: `unittest` (встроенный модуль Python).
Запуск: `python -m unittest discover -v`.
Всего тестов: 63.

| Модуль тестов | Что проверяется | Ожидаемый результат |
|---|---|---|
| `test_models.py` | `skolko_dney`, `rasst` | Округление вверх, формула расстояния |
| `test_models.py` | `Posylka`, `Otdel` | Инициализация полей, `seychas_gde`, `proshlo_dney`, `zabrat`, `nayti`, `ochistit` |
| `test_protocol.py` | `send_message`/`recv_message` | Big Endian `!I`, лимит >10 МБ, битый JSON, закрытый сокет |
| `test_database.py` | `Holder` | Добавление/удаление отделений, расстояние, перемотка времени, выдача, сохранение/загрузка |
| `test_database.py` | Удаление отделения с посылками | Возврат отправителю или пометка `-1` (утеряна) |
| `test_server.py` | `dispatch` | Успешные команды, дубликаты, отсутствующие поля, неверная скорость, неизвестная команда |