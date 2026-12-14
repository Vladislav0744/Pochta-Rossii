import socket

from protocol import send_message, recv_message

HOST = "127.0.0.1"
PORT = 5555


def pokazat_menu() -> None:
    print("\n========================================")
    print("         ПОЧТА РОССИИ (клиент)")
    print("========================================")
    print("1. Добавить отделение")
    print("2. Удалить отделение")
    print("3. Информация об отделении")
    print("4. Добавить посылку")
    print("5. Найти посылку по треку")
    print("6. Выдать посылку")
    print("7. Проматать время (дни)")
    print("8. Изменить скорость доставки на сервере")
    print("0. Выход")
    print("> ", end="")


def vvod_int(prompt: str) -> int | None:
    try:
        return int(input(prompt))
    except ValueError:
        print("Ошибка: введите число")
        return None


def vvod_float(prompt: str) -> float | None:
    try:
        return float(input(prompt))
    except ValueError:
        print("Ошибка: введите число")
        return None


def zaprosit_skorost(sock) -> float:
    send_message(sock, {"cmd": "get_speed"})
    resp = recv_message(sock)
    if not resp or not resp.get("ok"):
        print("Не удалось получить скорость с сервера")
        return 0.0
    return float(resp["speed"])


def prokrutka(sock) -> None:
    speed = zaprosit_skorost(sock)
    if speed <= 0:
        return
    print(f"Скорость доставки на сервере: {speed} км/день")

    dni = vvod_int("На сколько дней проматываем время? ")
    if dni is None or dni <= 0:
        print("Введите положительное число")
        return

    send_message(sock, {"cmd": "advance_time", "dni": dni})
    resp = recv_message(sock)
    _print_response(resp)


def izmenit_skorost(sock) -> None:
    current = zaprosit_skorost(sock)
    if current > 0:
        print(f"Текущая скорость на сервере: {current} км/день")

    speed = vvod_float("Новая скорость (км/день): ")
    if speed is None or speed <= 0:
        print("Скорость должна быть > 0")
        return

    send_message(sock, {"cmd": "set_speed", "speed": speed})
    resp = recv_message(sock)
    _print_response(resp)


def main() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((HOST, PORT))
    except ConnectionRefusedError:
        print("Не удалось подключиться к серверу. Убедитесь, что он запущен.")
        return

    while True:
        pokazat_menu()
        try:
            vibor = int(input())
        except ValueError:
            print("Ошибка: введите число")
            continue

        if vibor == 0:
            try:
                send_message(sock, {"cmd": "save"})
                resp = recv_message(sock)
                if resp:
                    print(resp.get("message", ""))
            except Exception as e:
                print(f"Ошибка при сохранении: {e}")
            print("До встречи!")
            break

        try:
            req: dict | None = None

            if vibor == 1:
                id_ = vvod_int("ID отделения: ")
                if id_ is None:
                    continue
                x = vvod_float("Координата X: ")
                if x is None:
                    continue
                y = vvod_float("Координата Y: ")
                if y is None:
                    continue
                name = input("Название отделения: ").strip()
                req = {"cmd": "add_office", "id": id_, "x": x, "y": y, "name": name}

            elif vibor == 2:
                id_ = vvod_int("ID отделения: ")
                if id_ is None:
                    continue
                req = {"cmd": "delete_office", "id": id_}

            elif vibor == 3:
                id_ = vvod_int("ID отделения: ")
                if id_ is None:
                    continue
                req = {"cmd": "get_office", "id": id_}

            elif vibor == 4:
                treker = input("Трек-номер: ").strip()
                otpravitel = input("Отправитель (ФИО): ").strip()
                poluchatel = input("Получатель (ФИО): ").strip()
                ves = vvod_float("Вес (кг): ")
                if ves is None:
                    continue
                otkuda = vvod_int("ID отделения отправителя: ")
                if otkuda is None:
                    continue
                kuda = vvod_int("ID отделения получателя: ")
                if kuda is None:
                    continue
                req = {
                    "cmd": "add_parcel",
                    "treker": treker, "otpravitel": otpravitel, "poluchatel": poluchatel,
                    "ves": ves, "otkuda": otkuda, "kuda": kuda,
                }

            elif vibor == 5:
                treker = input("Введите трек-номер: ").strip()
                req = {"cmd": "find_parcel", "treker": treker}

            elif vibor == 6:
                treker = input("Трек-номер: ").strip()
                fio = input("ФИО получателя: ").strip()
                req = {"cmd": "give_parcel", "treker": treker, "fio": fio}

            elif vibor == 7:
                prokrutka(sock)
                continue

            elif vibor == 8:
                izmenit_skorost(sock)
                continue

            else:
                print("Нет такого пункта меню")
                continue

            send_message(sock, req)
            resp = recv_message(sock)
            if resp is None:
                print("\nСервер разорвал соединение. Завершение работы.")
                break
            _print_response(resp)

        except Exception as e:
            print(f"\nОшибка сети: {e}. Завершение работы.")
            break

    sock.close()


def _print_response(resp: dict) -> None:
    if not resp:
        print("Пустой ответ от сервера")
        return
    if resp.get("ok") is False:
        print(resp.get("error", "Ошибка"))
        return
    if "office" in resp:
        o = resp["office"]
        print("\n========================================")
        print(f"Отделение: {o['name']}")
        print(f"ID: {o['id']}")
        print(f"Координаты: ({o['x']}; {o['y']})")
        print("========================================")
        if not o["parcels"]:
            print("\nПосылок внутри нет")
        else:
            print("\n=== ПОСЫЛКИ ВНУТРИ ===")
            for p in o["parcels"]:
                print(f"   Трек: {p['treker']} | Получатель: {p['poluchatel']} | Вес: {p['ves']} кг")
        edut = resp.get("in_transit", [])
        print("\n=== ПОСЫЛКИ В ПУТИ ===")
        if not edut:
            print("   нет посылок в пути")
        else:
            for tr, dney in edut:
                print(f"   Трек: {tr} | Будет через: {dney} дн.")
        return
    if "parcel" in resp:
        p = resp["parcel"]
        print("\n========================================")
        print(f"Трек-номер: {p['treker']}")
        print(f"Отправитель: {p['otpravitel']}")
        print(f"Получатель: {p['poluchatel']}")
        print(f"Вес: {p['ves']} кг")
        print(f"Откуда: отделение {p['iz_otdela']}")
        print(f"Куда: отделение {p['v_otdel']}")
        print("----------------------------------------")
        if p["dostavlena"]:
            print("СТАТУС: ДОСТАВЛЕНА")
            print(f"Находится в отделении {p['seychas_gde']}")
        elif p["ostalos_dney"] > 0:
            print("СТАТУС: В ПУТИ")
            print(f"ОСТАЛОСЬ ДНЕЙ: {p['ostalos_dney']}")
            print(f"Сейчас находится между отделениями {p['seychas_gde']} и {p['v_otdel']}")
        else:
            print("СТАТУС: ОЖИДАЕТ ОТПРАВКИ")
            print(f"Находится в отделении {p['seychas_gde']}")
        print("========================================")
        return
    print(resp.get("message", "OK"))


if __name__ == "__main__":
    main()