import os
import socket
import threading

from database import Holder
from models import Posylka, Otdel
from protocol import send_message, recv_message
from logging_setup import setup_logger

HOST = "127.0.0.1"
PORT = 5555
OFFICES_FILE = "data/offices.json"
PARCELS_FILE = "data/parcels.json"

log = setup_logger("pochta.server")

holder: Holder
dispatch_lock = threading.RLock()


def handle_client(conn: socket.socket, addr) -> None:
    log.info("Подключён клиент %s", addr)
    try:
        while True:
            msg = recv_message(conn)
            if msg is None:
                break
            log.info("Запрос от %s: %s", addr, msg)
            with dispatch_lock:
                response = dispatch(msg)
            log.info("Ответ для %s: %s", addr, response)
            send_message(conn, response)
    except Exception as e:
        log.exception("Ошибка обработки клиента: %s", e)
    finally:
        conn.close()
        log.info("Отключён клиент %s", addr)


def dispatch(msg: dict) -> dict:
    try:
        cmd = msg.get("cmd")

        if cmd == "add_office":
            return _add_office(msg)
        if cmd == "delete_office":
            return _delete_office(msg)
        if cmd == "get_office":
            return _get_office(msg)
        if cmd == "add_parcel":
            return _add_parcel(msg)
        if cmd == "find_parcel":
            return _find_parcel(msg)
        if cmd == "give_parcel":
            return _give_parcel(msg)
        if cmd == "advance_time":
            return _advance_time(msg)
        if cmd == "get_speed":
            return {"ok": True, "speed": holder.get_speed()}
        if cmd == "set_speed":
            return _set_speed(msg)
        if cmd == "save":
            holder.sohranit(OFFICES_FILE, PARCELS_FILE)
            log.info("Данные сохранены на диск")
            return {"ok": True, "message": "Данные сохранены"}

        log.warning("Неизвестная команда: %s", cmd)
        return {"ok": False, "error": "Неизвестная команда"}

    except KeyError as e:
        log.error("Отсутствует обязательное поле в запросе: %s", e)
        return {"ok": False, "error": f"Некорректный запрос: отсутствует поле {e}"}
    except (ValueError, TypeError) as e:
        log.error("Ошибка типов данных: %s", e)
        return {"ok": False, "error": "Некорректный формат данных"}


def _add_office(msg: dict) -> dict:
    id_ = msg["id"]
    if holder.proverit_dublikat_otdela(id_):
        log.warning("Попытка добавить дубликат отделения ID=%s", id_)
        return {"ok": False, "error": f"Отделение {id_} уже существует"}

    holder.dobavit_otdel(Otdel(id_, msg["x"], msg["y"], msg["name"]))
    log.info(
        "Добавлено отделение ID=%s, имя=%r, координаты=(%s, %s)",
        id_, msg["name"], msg["x"], msg["y"],
    )
    return {"ok": True, "message": "Отделение добавлено"}


def _delete_office(msg: dict) -> dict:
    id_ = msg["id"]
    if holder.udalit_otdel(id_):
        log.info("Удалено отделение ID=%s", id_)
        return {"ok": True, "message": "Отделение удалено"}
    log.warning("Попытка удалить несуществующее отделение ID=%s", id_)
    return {"ok": False, "error": "Отделение не найдено"}


def _get_office(msg: dict) -> dict:
    id_ = msg["id"]
    o = holder.nayti_otdel(id_)
    if not o:
        log.warning("Запрошено несуществующее отделение ID=%s", id_)
        return {"ok": False, "error": "Отделение не найдено"}
    log.info("Запрошено отделение ID=%s, посылок внутри=%s", id_, len(o.spisok))
    return {
        "ok": True,
        "office": {
            "id": o.nomer,
            "x": o.x,
            "y": o.y,
            "name": o.nazvanie,
            "parcels": [
                {"treker": p.treker, "poluchatel": p.poluchatel, "ves": p.ves}
                for p in o.spisok
            ],
        },
        "in_transit": holder.chto_edet_v_otdel(id_),
    }


