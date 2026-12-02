"""Тесты получения зависимостей из POM."""
import unittest
from unittest import mock

import main
from main import DepError

POM = b"""<project xmlns="http://maven.apache.org/POM/4.0.0">
  <groupId>org.demo</groupId>
  <artifactId>app</artifactId>
  <version>1.0</version>
  <properties><lib.version>2.5</lib.version></properties>
  <dependencyManagement><dependencies>
    <dependency><groupId>g</groupId><artifactId>managed</artifactId>
      <version>7.0</version></dependency>
  </dependencies></dependencyManagement>
  <dependencies>
    <dependency><groupId>g</groupId><artifactId>lib</artifactId>
      <version>${lib.version}</version></dependency>
    <dependency><groupId>g</groupId><artifactId>managed</artifactId>
    </dependency>
    <dependency><groupId>junit</groupId><artifactId>junit</artifactId>
      <version>4.13</version><scope>test</scope></dependency>
    <dependency><groupId>g</groupId><artifactId>opt</artifactId>
      <version>1</version><optional>true</optional></dependency>
  </dependencies>
</project>"""


class MavenTest(unittest.TestCase):
    """Проверки разбора POM."""

    def test_pom_url(self):
        """URL строится по схеме Maven-репозитория."""
        url = main.pom_url("http://r/", "a.b", "c", "1")
        self.assertEqual(url, "http://r/a/b/c/1/c-1.pom")

    def test_direct_dependencies(self):
        """Свойства и managed-версии подставляются, test пропускается."""
        with mock.patch.object(main, "download", return_value=POM):
            deps = main.direct_dependencies("http://r", "org.demo:app:1.0")
        self.assertEqual(deps, ["g:lib:2.5", "g:managed:7.0"])

    def test_bad_node(self):
        """Неверные координаты вызывают DepError."""
        with self.assertRaises(DepError):
            main.split_node("a:b")

    def test_bad_xml(self):
        """Некорректный XML вызывает DepError."""
        with self.assertRaises(DepError):
            main.parse_pom(b"<project>")


if __name__ == "__main__":
    unittest.main()
