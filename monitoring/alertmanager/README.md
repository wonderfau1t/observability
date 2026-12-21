# Уведомления в Telegram

Перед первым запуском создай в корне проекта каталог `.secrets` с правами `700`.
Положи в него два однострочных файла без кавычек.

- В `telegram_token` запиши токен бота от BotFather.
- В `telegram_chat_id` запиши числовой идентификатор чата.

Отправь боту команду `/start` в личном чате. Файлы должны быть доступны
для чтения внутри контейнера. Docker Compose монтирует их в `/run/secrets`.
Каталог исключён из Git.

Запусти `docker compose up -d`. Открой [дашборд](http://localhost:3000/d/orders/obrabotka-zakazov),
[правила Prometheus](http://localhost:9090/alerts) и [Alertmanager](http://localhost:9093).
После смены токена выполни `docker compose up -d --force-recreate --no-deps alertmanager`.

## Проверка на локальном стенде

Команды создают тестовые заказы и вызывают реальные уведомления в выбранном чате.
Выполняй их из корня проекта при запущенных сервисах.

```sh
PROCESSING_DELAY_MS=8000 docker compose up -d --no-deps worker
python3 scripts/create_orders.py --count 80 --interval 0.15
```

Дождись FIRING для WorkerSlow и RabbitQueueHigh. Верни обычную задержку.

```sh
docker compose up -d --no-deps worker
```

Для ApiDown останови Producer командой `docker compose stop producer`.
После FIRING сразу верни его командой `docker compose start producer`.
Дождись RESOLVED. На обновление p95 может уйти до пяти минут.
При отсутствии заказов за последние пять минут панели SLI показывают «Нет данных».

## Проверка правил без отправки сообщений

Тесты проверяют длительность нарушений и порог очереди на искусственных данных.

```sh
docker compose run --rm --no-deps \
  -v "$PWD/monitoring/prometheus:/tests:ro" \
  --entrypoint promtool prometheus test rules /tests/alerts.test.yml
```
