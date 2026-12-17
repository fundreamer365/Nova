НАБОР ПЛАГИНОВ ДЛЯ НОВЫ

repo/                    сюда всё, что можно публиковать: положи в корень репозитория Новы (в GitHub)
  PLUGINS.md             руководство для разработчиков (на него ведёт кнопка в настройках Новы)
  plugin_tool.py         упаковка и подпись плагинов (секретов не содержит)
  plugins/focus          бесплатный официальный плагин «Фокус-сессия»
  examples/hello         пример для разработчиков (шаблон стороннего плагина)

private-pro-plugins/     Pro-плагины: В GITHUB НЕ ДОБАВЛЯТЬ. Они раздаются только в закрытом посте для подписчиков Boosty
  autopilot              «Автопилот»: сценарии по расписанию
  clipboard-history      «История буфера обмена»

КАК ПОДПИСАТЬ ОФИЦИАЛЬНЫЕ ПЛАГИНЫ (твоим ключом license_private.key, из папки, где он лежит):

  python plugin_tool.py pack repo/plugins/focus --key license_private.key --out dist
  python plugin_tool.py packall private-pro-plugins --key license_private.key --out dist

Появятся файлы dist/nova.focus-1.0.0.novaplugin, nova.autopilot-1.0.0.novaplugin, nova.clipboard-1.0.0.novaplugin.
Бесплатный Фокус выложи в Releases на GitHub, а два Pro-файла прикрепи к закрытому посту на Boosty.
Проверить любой файл: python plugin_tool.py info dist/nova.focus-1.0.0.novaplugin

В .gitignore добавь: private-pro-plugins/  dist/  *.key
