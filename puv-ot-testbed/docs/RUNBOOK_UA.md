# Інструкція з використання PUV-OT Testbed

## Вимоги

- Python 3.11+
- Залежності: numpy, pandas, scikit-learn, pydantic, cryptography, structlog, typer, matplotlib, scipy, pyyaml
- Для тестування: pytest, hypothesis
- Для Docker: docker, docker-compose

## Встановлення

```bash
cd puv-ot-testbed
pip install -e ".[test]"
```

## Режими роботи

### A. RETRO -- перерахунок таблиць з агрегатів

Не потребує даних HAI. Працює лише з CSV у `supplement/`.

```bash
# Запустити перерахунок таблиць 1, 2, 5-9 і LOO
python -m puvot.cli retro --supplement-dir supplement --output-dir output

# Перевірити агрегати оригінальним скриптом
python supplement/check_aggregates.py

# Запустити тести етапу E1
pytest tests/test_retro.py -v
```

Результати зберігаються у `output/retro_results.json` з `evidence_mode=RETRO`.

### B. REPLAY -- повторна реалізація на HAI 23.05

Потребує файл `data/test1.csv` з HAI 23.05.

```bash
# Завантажте дані:
# https://github.com/icsdataset/hai/tree/master/hai-23.05

# Запустити replay для 5 сідів
python -m puvot.cli replay --data-dir data --seeds 0,1,2,3,4
```

Результати позначаються `evidence_mode=REPLAY`.

### C. UMSF -- агентний парний експеримент

#### Пілот (10 сесій)

```bash
python -m puvot.cli umsf-pilot --n-sessions 10

# Результати: evidence_mode=PILOT
# Виключаються з основної оцінки
```

#### Основний запуск

```bash
# Без Docker (локальні черги asyncio)
python -m puvot.cli umsf-run --n-sessions 43

# З Docker (ізольовані контейнери)
docker-compose up
```

Результати: `evidence_mode=UMSF`. Порожні клітинки лишаються порожніми.

### Аудит і оцінка

```bash
# Перевірка цілісності журналів
python -m puvot.cli audit --log-dir output

# Оцінка sealed-набору
python -m puvot.cli score --log-dir output

# Генерація звіту
python -m puvot.cli report --output-dir output
```

### Генерація рисунків

```bash
python -m puvot.cli figures --supplement-dir supplement --output-dir output/figures
```

## Запуск усіх тестів

```bash
pytest tests/ -v
```

## Перевірка відтворюваності

```bash
# Крок 1: Запустити RETRO і порівняти з calculated.txt
python -m puvot.cli retro
diff <(python supplement/check_aggregates.py) supplement/calculated.txt

# Крок 2: Запустити тести
pytest tests/ -v

# Крок 3: Повторний запуск дає ідентичні хеші
python -m puvot.cli retro
# Порівняти output/retro_results.json
```

## Заборони

- Не вигадувати результати УМСФ, яких немає в журналах
- Не називати hold простоєм, а repair -- невдалим розгортанням
- Не відкидати запуски через "незручний" результат
- Не підключатися до реальних OT-систем
