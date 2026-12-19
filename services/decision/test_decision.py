"""Karar servisi için küçük test: aynı RUN_ID yeniden koşulunca durum sıfırlanmalı.

decision.py'nin ağır istemci importları (clickhouse_connect, confluent_kafka) kullanıldıkları
fonksiyonların içindedir; bu yüzden modül yalnız yaml ve config.yaml ile içe aktarılabilir.
Bu ikisi decision-service imajında bulunduğu için test container'da koşar:

    docker compose run --rm --no-deps \
        -v ./services/decision/test_decision.py:/app/test_decision.py \
        decision-service python /app/test_decision.py
"""
import unittest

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
