from dataclasses import dataclass, field
import math


def skolko_dney(km: float, km_den: float) -> int:
    if km_den <= 0.001:
        return 999999
    return math.ceil(km / km_den)


def rasst(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


@dataclass
class Posylka:
    treker: str = ""
    otpravitel: str = ""
    poluchatel: str = ""
    ves: float = 0.0
    iz_otdela: int = -1
    v_otdel: int = -1
    seychas_gde: int = -1
    ostalos_dney: int = 0

    def __post_init__(self) -> None:
        # Если посылка создается впервые (seychas_gde не задан), 
        # она должна лежать в отделении отправителя
        if self.seychas_gde == -1 and self.iz_otdela != -1 and self.ostalos_dney == 0:
            self.seychas_gde = self.iz_otdela

    def proshlo_dney(self, dn: int) -> None:
        if self.ostalos_dney > 0:
            self.ostalos_dney -= dn
            if self.ostalos_dney <= 0:
                self.ostalos_dney = 0
                self.seychas_gde = self.v_otdel

    def dostavlena(self) -> bool:
        return self.seychas_gde == self.v_otdel


@dataclass
class Otdel:
    nomer: int = -1
    x: float = 0.0
    y: float = 0.0
    nazvanie: str = ""
    spisok: list[Posylka] = field(default_factory=list)

    def polozhit(self, p: Posylka) -> None:
        self.spisok.append(p)

    def zabrat(self, tr: str) -> bool:
        for i, p in enumerate(self.spisok):
            if p.treker == tr:
                self.spisok.pop(i)
                return True
        return False

    def nayti(self, tr: str) -> Posylka | None:
        for p in self.spisok:
            if p.treker == tr:
                return p
        return None

    def ochistit(self) -> None:
        self.spisok.clear()