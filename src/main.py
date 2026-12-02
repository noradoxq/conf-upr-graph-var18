"""Точка входа: этап 1, вывод настраиваемых параметров."""
import sys

from config import parse_args
from errors import ConfigError

EXIT_OK = 0
EXIT_ERROR = 1
HEADER = "=== Отладочный вывод параметров ==="
FOOTER = "=" * len(HEADER)


def params_view(cfg):
    """Возвращает параметры в виде пар (ключ, значение)."""
    return [
        ("package_name", cfg.package),
        ("repo_path", cfg.repo),
        ("mode", "test" if cfg.test_mode else "online"),
        ("version", cfg.version),
        ("output_image_path", cfg.output),
        ("ascii_tree", cfg.ascii_tree),
        ("max_depth", cfg.max_depth),
    ]


def print_params(cfg):
    """Выводит параметры в формате ключ: значение."""
    print(HEADER)
    for key, value in params_view(cfg):
        print(f"{key}: {value}")
    print(FOOTER)


def main(argv=None):
    """Запускает приложение и возвращает код завершения."""
    try:
        cfg = parse_args(argv)
    except ConfigError as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return EXIT_ERROR
    print_params(cfg)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
