"""Фокус-сессия: помодоро-таймер со статистикой по дням."""
import time


def register(api):
    cfg = api.cfg
    cfg.setdefault("days", {})
    st = {"handle": None, "until": 0.0, "minutes": 0}

    def today():
        return time.strftime("%Y-%m-%d")

    def finish():
        mins = st["minutes"]
        st["handle"], st["until"] = None, 0.0
        cfg["days"][today()] = cfg["days"].get(today(), 0) + mins
        for d in sorted(cfg["days"])[:-60]:          # храним только последние 60 дней
            cfg["days"].pop(d, None)
        api.save()
        msg = f"Фокус-сессия на {mins} минут закончилась. Отдохни пять минут."
        api.notify(msg)
        api.say(msg)
        api.tg("🎯 " + msg)

    def start(m, raw):
        if st["handle"]:
            left = max(1, int((st["until"] - time.time()) / 60))
            return f"Фокус уже идёт, осталось около {left} минут. Скажи «стоп фокус», чтобы отменить."
        mins = int(m.group("n") or 25)
        if not 1 <= mins <= 180:
            return "Фокус можно поставить от 1 до 180 минут."
        st["minutes"], st["until"] = mins, time.time() + mins * 60
        st["handle"] = api.after(mins * 60, finish)
        return f"Фокус на {mins} минут пошёл. Отвлекаться нельзя!"

    def stop(m, raw):
        if not st["handle"]:
            return "Сейчас фокус не идёт."
        st["handle"].cancel()
        st["handle"], st["until"] = None, 0.0
        return "Фокус отменён. Время не засчитано."

    def stats(m, raw):
        days = cfg["days"]
        week_from = time.strftime("%Y-%m-%d", time.localtime(time.time() - 6 * 86400))
        week = sum(v for d, v in days.items() if d >= week_from)
        return f"Сегодня в фокусе {days.get(today(), 0)} минут, за неделю {week} минут."

    api.command(r"^(?:фокус|помодоро)(?:\s+на)?(?:\s+(?P<n>\d{1,3}))?(?:\s*мин\w*)?$", start)
    api.command(r"^(?:стоп|отмени|останови)\s+(?:фокус|помодоро)$", stop)
    api.command(r"^сколько\s+я\s+(?:сфокусировал\w+|работал\w*)|^статистика\s+фокус\w*$", stats)
    api.button("🎯 Фокус 25", "фокус 25")
    api.button("📊 Мой фокус", "сколько я сфокусировался")
