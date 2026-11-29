import unittest
import csv
import tempfile
import subprocess
import sys
from pathlib import Path

from beginner import backtest


class BeginnerBacktestTest(unittest.TestCase):
    def test_csv_cli_hand_calculated_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "trades.csv"
            run = subprocess.run(
                [sys.executable, "-X", "utf8", "beginner.py", "--csv", "synthetic.csv",
                 "--period", "2", "--trades-csv", str(output)],
                cwd=Path(__file__).resolve().parent, capture_output=True, encoding="utf-8", check=True)
            with output.open(encoding="utf-8-sig", newline="") as source:
                self.assertEqual(list(csv.reader(source)), [
                    ["訊號日期", "成交日期", "買賣方向", "成交價", "數量", "手續費", "交易稅", "成交後現金"],
                    ["2026-11-18", "2026-11-19", "買入", "20.0", "499", "14.221500", "0.000000", "5.778500"],
                    ["2026-11-19", "2026-11-20", "賣出", "15.0", "499", "10.666125", "22.455000", "7457.657375"],
                ])
        self.assertEqual(run.stdout.splitlines()[1:], [
            "MA 2 個交易日｜首個可成交日 2026-11-19",
            "2026-11-19 買入  開盤價 20.00  前一天指標 11.00",
            "2026-11-20 賣出  開盤價 15.00  前一天指標 10.00",
            "買賣訊號成交 2 次｜本金 10,000 TWD｜期末淨值 7,457.66 TWD",
            "扣費報酬率 -25.42%",
        ])

    def test_both_signals_use_previous_close_and_charge_each_side(self):
        days = [(0, 10, 10), (1, 10, 10), (2, 10, 12),
                (3, 20, 8), (4, 15, 100)]
        for indicator, signal in [("ma", 11), ("roc", 20)]:
            trades, equity = backtest(days, indicator, 2)
            self.assertEqual([(t[0], t[1], t[2]) for t in trades],
                             [(3, "買入", 20), (4, "賣出", 15)])
            self.assertAlmostEqual(trades[0][3], signal)
            self.assertAlmostEqual(equity, 10000 - 499 * 20.0285 + 499 * 15 * 0.995575)
            _, held = backtest(days[:4], indicator, 2)
            self.assertAlmostEqual(held, 10000 - 499 * 20.0285 + 499 * 8 * 0.995575)

    def test_btc_allows_fractional_coins_and_charges_crypto_fees(self):
        days = [(0, 90000, 90000), (1, 90000, 90000), (2, 90000, 110000),
                (3, 100000, 80000), (4, 120000, 120000)]
        trades, equity = backtest(days, "ma", 2, crypto=True)
        self.assertEqual([t[1] for t in trades], ["買入", "賣出"])
        self.assertAlmostEqual(equity, 10000 / 100100 * 119880)
