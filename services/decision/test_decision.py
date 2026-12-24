"""Karar servisi için küçük test: aynı RUN_ID yeniden koşulunca durum sıfırlanmalı.

decision.py'nin ağır istemci importları (clickhouse_connect, confluent_kafka) kullanıldıkları
fonksiyonların içindedir; bu yüzden modül yalnız yaml ve config.yaml ile içe aktarılabilir.
Bu ikisi decision-service imajında bulunduğu için test container'da koşar:

    docker compose run --rm --no-deps \
        -v ./services/decision/test_decision.py:/app/test_decision.py \
        decision-service python /app/test_decision.py
"""
import unittest
from unittest.mock import patch

import decision as d


class RerunReset(unittest.TestCase):
    def test_is_rerun_geriye_sicramada_dogru(self):
        # Koşu baştan başladı: 1700 sn -> 5 sn
        self.assertTrue(d.is_rerun(1700.0, 5.0))

    def test_is_rerun_ileri_ve_kucuk_sicramada_yanlis(self):
        self.assertFalse(d.is_rerun(100.0, 130.0))   # zaman ileri gidiyor
        self.assertFalse(d.is_rerun(300.0, 50.0))    # pencere yeniden sıralaması, yeni koşu değil

    def test_get_state_yeniden_kosuda_sifirlar(self):
        states: dict = {}
        key = ("run1", "A0")
        st = d.get_state(states, key, 1700.0)
        st.last_switch_sim = 1690.0
        st.program = d.PROG["main_priority"]
        st.high_streak = 3
        # Aynı run_id ikinci kez: sim_time başa döndü
        st2 = d.get_state(states, key, 5.0)
        self.assertIsNot(st2, st)                        # taze durum
        self.assertEqual(st2.last_switch_sim, -1e9)      # eski plan zamanı unutuldu
        self.assertEqual(st2.program, d.PROG["normal"])
        self.assertEqual(st2.high_streak, 0)
        self.assertEqual(st2.last_sim_time, 5.0)

    def test_get_state_kosu_icinde_durumu_korur(self):
        states: dict = {}
        key = ("run1", "A0")
        st = d.get_state(states, key, 100.0)
        st.program = d.PROG["main_priority"]
        st2 = d.get_state(states, key, 160.0)
        self.assertIs(st2, st)                           # aynı durum
        self.assertEqual(st2.program, d.PROG["main_priority"])
        self.assertEqual(st2.last_sim_time, 160.0)


class ActuatedLimits(unittest.TestCase):
    """Yoğunluk düzeyi, araç uyarmalı planın yeşil sınır kümesini seçer."""
    def test_level_selects_limits(self):
        window = {"avg_queue_main": 3, "avg_queue_side": 9}   # yön sonucu etkilememeli
        for level, plan in (("low", "act_short"), ("medium", "act_wide"), ("high", "act_wide")):
            self.assertEqual(d.target_program(d.TlsState(level=level), window), plan)

    def test_configured_plans_exist_for_every_junction(self):
        for level in ("low", "medium", "high"):
            self.assertEqual(set(d.PROG["actuated"][d.CTRL["plan_for_level"][level]]), set(d.CFG["tls"]))


class DirectionSwitch(unittest.TestCase):
    def setUp(self):
        # Eski eşik/yön politikası hâlâ seçilebilir: "high" verilmezse yön kuralı çalışır.
        self.enterContext(patch.dict(d.CTRL, {"plan_for_level": {"low": "normal", "medium": "keep"}}))

    @staticmethod
    def window(main, side):
        return {"avg_queue_main": main, "avg_queue_side": side}

    def test_holds_on_small_gap_and_resets_interrupted_streak(self):
        st = d.TlsState(level="high", program=d.PROG["main_priority"])
        self.assertEqual(d.target_program(st, self.window(3, 5)), st.program)
        self.assertEqual(d.target_program(st, self.window(3, 4)), st.program)
        self.assertEqual(st.opposite_streak, 0)
        self.assertEqual(d.target_program(st, self.window(3, 5)), st.program)
        self.assertEqual(d.target_program(st, self.window(3, 5)), d.PROG["side_priority"])

    def test_reverse_direction_is_symmetric(self):
        st = d.TlsState(level="high", program=d.PROG["side_priority"])
        self.assertEqual(d.target_program(st, self.window(6, 4)), st.program)
        self.assertEqual(d.target_program(st, self.window(6, 4)), d.PROG["main_priority"])

    def test_normal_entry_and_density_transitions_keep_original_behavior(self):
        st = d.TlsState(level="high")
        self.assertEqual(d.target_program(st, self.window(4, 5)), d.PROG["side_priority"])
        st.program = d.PROG["main_priority"]
        d.target_program(st, self.window(3, 6))
        st.level = "medium"
        self.assertEqual(d.target_program(st, self.window(3, 6)), st.program)
        self.assertEqual(st.opposite_streak, 0)
        st.level = "low"
        self.assertEqual(d.target_program(st, self.window(3, 6)), d.PROG["normal"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