def _add_parcel(msg: dict) -> dict:
    if holder.nayti_posylku(msg["treker"]):
        log.warning("Попытка добавить дубликат посылки %s", msg["treker"])
        return {"ok": False, "error": "Посылка с таким трек-номером уже существует"}
    if not holder.proverit_suschestvuet_otdel(msg["otkuda"]):
        log.warning("Не найдено отделение отправителя %s", msg["otkuda"])
        return {"ok": False, "error": "Отделение отправителя не найдено"}
    if not holder.proverit_suschestvuet_otdel(msg["kuda"]):
        log.warning("Не найдено отделение получателя %s", msg["kuda"])
        return {"ok": False, "error": "Отделение получателя не найдено"}
    if msg["otkuda"] == msg["kuda"]:
        log.warning("Отделения отправителя и получателя совпадают: %s", msg["otkuda"])
        return {"ok": False, "error": "Отделения не должны совпадать"}

    p = Posylka(
        msg["treker"], msg["otpravitel"], msg["poluchatel"],
        msg["ves"], msg["otkuda"], msg["kuda"],
    )
    holder.dobavit_posylku(p)
    log.info(
        "Добавлена посылка %s: %s -> %s, вес=%s",
        msg["treker"], msg["otkuda"], msg["kuda"], msg["ves"],
    )
    return {"ok": True, "message": "Посылка добавлена"}


def _find_parcel(msg: dict) -> dict:
    p = holder.nayti_posylku(msg["treker"])
    if not p:
        log.warning("Посылка не найдена: %s", msg["treker"])
        return {"ok": False, "error": "Посылка не найдена"}
    log.info("Найдена посылка %s (статус: gde=%s, dney=%s)",
             p.treker, p.seychas_gde, p.ostalos_dney)
    return {
        "ok": True,
        "parcel": {
            "treker": p.treker,
            "otpravitel": p.otpravitel,
            "poluchatel": p.poluchatel,
            "ves": p.ves,
            "iz_otdela": p.iz_otdela,
            "v_otdel": p.v_otdel,
            "seychas_gde": p.seychas_gde,
            "ostalos_dney": p.ostalos_dney,
            "dostavlena": p.dostavlena(),
        },
    }


def _give_parcel(msg: dict) -> dict:
    if holder.vydat(msg["treker"], msg["fio"]):
        log.info("Посылка %s выдана получателю %r", msg["treker"], msg["fio"])
        return {"ok": True, "message": "Посылка выдана"}
    log.warning("Отказ в выдаче посылки %s (ФИО=%r)", msg["treker"], msg["fio"])
    return {"ok": False, "error": "Ошибка выдачи"}


def _advance_time(msg: dict) -> dict:
    dni = msg["dni"]
    if dni <= 0:
        log.warning("Некорректное число дней: %s", dni)
        return {"ok": False, "error": "Введите положительное число"}
    speed = holder.get_speed()
    holder.proknut_vremya(dni)
    log.info("Перемотка времени: +%s дней (скорость %s км/день)", dni, speed)
    return {
        "ok": True,
        "message": f"Прошло {dni} дней (скорость {speed} км/день)",
        "speed": speed,
    }


def _set_speed(msg: dict) -> dict:
    value = msg.get("speed")
    if not isinstance(value, (int, float)) or value <= 0:
        log.warning("Некорректная скорость: %r", value)
        return {"ok": False, "error": "Скорость должна быть > 0"}
    holder.set_speed(float(value))
    log.info("Скорость изменена: %s км/день", value)
    return {
        "ok": True,
        "message": f"Скорость установлена: {value} км/день",
        "speed": value,
    }


def start() -> None:
    os.makedirs("data", exist_ok=True)

    global holder
    holder = Holder()
    holder.zagruzit(OFFICES_FILE, PARCELS_FILE)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)
    log.info("Сервер запущен на %s:%s, скорость=%s", HOST, PORT, holder.get_speed())
    print(f"Сервер запущен на {HOST}:{PORT} (скорость {holder.get_speed()} км/день)")

    try:
        while True:
            conn, addr = server.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        log.info("Остановка сервера")
    finally:
        server.close()


if __name__ == "__main__":
    start()