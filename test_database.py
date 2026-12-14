import os
import tempfile
import unittest

from database import Holder
from models import Otdel, Posylka


class TestHolderOffices(unittest.TestCase):
    def setUp(self):
        self.h = Holder()
        self.h.dobavit_otdel(Otdel(1, 0.0, 0.0, "Центр"))
        self.h.dobavit_otdel(Otdel(2, 3.0, 4.0, "Север"))

    def test_dobavit_otdel(self):
        self.assertEqual(len(self.h.otdeli), 2)
        self.assertIsNotNone(self.h.nayti_otdel(1))
        self.assertIsNotNone(self.h.nayti_otdel(2))

    def test_proverit_dublikat(self):
        self.assertTrue(self.h.proverit_dublikat_otdela(1))
        self.assertFalse(self.h.proverit_dublikat_otdela(99))

    def test_proverit_suschestvuet(self):
        self.assertTrue(self.h.proverit_suschestvuet_otdel(1))
        self.assertFalse(self.h.proverit_suschestvuet_otdel(99))

    def test_rasstoyanie(self):
        self.assertAlmostEqual(self.h.rasstoyanie(1, 2), 5.0)
        self.assertEqual(self.h.rasstoyanie(1, 99), 0.0)

    def test_udalit_otdel(self):
        self.assertTrue(self.h.udalit_otdel(1))
        self.assertIsNone(self.h.nayti_otdel(1))
        self.assertFalse(self.h.udalit_otdel(1))


class TestHolderParcels(unittest.TestCase):
    def setUp(self):
        self.h = Holder()
        self.h.dobavit_otdel(Otdel(1, 0.0, 0.0, "Центр"))
        self.h.dobavit_otdel(Otdel(2, 3.0, 4.0, "Север"))
        self.p = Posylka("T1", "Иванов", "Петров", 2.0, 1, 2)
        self.h.dobavit_posylku(self.p)

    def test_dobavit_posylku(self):
        self.assertIsNotNone(self.h.nayti_posylku("T1"))
        self.assertEqual(len(self.h.nayti_otdel(1).spisok), 1)

    def test_proknut_vremya_dostavka(self):
        # расстояние 5, скорость 450 -> 1 день
        self.h.proknut_vremya(1)
        self.assertTrue(self.p.dostavlena())
        self.assertEqual(self.p.ostalos_dney, 0)
        self.assertEqual(self.p.seychas_gde, 2)
        self.assertEqual(len(self.h.nayti_otdel(2).spisok), 1)

    def test_vydat_uspeshno(self):
        self.h.proknut_vremya(1)
        self.assertTrue(self.h.vydat("T1", "Петров"))
        self.assertIsNone(self.h.nayti_posylku("T1"))

    def test_vydat_ne_dostavlena(self):
        self.assertFalse(self.h.vydat("T1", "Петров"))

    def test_vydat_ne_to_fio(self):
        self.h.proknut_vremya(1)
        self.assertFalse(self.h.vydat("T1", "Сидоров"))

    def test_vydat_net_posylki(self):
        self.assertFalse(self.h.vydat("NOPE", "Петров"))

    def test_chto_edet_v_otdel(self):
        # Искусственно ставим посылку "в пути"
        self.p.ostalos_dney = 2
        self.p.seychas_gde = 1
        self.assertEqual(self.h.chto_edet_v_otdel(2), [("T1", 2)])


class TestHolderDeleteOfficeWithParcels(unittest.TestCase):
    def setUp(self):
        self.h = Holder()
        self.h.dobavit_otdel(Otdel(1, 0.0, 0.0, "Центр"))
        self.h.dobavit_otdel(Otdel(2, 3.0, 4.0, "Север"))
        self.h.dobavit_otdel(Otdel(3, 10.0, 10.0, "Юг"))

    def test_udalit_otdel_poluchatelya(self):
        p = Posylka("T1", "A", "B", 1.0, 1, 2)
        self.h.dobavit_posylku(p)
        self.h.proknut_vremya(1)  # доставили в отделение 2

        self.h.udalit_otdel(2)

        # Посылка должна вернуться в отделение 1
        self.assertEqual(p.seychas_gde, 1)
        self.assertEqual(p.ostalos_dney, 0)
        self.assertEqual(len(self.h.nayti_otdel(1).spisok), 1)

    def test_udalit_otdel_otpravitelya(self):
        p = Posylka("T1", "A", "B", 1.0, 1, 2)
        self.h.dobavit_posylku(p)

        self.h.udalit_otdel(1)  # удаляем отправителя

        # Посылка должна стать "утерянной"
        self.assertEqual(p.seychas_gde, -1)
        self.assertEqual(p.ostalos_dney, 0)

    def test_udalit_otdel_v_puti(self):
        p = Posylka("T1", "A", "B", 1.0, 1, 2)
        self.h.dobavit_posylku(p)
        p.seychas_gde = 1
        p.ostalos_dney = 5

        self.h.udalit_otdel(2)  # удаляем получателя

        self.assertEqual(p.seychas_gde, 1)
        self.assertEqual(p.ostalos_dney, 0)


class TestHolderSaveLoad(unittest.TestCase):
    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            offices_file = os.path.join(tmp, "offices.json")
            parcels_file = os.path.join(tmp, "parcels.json")

            h1 = Holder()
            h1.dobavit_otdel(Otdel(1, 0.0, 0.0, "Центр"))
            h1.dobavit_otdel(Otdel(2, 3.0, 4.0, "Север"))
            p = Posylka("T1", "A", "B", 1.5, 1, 2)
            h1.dobavit_posylku(p)

            self.assertTrue(h1.sohranit(offices_file, parcels_file))
            self.assertTrue(os.path.exists(offices_file))
            self.assertTrue(os.path.exists(parcels_file))

            h2 = Holder()
            self.assertTrue(h2.zagruzit(offices_file, parcels_file))
            self.assertEqual(len(h2.otdeli), 2)
            self.assertEqual(len(h2.vse_posylki), 1)
            self.assertEqual(h2.nayti_posylku("T1").ves, 1.5)


if __name__ == "__main__":
    unittest.main()