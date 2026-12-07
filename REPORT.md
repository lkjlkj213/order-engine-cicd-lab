# Отчёт по практической работе: Построение конвейера CI/CD и непрерывное тестирование (Continuous Testing)

## 1. Цель работы и стек технологий
В рамках практической работы реализован автоматизированный конвейер непрерывной интеграции и доставки (**CI/CD**) по сквозной логике:

```text
Git -> Build -> Test -> Analysis -> Quality Gate -> Deploy (+ Notify)
```

**Используемые инструменты:**
- **Система контроля версий:** Git (локальный репозиторий, ветка `main`, теги `v1.0.0`, `v1.0.1-fail`, `v1.0.2`).
- **Платформа CI/CD:** GitHub Actions (рабочий процесс [`.github/workflows/ci.yml`](.github/workflows/ci.yml)).
- **Язык и проект:** Python 3.14, пакет [`order_engine`](src/order_engine/) (валидация заказов, расчёт скидок/налогов/доставки, управление складскими остатками).
- **Модульное тестирование и покрытие:** `pytest` 9.1.1, `pytest-cov` 7.1.0, `coverage` 7.16.2.
- **Статический анализ и Quality Gate:** `ruff` 0.17.1, `pylint` 4.1.3, `bandit` 1.9.4, конфигурация SonarQube / SonarCloud ([`sonar-project.properties`](sonar-project.properties)), собственный скрипт [`scripts/quality_gate.py`](scripts/quality_gate.py).

> **Примечание о среде выполнения:** Репозиторий, коммиты, файл workflow GitHub Actions (проверен через `PyYAML`: 6 заданий `build`, `test`, `analysis`, `quality_gate`, `deploy`, `notify`), модульные тесты, статический анализ, расчёт покрытия, оценка Quality Gate и упаковка релиза **реально выполнены локально** через оркестратор [`scripts/run_local_pipeline.py`](scripts/run_local_pipeline.py). Для запуска облачного раннера на GitHub.com достаточно привязать удалённый репозиторий (`git remote add origin <URL> && git push -u origin main`).

---

## 2. Структура репозитория и файл зависимостей (`requirements.txt`)
```text
cicd_pipeline_lab/
├── .github/workflows/ci.yml     # Конвейер GitHub Actions
├── src/order_engine/            # Исходный код сервиса (5 модулей, 137 инструкций)
├── tests/                       # 44 модульных теста pytest
├── scripts/                     # Скрипты этапов Build, Quality Gate, Notify, локальный раннер
├── artifacts/                   # Артефакты последнего прогона (JUnit XML, Coverage, JSON-отчёты)
├── artifacts_runs/              # Сохранённые снимки всех 3 прогонов (run1_pass, run2_fail, run3_fix)
├── report_assets/               # Диаграммы и графики отчёта
├── requirements.txt             # Зависимости проекта и CI-инструментов
├── pyproject.toml               # Настройки pytest, coverage, ruff, pylint
└── sonar-project.properties     # Настройки SonarQube / SonarCloud
```

---

## 3. Выбор платформы CI и конфигурация конвейера GitHub Actions

Для автоматизации выбрана платформа **GitHub Actions**, так как она не требует развёртывания отдельного CI-сервера, поддерживает граф зависимостей `needs` между этапами, кэширование `pip`, встроенную выгрузку артефактов (`actions/upload-artifact@v4`) и нативную интеграцию с SonarCloud (`SonarSource/sonarqube-scan-action@v5`).

Логика конвейера в [`.github/workflows/ci.yml`](.github/workflows/ci.yml):
1. **Git (`actions/checkout@v4`)**: получение исходного кода и полной истории (`fetch-depth: 0` на этапе анализа для SonarQube/SonarCloud).
2. **Build (`build`)**: проверка согласованности зависимостей (`pip check`), компиляция байт-кода (`compileall`), дымовой импорт `order_engine`, упаковка `order_engine-<sha>.tar.gz` и расчёт контрольной суммы `SHA-256`.
3. **Test (`test`, `needs: build`)**: запуск 44 тестов `pytest`, формирование JUnit-отчёта (`artifacts/junit-report.xml`) и отчётов покрытия (`coverage.xml`, `coverage.json`, `htmlcov/`).
4. **Static Analysis (`analysis`, `needs: test`)**: запуск `ruff`, `pylint` (оценка качества по 10-балльной шкале), `bandit` (SAST-проверка безопасности) и шага `SonarCloud / SonarQube Scan` (при активном `SONAR_ENABLED=true`).
5. **Quality Gate (`quality_gate`, `needs: [test, analysis]`)**: строгая проверка критериев качества скриптом `scripts/quality_gate.py`.
6. **Deploy (`deploy`, `needs: [build, quality_gate]`)**: развёртывание проверенного архива в staging с проверкой SHA-256 и записью `deployment-manifest.json` (выполняется только при `push` в `main` после прохождения Quality Gate).
7. **Notification (`notify`, `needs: all`, `if: always()`)**: генерация оповещения о результате прогона для GitHub Step Summary / Slack / Telegram Webhook.

---

## 4. Демонстрация запусков конвейера (Pass -> Fail -> Fix)

### Сводная таблица прогонов

