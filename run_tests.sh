```bash

python -m pip install --no-deps -e .
python -m pip install -r requirements-dev.txt
ruff check .
ruff format --check .
python -m pytest -v
```

