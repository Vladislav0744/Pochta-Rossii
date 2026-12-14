import unittest

import server
from database import Holder
from models import Otdel


class TestDispatch(unittest.TestCase):
    def setUp(self):
        # Подменяем глобальный holder у модуля server
        server.holder = Holder()
        server.holder.dobavit_otdel(Otdel(1, 0.0, 0.0, "Центр"))
        server.holder.dobavit_otdel(Otdel(2, 3.0, 4.0, "Север"))

    def test_unknown_command(self):
        resp = server.dispatch({"cmd": "nope"})
        self.assertFalse(resp["ok"])
        self.assertIn("Неизвестная команда", resp["error"])

    def test_add_office_success(self):
        resp = server.dispatch(
            {"cmd": "add_office", "id": 3, "x": 1, "y": 1, "name": "Юг"}
        )
        self.assertTrue(resp["ok"])
        self.assertIsNotNone(server.holder.nayti_otdel(3))

    def test_add_office_duplicate(self):
        resp = server.dispatch(
            {"cmd": "add_office", "id": 1, "x": 1, "y": 1, "name": "Дубль"}
        )
        self.assertFalse(resp["ok"])
        self.assertIn("уже существует", resp["error"])

    def test_add_office_missing_field(self):
        resp = server.dispatch({"cmd": "add_office", "id": 5})
        self.assertFalse(resp["ok"])
        self.assertIn("отсутствует поле", resp["error"])

    def test_delete_office(self):
        resp = server.dispatch({"cmd": "delete_office", "id": 1})
        self.assertTrue(resp["ok"])
        self.assertIsNone(server.holder.nayti_otdel(1))

    def test_delete_office_missing(self):
        resp = server.dispatch({"cmd": "delete_office", "id": 99})
        self.assertFalse(resp["ok"])

    def test_get_office(self):
        resp = server.dispatch({"cmd": "get_office", "id": 1})
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["office"]["id"], 1)
        self.assertEqual(resp["in_transit"], [])

    def test_get_office_missing(self):
        resp = server.dispatch({"cmd": "get_office", "id": 99})
        self.assertFalse(resp["ok"])

    def test_add_parcel_success(self):
        req = {
            "cmd": "add_parcel", "treker": "T1", "otpravitel": "A",
            "poluchatel": "B", "ves": 1.0, "otkuda": 1, "kuda": 2,
        }
        resp = server.dispatch(req)
        self.assertTrue(resp["ok"])
        self.assertIsNotNone(server.holder.nayti_posylku("T1"))

    def test_add_parcel_duplicate(self):
        req = {
            "cmd": "add_parcel", "treker": "T1", "otpravitel": "A",
            "poluchatel": "B", "ves": 1.0, "otkuda": 1, "kuda": 2,
        }
        server.dispatch(req)
        resp = server.dispatch(req)
        self.assertFalse(resp["ok"])
        self.assertIn("уже существует", resp["error"])

    def test_add_parcel_bad_office(self):
        req = {
            "cmd": "add_parcel", "treker": "T2", "otpravitel": "A",
            "poluchatel": "B", "ves": 1.0, "otkuda": 99, "kuda": 2,
        }
        resp = server.dispatch(req)
        self.assertFalse(resp["ok"])
        self.assertIn("отправителя", resp["error"])

    def test_find_parcel(self):
        req = {
            "cmd": "add_parcel", "treker": "T1", "otpravitel": "A",
            "poluchatel": "B", "ves": 1.0, "otkuda": 1, "kuda": 2,
        }
        server.dispatch(req)

        resp = server.dispatch({"cmd": "find_parcel", "treker": "T1"})
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["parcel"]["treker"], "T1")
        self.assertFalse(resp["parcel"]["dostavlena"])

    def test_advance_time_and_give_parcel(self):
        req = {
            "cmd": "add_parcel", "treker": "T1", "otpravitel": "A",
            "poluchatel": "B", "ves": 1.0, "otkuda": 1, "kuda": 2,
        }
        server.dispatch(req)

        resp = server.dispatch({"cmd": "advance_time", "dni": 1})
        self.assertTrue(resp["ok"])

        resp = server.dispatch({"cmd": "find_parcel", "treker": "T1"})
        self.assertTrue(resp["parcel"]["dostavlena"])

        resp = server.dispatch({"cmd": "give_parcel", "treker": "T1", "fio": "B"})
        self.assertTrue(resp["ok"])
        self.assertIsNone(server.holder.nayti_posylku("T1"))

    def test_give_parcel_wrong_fio(self):
        req = {
            "cmd": "add_parcel", "treker": "T1", "otpravitel": "A",
            "poluchatel": "B", "ves": 1.0, "otkuda": 1, "kuda": 2,
        }
        server.dispatch(req)
        server.dispatch({"cmd": "advance_time", "dni": 1})

        resp = server.dispatch({"cmd": "give_parcel", "treker": "T1", "fio": "C"})
        self.assertFalse(resp["ok"])

    def test_set_speed(self):
        resp = server.dispatch({"cmd": "set_speed", "speed": 100.0})
        self.assertTrue(resp["ok"])
        self.assertEqual(server.holder.get_speed(), 100.0)

    def test_set_speed_invalid(self):
        resp = server.dispatch({"cmd": "set_speed", "speed": -5})
        self.assertFalse(resp["ok"])

        resp = server.dispatch({"cmd": "set_speed", "speed": "abc"})
        self.assertFalse(resp["ok"])

    def test_get_speed(self):
        resp = server.dispatch({"cmd": "get_speed"})
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["speed"], 450.0)

    def test_advance_time_invalid(self):
        resp = server.dispatch({"cmd": "advance_time", "dni": 0})
        self.assertFalse(resp["ok"])

        resp = server.dispatch({"cmd": "advance_time", "dni": -1})
        self.assertFalse(resp["ok"])

    def test_missing_field_does_not_crash(self):
        resp = server.dispatch({"cmd": "find_parcel"})  # нет treker
        self.assertFalse(resp["ok"])
        self.assertIn("отсутствует поле", resp["error"])


if __name__ == "__main__":
    unittest.main()