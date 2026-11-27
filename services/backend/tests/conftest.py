"""Dummy settings so ``Config`` validates in tests.

Under pytest ``backend.ENV_FILE`` is ``.env.test``, which is not in the
repo, so every required field must come from the environment. Real values
already in the environment win (``setdefault``).
"""

import os

_TEST_ENV = {
    "REDIS_HOST": "localhost",
    "REDIS_PORT": "6379",
    "REDIS_PASSWORD": "test",
    "POSTGRES_USER": "test",
    "POSTGRES_PASSWORD": "test",
    "POSTGRES_DB": "test",
    "POSTGRES_HOST": "localhost",
    "POSTGRES_PORT": "5432",
    "LOG_LEVEL": "INFO",
    "APP_ENVIRONMENT": "dev",
    "SECRET_KEY": "test-secret",
    "ALGHORITM": "HS256",
    "PARSER_URL": "http://localhost:8010/search",
    "OPENAI_API_KEY": "test",
    "OPENAI_MODEL": "test-model",
    "OPENAI_BASE_URL": "http://localhost:9/v1",
}

for _key, _value in _TEST_ENV.items():
    os.environ.setdefault(_key, _value)
