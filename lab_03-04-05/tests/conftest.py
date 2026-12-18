"""Позволяет запускать тесты как из папки игры, так и из корня репозитория."""

import sys
from pathlib import Path

# Папка игры содержит дефисы в имени, поэтому тесты импортируют её через
# importlib; для этого в пути поиска должен быть её родительский каталог.
repository_root = str(Path(__file__).resolve().parents[2])
if repository_root not in sys.path:
    sys.path.insert(0, repository_root)