| Прогон | Коммит / Тег | Git | Build | Test | Analysis | Quality Gate | Deploy | Notify | Итог |
|---|---|---|---|---|---|---|---|---|---|
| **Run #1** | `0147cfd` (`v1.0.0`) | 0.21s OK | 7.23s OK | 8.33s (44/44 OK) | 7.97s OK | 1.59s PASS | 0.01s DEPLOYED | 0.45s OK | **PASSED** |
| **Run #2** | `e6abc1d` (`v1.0.1-fail`) | 0.20s OK | 7.18s OK | 6.42s (**1 FAILED**, 43 OK) | SKIPPED | SKIPPED | BLOCKED | 0.56s ALERT | **FAILED** |
| **Run #3** | `b427eea` (`v1.0.2`) | 0.19s OK | 6.52s OK | 6.82s (44/44 OK) | 8.54s OK | 1.81s PASS | 0.02s DEPLOYED | 0.80s OK | **PASSED** |

### Анализ неуспешного конвейера (`Run #2`, коммит `e6abc1d`)
В тест `test_apply_discount_vip20` ([`tests/test_pricing.py`](tests/test_pricing.py)) была намеренно внесена ошибка ожидания: `assert discounted == 850.0` вместо `800.0` (скидка 20% от 1000.0).

Фрагмент реального вывода `pytest` и отчёта `artifacts_runs/run2_fail/junit-report.xml`:
```text
tests/test_pricing.py::test_apply_discount_vip20 FAILED [ 38%]
>       assert discounted == 850.0
E       assert 800.0 == 850.0
tests\test_pricing.py:37: AssertionError
======================== 1 failed, 43 passed in 2.47s =========================
```
Из-за кода возврата `1` на этапе `Test` конвейер прервал цепочку перед `Analysis`, `Quality Gate` и `Deploy` (неисправная сборка не допущена до развёртывания), сохранил JUnit-артефакты (`if: always()`) и сформировал тревожное уведомление:
```text
[FAIL] CI/CD Pipeline FAILED on `main` (e6abc1d)
- Git & Build: success
- Test & Coverage: failure
- Static Analysis: skipped
- Quality Gate: skipped
- Deploy: skipped
```

### Исправление и повторный запуск (`Run #3`, коммит `b427eea`)
После восстановления корректного ожидания `assert discounted == 800.0` конвейер успешно выполнил все этапы. Пакет `order_engine-b427eea.tar.gz` (`sha256: d65e129ab9497a61eb3d5c01daa82da1e12fae1042e246ec8de2596fae3c9e59`) развёрнут в `staging` (`artifacts/deploy/deployment-manifest.json`).

---

## 5. Покрытие кода тестами (Coverage Analysis) и Quality Gate

| Модуль | Инструкции | Покрыто | Ветки | Покрыто веток | Покрытие |
|---|---|---|---|---|---|
| `src/order_engine/__init__.py` | 6 | 6 | 0 | 0 | **100.00%** |
| `src/order_engine/inventory.py` | 48 | 48 | 20 | 20 | **100.00%** |
| `src/order_engine/models.py` | 7 | 7 | 0 | 0 | **100.00%** |
| `src/order_engine/pricing.py` | 44 | 44 | 18 | 18 | **100.00%** |
| `src/order_engine/validator.py` | 32 | 32 | 20 | 20 | **100.00%** |
| **ИТОГО** | **137** | **137** | **58** | **58** | **100.00%** |

**Критерии Quality Gate (`artifacts/quality-gate-result.json`):**
- Проваленные/ошибочные тесты: `0` (порог `== 0`) — **PASS**
- Покрытие строками: `100.00%` (порог `>= 85.00%`) — **PASS**
- Оценка Pylint: `10.00 / 10.00` (порог `>= 8.50`) — **PASS**
- Нарушения Ruff: `0` (порог `== 0`) — **PASS**
- Уязвимости Bandit (HIGH/MEDIUM): `0` (порог `== 0`) — **PASS**

---

## 6. Схема процесса непрерывного тестирования (Continuous Testing)

```mermaid
flowchart LR
    A[1. Git Commit / PR] --> B[2. Build & Deps]
    B --> C[3. Unit Tests & Coverage]
    C --> D[4. Static Analysis & Sonar]
    D --> E{5. Quality Gate}
    E -- PASS & main --> F[6. Deploy Staging]
    E -- FAIL --> G[Notify: Alert & Block]
    C -- Test Fail --> G
    C -. Artifacts .-> H[(JUnit XML / HTML Cov)]
    D -. Artifacts .-> H
    G --> A
```

Графические диаграммы также сохранены в каталоге `report_assets/` и встроены в итоговый Word-документ [`Otchet_CICD_Pipeline.docx`](Otchet_CICD_Pipeline.docx).

---

## 7. Заключение
Спроектированный и протестированный конвейер в полном объёме реализует целевую логику **`Git -> Build -> Test -> Analysis -> Quality Gate -> Deploy`**. Практическая проверка показала, что автоматизированное модульное тестирование в связке с Quality Gate и системой уведомлений немедленно блокирует дефектные изменения на стадии тестирования и гарантирует выпуск в staging только проверенного кода со 100%-м покрытием тестами и высокой оценкой статического анализа.
