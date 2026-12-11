"""Визуализация графа зависимостей Maven: этап 2, прямые зависимости."""
import argparse
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as element_tree
from dataclasses import dataclass

COORD_RE = re.compile(r"[\w.\-]+:[\w.\-]+")
TEST_NAME_RE = re.compile(r"[A-Z]+")
URL_RE = re.compile(r"https?://[^\s/]+\S*")
VERSION_RE = re.compile(r"[\w.\-+]+")
PROP_RE = re.compile(r"\$\{([^}]+)\}")
MIN_DEPTH = 0
DEFAULT_DEPTH = 3
DEFAULT_OUTPUT = "graph.png"
DEFAULT_REPO = "https://repo.maven.apache.org/maven2"
PNG_EXT = ".png"
TIMEOUT = 20
MAX_PARENTS = 10
NODE_PARTS = 3
SKIP_SCOPES = ("test", "provided", "system")
EXIT_OK = 0
EXIT_ERROR = 1


class ConfigError(Exception):
    """Ошибка в параметрах командной строки."""


class DepError(Exception):
    """Ошибка получения или разбора данных о зависимостях."""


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


def pom_url(repo, group, artifact, version):
    """Формирует URL POM-файла по координатам пакета."""
    path = group.replace(".", "/")
    name = f"{artifact}-{version}.pom"
    return f"{repo.rstrip('/')}/{path}/{artifact}/{version}/{name}"


def download(url):
    """Скачивает файл по URL и возвращает его содержимое."""
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
            return response.read()
    except (OSError, ValueError) as err:
        raise DepError(f"не удалось загрузить {url}: {err}") from err


def parse_pom(data):
    """Разбирает XML POM-файла и убирает пространства имен."""
    try:
        root = element_tree.fromstring(data)
    except element_tree.ParseError as err:
        raise DepError(f"некорректный POM: {err}") from err
    for element in root.iter():
        if isinstance(element.tag, str):
            element.tag = element.tag.rpartition("}")[2]
    return root



def fetch_pom(repo, group, artifact, version):
    """Загружает и разбирает POM заданного пакета."""
    return parse_pom(download(pom_url(repo, group, artifact, version)))


def text_of(element, name):
    """Возвращает текст дочернего элемента или пустую строку."""
    child = element.find(name)
    if child is None or child.text is None:
        return ""
    return child.text.strip()


def inherited(root, name):
    """Значение поля проекта или, если его нет, поля parent."""
    value = text_of(root, name)
    parent = root.find("parent")
    if value or parent is None:
        return value
    return text_of(parent, name)


def read_props(root):
    """Собирает свойства POM, включая встроенные project.*."""
    version = inherited(root, "version")
    props = {
        "project.version": version,
        "pom.version": version,
        "version": version,
        "project.groupId": inherited(root, "groupId"),
    }
    parent = root.find("parent")
    if parent is not None:
        props["project.parent.version"] = text_of(parent, "version")
    section = root.find("properties")
    if section is not None:
        for child in section:
            props[child.tag] = (child.text or "").strip()
    return props


def read_managed(root):
    """Читает блок dependencyManagement: версии и области видимости."""
    managed = {}
    path = "dependencyManagement/dependencies/dependency"
    for dep in root.findall(path):
        key = f"{text_of(dep, 'groupId')}:{text_of(dep, 'artifactId')}"
        managed[key] = {
            "version": text_of(dep, "version"),
            "scope": text_of(dep, "scope"),
        }
    return managed


def collect_context(repo, root, level=0):
    """Собирает свойства и managed-версии с учетом цепочки parent."""
    props, managed = {}, {}
    parent = root.find("parent")
    if parent is not None and level < MAX_PARENTS:
        parent_root = fetch_pom(
            repo,
            text_of(parent, "groupId"),
            text_of(parent, "artifactId"),
            text_of(parent, "version"),
        )
        props, managed = collect_context(repo, parent_root, level + 1)
    props.update(read_props(root))
    managed.update(read_managed(root))
    return props, managed


def resolve(value, props):
    """Подставляет значения свойств вместо ${...}."""
    for _ in range(MAX_PARENTS):
        new = PROP_RE.sub(lambda m: props.get(m.group(1), m.group(0)), value)
        if new == value:
            break
        value = new
    return value


def clean_version(version):
    """Упрощает диапазон версий до первой границы."""
    if not version.startswith(("[", "(")):
        return version
    parts = version.strip("[]()").split(",")
    return parts[0].strip() or parts[-1].strip()


def pick(dep, info, name, props):
    """Поле зависимости; если его нет, берется из dependencyManagement."""
    value = text_of(dep, name) or info.get(name, "")
    return resolve(value, props)


def build_dep(dep, props, managed):
    """Возвращает 'group:artifact:version' или None, если пропустить."""
    group = resolve(text_of(dep, "groupId"), props)
    artifact = resolve(text_of(dep, "artifactId"), props)
    info = managed.get(f"{group}:{artifact}", {})
    scope = pick(dep, info, "scope", props)
    if scope in SKIP_SCOPES or text_of(dep, "optional") == "true":
        return None
    version = clean_version(pick(dep, info, "version", props))
    unresolved = "${" in f"{group}{artifact}{version}"
    if not version or unresolved:
        return None
    return f"{group}:{artifact}:{version}"


