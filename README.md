# Order Engine — CI/CD Pipeline & Continuous Testing Lab

Учебный программный проект для демонстрации полного цикла **CI/CD** и **непрерывного тестирования (Continuous Testing)** по схеме:

`Git -> Build -> Test -> Analysis -> Quality Gate -> Deploy`

## Стек технологий
- **VCS / Hosting:** Git, GitHub
- **CI/CD Platform:** GitHub Actions (`.github/workflows/ci.yml`)
- **Language:** Python 3.12+
- **Testing & Coverage:** `pytest`, `pytest-cov`, `coverage`
- **Static Analysis & Security:** `ruff`, `pylint`, `bandit`, SonarQube / SonarCloud (`sonar-project.properties`)

## Структура проекта
```text
cicd_pipeline_lab/
├── .github/workflows/ci.yml   # Конвейер GitHub Actions
├── src/order_engine/          # Исходный код сервиса обработки заказов
│   ├── __init__.py
│   ├── models.py
│   ├── validator.py
│   ├── pricing.py
│   └── inventory.py
├── tests/                     # Модульные тесты (pytest)
│   ├── test_validator.py
│   ├── test_pricing.py
│   └── test_inventory.py
├── scripts/                   # Скрипты этапов Build, Quality Gate, Notify и локального запуска
│   ├── build_package.py
│   ├── quality_gate.py
│   ├── notify.py
│   └── run_local_pipeline.py
├── requirements.txt           # Зависимости проекта и CI-инструментов
├── pyproject.toml             # Конфигурация pytest, coverage, ruff, pylint
└── sonar-project.properties   # Конфигурация SonarQube / SonarCloud
```

## Локальный запуск конвейера CI/CD
```bash
pip install -r requirements.txt
python scripts/run_local_pipeline.py
```

## Публикация в GitHub для запуска облачного конвейера
```bash
git remote add origin https://github.com/<username>/<repo>.git
git push -u origin main
```
Для интеграции с SonarCloud добавьте секрет `SONAR_TOKEN` и переменную `SONAR_ENABLED=true` в настройках репозитория GitHub.
