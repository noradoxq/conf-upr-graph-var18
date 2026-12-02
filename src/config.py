"""Разбор и проверка параметров командной строки."""
import argparse
import os
import re
from dataclasses import dataclass

from errors import ConfigError

COORD_RE = re.compile(r"[\w.\-]+:[\w.\-]+")
TEST_NAME_RE = re.compile(r"[A-Z]+")
URL_RE = re.compile(r"https?://[^\s/]+\S*")
VERSION_RE = re.compile(r"[\w.\-+]+")
MIN_DEPTH = 0
DEFAULT_DEPTH = 3
DEFAULT_OUTPUT = "graph.png"
DEFAULT_REPO = "https://repo.maven.apache.org/maven2"
PNG_EXT = ".png"


@dataclass
class Config:
    """Параметры, заданные пользователем."""

    package: str
    repo: str
    test_mode: bool
    version: str
    output: str
    ascii_tree: bool
    max_depth: int


def add_source_options(parser):
    """Добавляет опции, описывающие источник данных."""
    parser.add_argument(
        "--package", required=True,
        help="имя пакета groupId:artifactId (в тесте: A, B, ...)",
    )
    parser.add_argument(
        "--repo", default=DEFAULT_REPO,
        help="URL репозитория или файл тестового репозитория",
    )
    parser.add_argument(
        "--test-mode", action="store_true",
        help="режим тестового репозитория (--repo задает файл)",
    )
    parser.add_argument("--version", default="", help="версия пакета")


def add_view_options(parser):
    """Добавляет опции анализа и вывода."""
    parser.add_argument(
        "--output", default=DEFAULT_OUTPUT,
        help="имя файла с изображением графа (.png)",
    )
    parser.add_argument(
        "--ascii-tree", action="store_true",
        help="выводить зависимости в виде ASCII-дерева",
    )
    parser.add_argument(
        "--max-depth", type=int, default=DEFAULT_DEPTH,
        help="максимальная глубина анализа зависимостей",
    )


def build_parser():
    """Создает разборщик опций командной строки."""
    parser = argparse.ArgumentParser(
        prog="depgraph",
        description="Граф зависимостей Maven-пакета.",
    )
    add_source_options(parser)
    add_view_options(parser)
    return parser


def check_package(cfg):
    """Проверяет имя пакета."""
    pattern = TEST_NAME_RE if cfg.test_mode else COORD_RE
    if not pattern.fullmatch(cfg.package):
        hint = "A, B, ..." if cfg.test_mode else "groupId:artifactId"
        raise ConfigError(
            f"недопустимое имя пакета '{cfg.package}', нужно: {hint}"
        )


def check_repo(cfg):
    """Проверяет URL репозитория или путь к тестовому файлу."""
    if cfg.test_mode:
        if not os.path.isfile(cfg.repo):
            raise ConfigError(f"файл тестового репозитория не найден: "
                              f"'{cfg.repo}'")
    elif not URL_RE.fullmatch(cfg.repo):
        raise ConfigError(f"недопустимый URL репозитория: '{cfg.repo}'")


def check_version(cfg):
    """Проверяет версию пакета (обязательна вне тестового режима)."""
    if cfg.test_mode:
        return
    if not VERSION_RE.fullmatch(cfg.version):
        raise ConfigError("нужно указать корректную --version пакета")


def check_output(cfg):
    """Проверяет имя файла изображения."""
    stem, ext = os.path.splitext(os.path.basename(cfg.output))
    if not stem or ext.lower() != PNG_EXT:
        raise ConfigError(f"имя файла должно иметь вид name{PNG_EXT}")


def check_depth(cfg):
    """Проверяет максимальную глубину."""
    if cfg.max_depth < MIN_DEPTH:
        raise ConfigError("--max-depth не может быть отрицательной")


def parse_args(argv=None):
    """Разбирает и проверяет аргументы, возвращает Config."""
    cfg = Config(**vars(build_parser().parse_args(argv)))
    check_package(cfg)
    check_repo(cfg)
    check_version(cfg)
    check_output(cfg)
    check_depth(cfg)
    return cfg