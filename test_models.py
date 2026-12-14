import unittest

from models import Posylka, Otdel, skolko_dney, rasst


class TestSkolkoDney(unittest.TestCase):
    def test_exact_division(self):
        self.assertEqual(skolko_dney(450, 450), 1)
        self.assertEqual(skolko_dney(900, 450), 2)

    def test_rounds_up(self):
        self.assertEqual(skolko_dney(500, 450), 2)
        self.assertEqual(skolko_dney(100, 450), 1)
        self.assertEqual(skolko_dney(1, 450), 1)

    def test_zero_distance(self):
        self.assertEqual(skolko_dney(0, 450), 0)

    def test_zero_or_negative_speed(self):
        self.assertEqual(skolko_dney(100, 0), 999999)
        self.assertEqual(skolko_dney(100, -5), 999999)


class TestRasst(unittest.TestCase):
    def test_pythagoras(self):
        self.assertAlmostEqual(rasst(0, 0, 3, 4), 5.0)

    def test_same_point(self):
        self.assertAlmostEqual(rasst(10, 10, 10, 10), 0.0)

    def test_negative_coords(self):
        self.assertAlmostEqual(rasst(-3, -4, 0, 0), 5.0)

    def test_symmetry(self):
        self.assertAlmostEqual(rasst(1, 2, 3, 4), rasst(3, 4, 1, 2))


class TestPosylka(unittest.TestCase):
    def setUp(self):
        self.p = Posylka("T1", "Иванов", "Петров", 2.5, 1, 2)

    def test_default_constructor(self):
        p = Posylka()
        self.assertEqual(p.treker, "")
        self.assertEqual(p.ves, 0.0)
        self.assertEqual(p.iz_otdela, -1)
        self.assertEqual(p.v_otdel, -1)
        self.assertEqual(p.seychas_gde, -1)
        self.assertEqual(p.ostalos_dney, 0)

    def test_constructor_sets_fields(self):
        self.assertEqual(self.p.treker, "T1")
        self.assertEqual(self.p.otpravitel, "Иванов")
        self.assertEqual(self.p.poluchatel, "Петров")
        self.assertEqual(self.p.ves, 2.5)
        self.assertEqual(self.p.iz_otdela, 1)
        self.assertEqual(self.p.v_otdel, 2)
        self.assertEqual(self.p.seychas_gde, 1)
        self.assertEqual(self.p.ostalos_dney, 0)

    def test_dostavlena_false_initially(self):
        self.assertFalse(self.p.dostavlena())

    def test_proshlo_dney_reduces(self):
        self.p.ostalos_dney = 3
        self.p.proshlo_dney(1)
        self.assertEqual(self.p.ostalos_dney, 2)
        self.assertEqual(self.p.seychas_gde, 1)

    def test_proshlo_dney_reaches_destination(self):
        self.p.ostalos_dney = 3
        self.p.proshlo_dney(3)
        self.assertEqual(self.p.ostalos_dney, 0)
        self.assertEqual(self.p.seychas_gde, 2)
        self.assertTrue(self.p.dostavlena())

    def test_proshlo_dney_overshoot(self):
        self.p.ostalos_dney = 3
        self.p.proshlo_dney(10)
        self.assertEqual(self.p.ostalos_dney, 0)
        self.assertEqual(self.p.seychas_gde, 2)

    def test_proshlo_dney_when_not_in_transit(self):
        self.p.proshlo_dney(10)
        self.assertEqual(self.p.ostalos_dney, 0)
        self.assertEqual(self.p.seychas_gde, 1)


class TestOtdel(unittest.TestCase):
    def setUp(self):
        self.o = Otdel(1, 10.0, 20.0, "Центральное")

    def test_default_constructor(self):
        o = Otdel()
        self.assertEqual(o.nomer, -1)
        self.assertEqual(o.x, 0.0)
        self.assertEqual(o.y, 0.0)
        self.assertEqual(o.nazvanie, "")
        self.assertEqual(o.spisok, [])

    def test_constructor_sets_fields(self):
        self.assertEqual(self.o.nomer, 1)
        self.assertEqual(self.o.x, 10.0)
        self.assertEqual(self.o.y, 20.0)
        self.assertEqual(self.o.nazvanie, "Центральное")

    def test_polozhit(self):
        self.o.polozhit(Posylka("T1"))
        self.o.polozhit(Posylka("T2"))
        self.assertEqual(len(self.o.spisok), 2)

    def test_zabrat_existing(self):
        self.o.polozhit(Posylka("T1"))
        self.o.polozhit(Posylka("T2"))
        self.assertTrue(self.o.zabrat("T1"))
        self.assertEqual(len(self.o.spisok), 1)
        self.assertEqual(self.o.spisok[0].treker, "T2")

    def test_zabrat_missing(self):
        self.o.polozhit(Posylka("T1"))
        self.assertFalse(self.o.zabrat("NOPE"))
        self.assertEqual(len(self.o.spisok), 1)

    def test_nayti_existing(self):
        self.o.polozhit(Posylka("T1"))
        found = self.o.nayti("T1")
        self.assertIsNotNone(found)
        self.assertEqual(found.treker, "T1")

    def test_nayti_missing(self):
        self.assertIsNone(self.o.nayti("NOPE"))

    def test_ochistit(self):
        self.o.polozhit(Posylka("T1"))
        self.o.polozhit(Posylka("T2"))
        self.o.ochistit()
        self.assertEqual(self.o.spisok, [])


if __name__ == "__main__":
    unittest.main()
