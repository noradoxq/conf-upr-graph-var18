"""Тесты построения графа и тестового репозитория."""
import contextlib
import io
import os
import unittest

import main
from main import DepError, GraphBuilder, cyclic_edges

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def data(name):
    """Путь к файлу тестовых данных."""
    return os.path.join(DATA, name)


def build(name, depth):
    """Строит граф по тестовому файлу от корня A."""
    repo = main.load_test_repo(data(name))
    return GraphBuilder(lambda n: repo.get(n, []), depth).build("A")


class GraphTest(unittest.TestCase):
    """Проверки обхода графа."""

    def test_tree_bfs_order(self):
        """Узлы обходятся по уровням, общий узел D не дублируется."""
        graph = build("test_repo_tree.txt", 5)
        self.assertEqual(list(graph), ["A", "B", "C", "D", "E", "F"])
        self.assertEqual(graph["C"], ["F", "D"])

    def test_depth_limit(self):
        """Глубина 2 обрезает цепочку, узел C остается без потомков."""
        graph = build("test_repo_chain.txt", 2)
        self.assertEqual(graph, {"A": ["B"], "B": ["C"], "C": []})

    def test_depth_zero(self):
        """Глубина 0 дает только корень."""
        self.assertEqual(build("test_repo_chain.txt", 0), {"A": []})

    def test_cycle(self):
        """Цикл не зацикливает обход и находится в графе."""
        graph = build("test_repo_cycle.txt", 10)
        self.assertEqual(graph, {"A": ["B"], "B": ["C"], "C": ["A"]})
        self.assertEqual(len(cyclic_edges(graph)), len(graph))

    def test_no_cycles_in_tree(self):
        """В дереве циклов нет."""
        self.assertEqual(cyclic_edges(build("test_repo_tree.txt", 5)), [])

    def test_errors_collected(self):
        """Ошибка получения зависимостей запоминается."""
        def fail(node):
            """Всегда сообщает об ошибке."""
            raise DepError(node)
        builder = GraphBuilder(fail, 2)
        builder.build("A")
        self.assertIn("A", builder.errors)

    def test_main_output(self):
        """main печатает граф и блок циклов."""
        out = io.StringIO()
        args = ["--package", "A", "--test-mode", "--repo",
                data("test_repo_cycle.txt")]
        with contextlib.redirect_stdout(out):
            code = main.main(args)
        self.assertEqual(code, main.EXIT_OK)
        self.assertIn("[!] C -> A", out.getvalue())


if __name__ == "__main__":
    unittest.main()
