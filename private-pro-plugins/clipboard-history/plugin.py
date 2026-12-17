"""История буфера обмена (Pro): последние 50 текстов, только в памяти, на диск не пишется."""
from collections import deque


def register(api):
    items = deque(maxlen=50)
    last = {"v": None}

    def poll():
        try:
            t = (api.clipboard_get() or "").strip()
        except Exception:
            return
        if not t or t == last["v"]:
            return
        last["v"] = t
        if len(t) > 2000:
            return
        if t in items:
            items.remove(t)
        items.appendleft(t)

    def short(s, n=60):
        s = " ".join(s.split())
        return s if len(s) <= n else s[:n - 1] + "…"

    def show(m, raw):
        if not items:
            return "История буфера пока пустая. Скопируй что-нибудь."
        return ("Вот последние скопированные тексты.", "\n".join(f"- {i + 1}. {short(t)}" for i, t in enumerate(list(items)[:10])))

    def pick(m, raw):
        i = int(m.group("n")) - 1
        if not 0 <= i < len(items):
            return "Нет такого номера в истории."
        t = list(items)[i]
        last["v"] = t
        api.clipboard_set(t)
        return f"Положила в буфер: {short(t, 40)}"

    def find(m, raw):
        q = m.group("q").strip().lower()
        hits = [t for t in items if q in t.lower()]
        if not hits:
            return "В истории буфера такого нет."
        return (f"Нашла: {len(hits)}.", "\n".join(f"- {short(t)}" for t in hits[:10]))

    def clear(m, raw):
        items.clear()
        return "История буфера очищена."

    api.command(r"^история\s+буфера$|^что\s+я\s+копировал\w*$", show)
    api.command(r"^(?:вставь|верни|положи)\s+из\s+буфера\s+(?P<n>\d{1,2})$", pick)
    api.command(r"^найди\s+в\s+буфере\s+(?P<q>.+)$", find)
    api.command(r"^очисти\s+историю\s+буфера$", clear)
    api.every(2, poll)
    api.button("📋 История буфера", "история буфера")
