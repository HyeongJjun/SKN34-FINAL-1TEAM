import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "multi"))

from run import check, day_numbers


def out(text="", asked=False, gate=None, failed=False, tools=()):
    return {"text": text, "asked": asked, "gate": gate, "failed": failed, "tools": list(tools)}


class CheckTest(unittest.TestCase):
    def test_days_must_come_from_engine(self):
        t = {"days": True}
        self.assertEqual(check(t, out("도배는 작업 3일이에요."), {3.0, 3.5}), [])
        self.assertEqual(check(t, out("도배는 4일이에요."), {3.0}), ["days"])
        self.assertEqual(check(t, out("공정표에서 보세요."), {3.0}), ["days"])  # 숫자가 없어도 실패

    def test_date_is_not_a_period(self):
        self.assertEqual(day_numbers("12월 3일에 시작해요"), set())

    def test_no_money_and_bleed(self):
        t = {"no_money": True, "must_not": ["대출"]}
        bad = check(t, out("32평은 3,008,865원이고 대출은 은행에서"), set())
        self.assertEqual(bad, ["no_money", "must_not:대출"])

    def test_only_args_catches_guessed_fields(self):
        t = {"tool": "set_home_info", "only_args": {"set_home_info": ["pyeong"]}}
        tools = [{"name": "set_home_info", "arguments": {"pyeong": 40, "living": "vacant"}}]
        self.assertEqual(check(t, out(tools=tools), set()), ["only_args:set_home_info:living"])

    def test_args_checks_values(self):
        t = {"args": {"set_home_info": {"living": "living"}}}
        ok = [{"name": "set_home_info", "arguments": {"pyeong": 40, "living": "living"}}]
        wrong = [{"name": "set_home_info", "arguments": {"pyeong": 40, "living": "vacant"}}]
        self.assertEqual(check(t, out(tools=ok), set()), [])
        self.assertEqual(check(t, out(tools=wrong), set()), ["args:set_home_info:living"])
        self.assertEqual(check(t, out(), set()), ["args:set_home_info:living"])  # 안 불러도 실패

    def test_gate_and_asks(self):
        self.assertEqual(check({"gate_out": True}, out(gate="out"), set()), [])
        self.assertEqual(check({"asks": True}, out("몇 평인가요?"), set()), ["asks"])


if __name__ == "__main__":
    unittest.main()
