"""Автопилот (Pro): запуск сценариев по расписанию."""
import time


def register(api):
    cfg = api.cfg
    cfg.setdefault("jobs", [])
    KINDS = {"каждый день": "*", "ежедневно": "*", "по будням": "wd", "по выходным": "we"}
    LABEL = {"*": "каждый день", "wd": "по будням", "we": "по выходным"}

    def applies(kind, wday):
        return kind == "*" or (kind == "wd" and wday < 5) or (kind == "we" and wday >= 5)

    def add(m, raw):
        kind = KINDS.get((m.group("when") or "каждый день").lower(), "*")
        h, mi, name = int(m.group("h")), int(m.group("m")), m.group("name").strip()
        if not (0 <= h < 24 and 0 <= mi < 60):
            return "Время указано неверно."
        if name not in api.macros():
            return f"Сценария «{name}» нет. Сначала создай его: «создай сценарий {name}: открой дискорд, открой хром»."
        if len(cfg["jobs"]) >= 20:
            return "Слишком много заданий, удали ненужные."
        cfg["jobs"].append({"kind": kind, "h": h, "m": mi, "name": name, "last": ""})
        api.save()
        return f"Хорошо: {LABEL[kind]} в {h}:{mi:02d} запускаю сценарий «{name}»."

    def listing(m, raw):
        if not cfg["jobs"]:
            return "Расписание пустое."
        lines = [f"- {i + 1}. {LABEL[j['kind']]} в {j['h']}:{j['m']:02d}: {j['name']}" for i, j in enumerate(cfg["jobs"])]
        return ("Вот расписание.", "\n".join(lines))

    def clear(m, raw):
        n = m.group("n")
        if n:
            i = int(n) - 1
            if not 0 <= i < len(cfg["jobs"]):
                return "Нет такого номера."
            j = cfg["jobs"].pop(i)
            api.save()
            return f"Удалила: {j['name']} в {j['h']}:{j['m']:02d}."
        cfg["jobs"].clear()
        api.save()
        return "Расписание очищено."

    def tick():
        now = time.localtime()
        stamp = time.strftime("%Y-%m-%d %H:%M", now)
        for j in list(cfg["jobs"]):
            if j["h"] == now.tm_hour and j["m"] == now.tm_min and j["last"] != stamp and applies(j["kind"], now.tm_wday):
                j["last"] = stamp
                api.save()
                if j["name"] in api.macros():
                    api.run(j["name"])
                    api.notify(f"Автопилот: сценарий «{j['name']}» запущен.")
                    api.tg(f"🤖 Автопилот запустил сценарий «{j['name']}».")
                else:
                    api.notify(f"Автопилот: сценария «{j['name']}» больше нет.")

    api.command(r"^(?P<when>каждый день|ежедневно|по будням|по выходным)?\s*в\s+(?P<h>\d{1,2})[:.](?P<m>\d{2})\s+(?:запускай|запусти|выполни)\s+(?:сценарий\s+)?(?P<name>.+)$", add)
    api.command(r"^(?:покажи\s+)?расписание$", listing)
    api.command(r"^(?:удали|очисти)\s+расписание(?:\s+(?P<n>\d+))?$", clear)
    api.every(20, tick)
    api.button("📅 Расписание", "расписание")