def split_node(node):
    """Разбирает 'group:artifact:version' на три части."""
    parts = node.split(":")
    if len(parts) != NODE_PARTS:
        raise DepError(f"некорректные координаты пакета: {node}")
    return parts


def direct_dependencies(repo, node):
    """Возвращает прямые зависимости пакета 'group:artifact:version'."""
    group, artifact, version = split_node(node)
    root = fetch_pom(repo, group, artifact, version)
    props, managed = collect_context(repo, root)
    section = root.find("dependencies")
    if section is None:
        return []
    items = section.findall("dependency")
    found = (build_dep(item, props, managed) for item in items)
    return list(dict.fromkeys(dep for dep in found if dep))


def parse_test_line(line, number):
    """Разбирает строку тестового файла, возвращает (имя, зависимости)."""
    name, sep, rest = line.partition(":")
    name = name.strip()
    deps = rest.replace(",", " ").split()
    names = [name] + deps
    if not sep or not all(TEST_NAME_RE.fullmatch(item) for item in names):
        raise DepError(f"строка {number}: ожидается 'A: B C', имена A-Z")
    return name, deps


def load_test_repo(path):
    """Читает файл тестового репозитория в словарь {пакет: [зависимости]}."""
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError as err:
        raise DepError(f"не удалось прочитать {path}: {err}") from err
    repo = {}
    for number, line in enumerate(lines, start=1):
        if line.strip():
            name, deps = parse_test_line(line, number)
            repo[name] = deps
    return repo


def make_provider(cfg):
    """Возвращает корневой узел и функцию получения зависимостей."""
    if cfg.test_mode:
        repo = load_test_repo(cfg.repo)
        if cfg.package not in repo:
            raise DepError(f"пакет {cfg.package} не найден в {cfg.repo}")
        return cfg.package, lambda node: repo.get(node, [])
    root = f"{cfg.package}:{cfg.version}"
    return root, lambda node: direct_dependencies(cfg.repo, node)


class GraphBuilder:
    """Строит граф зависимостей, обходя его в ширину (BFS с рекурсией)."""

    def __init__(self, get_deps, max_depth):
        """Принимает функцию получения зависимостей и предел глубины."""
        self.get_deps = get_deps
        self.max_depth = max_depth
        self.graph = {}
        self.seen = set()
        self.errors = {}

    def build(self, root):
        """Возвращает граф {узел: [зависимости]} от корня root."""
        self.seen.add(root)
        self._expand([root], 0)
        return self.graph

    def _children(self, node):
        """Зависимости узла без повторов; ошибки запоминаются."""
        try:
            deps = self.get_deps(node)
        except DepError as err:
            self.errors[node] = str(err)
            return []
        return list(dict.fromkeys(deps))

    def _expand(self, level, depth):
        """Обрабатывает один уровень BFS и рекурсивно следующий."""
        if not level:
            return
        following = []
        for node in level:
            self.graph.setdefault(node, [])
            if depth >= self.max_depth:
                continue
            for dep in self._children(node):
                self.graph[node].append(dep)
                if dep not in self.seen:
                    self.seen.add(dep)
                    following.append(dep)
        self._expand(following, depth + 1)


def reachable(graph, start, target):
    """Проверяет, достижим ли узел target из узла start."""
    seen = {start}
    stack = [start]
    while stack:
        node = stack.pop()
        if node == target:
            return True
        for dep in graph.get(node, []):
            if dep not in seen:
                seen.add(dep)
                stack.append(dep)
    return False


def cyclic_edges(graph):
    """Возвращает ребра 'A -> B', лежащие на циклах графа."""
    return [
        f"{node} -> {dep}"
        for node, deps in graph.items()
        for dep in deps
        if reachable(graph, dep, node)
    ]


def build_graph(cfg):
    """Строит граф; ошибки не корневых узлов выводятся как предупреждения."""
    root, get_deps = make_provider(cfg)
    builder = GraphBuilder(get_deps, cfg.max_depth)
    graph = builder.build(root)
    if root in builder.errors:
        raise DepError(builder.errors[root])
    for node, message in builder.errors.items():
        print(f"Предупреждение: {node}: {message}", file=sys.stderr)
    return root, graph


def print_graph(root, graph):
    """Выводит граф зависимостей и найденные циклы в рамке."""
    header = f"=== Граф зависимостей (BFS) для '{root}' ==="
    print(header)
    for node, deps in graph.items():
        print(f"  {node} -> {', '.join(deps) if deps else '(нет)'}")
    cycles = cyclic_edges(graph)
    if cycles:
        print("\nОбнаружены циклические зависимости:")
        for edge in cycles:
            print(f"  [!] {edge}")
    print("=" * len(header))


def main(argv=None):
    """Запускает приложение и возвращает код завершения."""
    try:
        cfg = parse_args(argv)
        root, graph = build_graph(cfg)
    except (ConfigError, DepError) as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return EXIT_ERROR
    print_graph(root, graph)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())

