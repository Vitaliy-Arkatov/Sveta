# Sveta

Голосовой интерфейс для планшета на базе Raspberry Pi.

## Локальный сервер

Ключи не хранятся в браузере и не должны попадать в GitHub.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export OPENROUTER_KEY='новый_ключ'
export OPENROUTER_MODEL='google/gemma-3-27b-it:free'
uvicorn server:app --host 0.0.0.0 --port 8000
```

Проверка:

```bash
curl http://<IP-RASPBERRY-PI>:8000/api/health
```

Открой интерфейс на планшете по адресу `http://<IP-RASPBERRY-PI>:8000`.
