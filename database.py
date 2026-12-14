import json
import logging
import os
import tempfile
import threading

from models import Posylka, Otdel, rasst, skolko_dney

log = logging.getLogger("pochta.holder")


class Holder:
    def __init__(self) -> None:
        self.otdeli: list[Otdel] = []
        self.vse_posylki: list[Posylka] = []
        self.speed: float = 450.0
        self._lock = threading.RLock()

    def get_speed(self) -> float:
        with self._lock:
            return self.speed

    def set_speed(self, value: float) -> None:
        with self._lock:
            self.speed = value

    def proverit_dublikat_otdela(self, id_: int) -> bool:
        with self._lock:
            if any(o.nomer == id_ for o in self.otdeli):
                log.warning("Отделение с ID %s уже существует", id_)
                return True
            return False

    def proverit_suschestvuet_otdel(self, id_: int) -> bool:
        with self._lock:
            if any(o.nomer == id_ for o in self.otdeli):
                return True
            log.warning("Отделение с ID %s не найдено", id_)
            return False

    def dobavit_otdel(self, o: Otdel) -> None:
        with self._lock:
            self.otdeli.append(o)

    def nayti_otdel(self, id_: int) -> Otdel | None:
        with self._lock:
            for o in self.otdeli:
                if o.nomer == id_:
                    return o
            return None

    def udalit_otdel(self, id_: int) -> bool:
        with self._lock:
            for i, o in enumerate(self.otdeli):
                if o.nomer != id_:
                    continue

                log.info("=== УДАЛЕНИЕ ОТДЕЛЕНИЯ %s ===", id_)

                # Посылки, которые физически лежат в удаляемом отделении
                for p in list(o.spisok):
                    if p.iz_otdela == id_:
                        p.seychas_gde = -1
                        p.ostalos_dney = 0
                        log.warning(
                            "Посылка %s утеряна из-за удаления отделения отправителя",
                            p.treker,
                        )
                    else:
                        from_ = self.nayti_otdel(p.iz_otdela)
                        if from_:
                            p.seychas_gde = p.iz_otdela
                            p.ostalos_dney = 0
                            from_.polozhit(p)
                            log.info(
                                "Посылка %s возвращена отправителю (лежала в отделении)",
                                p.treker,
                            )

                # Посылки, которые ехали в удаляемое отделение
                for p in self.vse_posylki:
                    if p.v_otdel == id_ and p.seychas_gde != id_ and p.ostalos_dney > 0:
                        if p.iz_otdela == id_:
                            p.seychas_gde = -1
                            p.ostalos_dney = 0
                            log.warning(
                                "Посылка %s утеряна (была в пути)", p.treker
                            )
                        else:
                            from_ = self.nayti_otdel(p.iz_otdela)
                            if from_:
                                p.seychas_gde = p.iz_otdela
                                p.ostalos_dney = 0
                                from_.polozhit(p)
                                log.info(
                                    "Посылка %s возвращена отправителю (была в пути)",
                                    p.treker,
                                )

                self.otdeli.pop(i)
                log.info("Отделение удалено")
                return True

            log.warning("Попытка удалить несуществующее отделение ID=%s", id_)
            return False

    def rasstoyanie(self, a: int, b: int) -> float:
        with self._lock:
            o1 = self.nayti_otdel(a)
            o2 = self.nayti_otdel(b)
            if o1 is None or o2 is None:
                return 0.0
            return rasst(o1.x, o1.y, o2.x, o2.y)

    def dobavit_posylku(self, p: Posylka) -> None:
        with self._lock:
            self.vse_posylki.append(p)
            start = self.nayti_otdel(p.iz_otdela)
            if start:
                start.polozhit(p)

    def nayti_posylku(self, tr: str) -> Posylka | None:
        with self._lock:
            for p in self.vse_posylki:
                if p.treker == tr:
                    return p
            return None

    def vydat(self, tr: str, fio: str) -> bool:
        with self._lock:
            for i, p in enumerate(self.vse_posylki):
                if p.treker != tr:
                    continue

                if not p.dostavlena():
                    log.warning("Посылка %s ещё не доставлена в отделение", tr)
                    return False
                if p.poluchatel != fio:
                    log.warning("ФИО получателя не совпадает для посылки %s", tr)
                    return False

                final = self.nayti_otdel(p.seychas_gde)
                if not final:
                    log.warning("Отделение %s не найдено", p.seychas_gde)
                    return False
                if not final.zabrat(tr):
                    log.warning("Посылки %s нет в отделении %s", tr, p.seychas_gde)
                    return False

                self.vse_posylki.pop(i)
                log.info("Посылка %s успешно выдана", tr)
                return True

            log.warning("Посылка %s не найдена для выдачи", tr)
            return False

    def proknut_vremya(self, dney: int) -> None:
        with self._lock:
            self._peresmotret_posylki(dney, self.speed)

    def _peresmotret_posylki(self, dney: int, sk: float) -> None:
        for p in self.vse_posylki:
            if p.dostavlena():
                continue

            if p.ostalos_dney > 0:
                p.proshlo_dney(dney)
            else:
                dist = self.rasstoyanie(p.seychas_gde, p.v_otdel)
                need = skolko_dney(dist, sk)
                if need == 0 and dist > 0:
                    need = 1
                p.ostalos_dney = need
                p.proshlo_dney(dney)

        for o in self.otdeli:
            o.ochistit()

        for p in self.vse_posylki:
            if p.ostalos_dney > 0 and p.seychas_gde != p.v_otdel:
                continue
            o = self.nayti_otdel(p.seychas_gde)
            if o:
                o.polozhit(p)

    def chto_edet_v_otdel(self, id_: int) -> list[tuple[str, int]]:
        with self._lock:
            result = []
            for p in self.vse_posylki:
                if p.v_otdel == id_ and p.seychas_gde != id_ and p.ostalos_dney > 0:
                    result.append((p.treker, p.ostalos_dney))
            return result

    def sohranit(self, offices_file: str, parcels_file: str) -> bool:
        with self._lock:
            os.makedirs(os.path.dirname(offices_file) or ".", exist_ok=True)

            offices = [
                {"id": o.nomer, "x": o.x, "y": o.y, "name": o.nazvanie}
                for o in self.otdeli
            ]
            parcels = [
                {
                    "treker": p.treker,
                    "otpravitel": p.otpravitel,
                    "poluchatel": p.poluchatel,
                    "ves": p.ves,
                    "iz_otdela": p.iz_otdela,
                    "v_otdel": p.v_otdel,
                    "seychas_gde": p.seychas_gde,
                    "ostalos_dney": p.ostalos_dney,
                }
                for p in self.vse_posylki
            ]
            config = {"speed": self.speed}

            def atomic_dump(data, filename: str) -> None:
                dir_name = os.path.dirname(filename) or "."
                os.makedirs(dir_name, exist_ok=True)
                fd, temp_path = tempfile.mkstemp(dir=dir_name)
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)
                    os.replace(temp_path, filename)
                except Exception:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                    raise

            try:
                atomic_dump(offices, offices_file)
                atomic_dump(parcels, parcels_file)
                atomic_dump(config, "data/config.json")
            except OSError as e:
                log.error("Ошибка сохранения: %s", e)
                return False

            log.info("Данные сохранены на диск")
            return True

    def zagruzit(self, offices_file: str, parcels_file: str) -> bool:
        with self._lock:
            self.otdeli.clear()
            self.vse_posylki.clear()

            # Загрузка скорости
            if os.path.exists("data/config.json"):
                try:
                    with open("data/config.json", "r", encoding="utf-8") as f:
                        config = json.load(f)
                        self.speed = float(config.get("speed", 450.0))
                except (OSError, json.JSONDecodeError, ValueError) as e:
                    log.error("Ошибка загрузки конфига: %s", e)

            if not os.path.exists(offices_file):
                log.info("Файл %s не найден. Начинаем с пустой базы.", offices_file)
            else:
                try:
                    with open(offices_file, "r", encoding="utf-8") as f:
                        for item in json.load(f):
                            self.otdeli.append(
                                Otdel(item["id"], item["x"], item["y"], item["name"])
                            )
                except (OSError, json.JSONDecodeError) as e:
                    log.error("Ошибка загрузки отделений: %s", e)
                log.info("Загружено отделений: %s", len(self.otdeli))

            if os.path.exists(parcels_file):
                try:
                    with open(parcels_file, "r", encoding="utf-8") as f:
                        for item in json.load(f):
                            p = Posylka(
                                treker=item["treker"],
                                otpravitel=item["otpravitel"],
                                poluchatel=item["poluchatel"],
                                ves=item["ves"],
                                iz_otdela=item["iz_otdela"],
                                v_otdel=item["v_otdel"],
                                seychas_gde=item["seychas_gde"],
                                ostalos_dney=item["ostalos_dney"],
                            )
                            self.vse_posylki.append(p)

                            if p.ostalos_dney == 0 or p.seychas_gde == p.v_otdel:
                                o = self.nayti_otdel(p.seychas_gde)
                                if o:
                                    o.polozhit(p)
                except (OSError, json.JSONDecodeError) as e:
                    log.error("Ошибка загрузки посылок: %s", e)
                log.info("Загружено посылок: %s", len(self.vse_posylki))

            return True