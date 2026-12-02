## depgraph

Инструмент визуализации графа зависимостей Maven-пакетов. Зависимости
получаются разбором POM-файлов из репозитория
https://repo.maven.apache.org/maven2 без менеджеров пакетов и библиотек.

# Этап 1:

## Настройки (опции командной строки)

| Опция | Ключ в выводе | Описание |
|-------|---------------|----------|
| `--package` | `package_name` | имя пакета
| `--repo` | `repo_path` | URL репозитория или файл тестового репозитория |
| `--test-mode` | `mode` | режим тестового репозитория (`test`/`online`) |
| `--version` | `version` | версия пакета |
| `--output` | `output_image_path` | имя файла изображения графа (`.png`) |
| `--ascii-tree` | `ascii_tree` | вывод зависимостей в виде ASCII-дерева |
| `--max-depth` | `max_depth` | максимальная глубина анализа (по умолчанию 3) |

При запуске выводятся все параметры в формате ключ: значение.
Ошибки в параметрах выводятся как `Ошибка: ...` с кодом возврата 1.

## Сборка и тесты

    .\run.bat test

## Использование

Запуск без аргументов выполняет демонстрацию с тестовыми параметрами:

    .\run.bat

Запуск с ошибками:

    .\run.bat
    .\run.bat --package bad --version 1
    .\run.bat --package a:b
    .\run.bat --package a:b --version 1 --repo ftp://x
    .\run.bat --package a:b --version 1 --output g.txt
    .\run.bat --package a:b --version 1 --max-depth -5
    .\run.bat --package a:b --version 1 --max-depth abc
    .\run.bat --package A --test-mode --repo nofile.txt

## Этап 2. Сбор данных

Весь код находится в `src/main.py`. Пакет скачивается как POM по пути
`<repo>/<group/как/путь>/<artifact>/<version>/<artifact>-<version>.pom`,
XML разбирается через `xml.etree`, подставляются `${свойства}`, версии из
`dependencyManagement` и родительских POM. Пропускаются зависимости
со scope `test`, `provided`, `system` и `optional`.

    .\run.bat --package org.apache.httpcomponents:httpclient --version 4.5.14

Пример вывода:

    === Прямые зависимости пакета 'org.apache.httpcomponents:httpclient' (4.5.14) ===
      - org.apache.httpcomponents:httpcore:4.4.16
      - commons-logging:commons-logging:1.2
      - commons-codec:commons-codec:1.11
    ==================================================================================