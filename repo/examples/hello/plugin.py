"""Пример плагина для Новы. Скопируй эту папку, поменяй manifest.json и пиши свой код."""


def register(api):
    api.cfg.setdefault("count", 0)

    def hello(m, raw):
        api.cfg["count"] += 1
        api.save()
        return f"Привет из плагина! Со мной здоровались {api.cfg['count']} раз."

    # шаблон ищется в тексте команды (строчные буквы, без имени помощника); None означает «это не моё»
    api.command(r"^привет\s+плагин$", hello)
    api.button("👋 Привет, плагин", "привет плагин")
