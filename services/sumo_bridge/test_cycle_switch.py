"""Gerçek SUMO ağıyla güvenli çevrim başlangıcını doğrular."""
import unittest

import traci
import yaml

from bridge import apply_at_cycle_start


class CycleSwitchTest(unittest.TestCase):
    def test_all_plan_pairs_keep_yellows_and_cycle_length(self):
        with open("/config/config.yaml", encoding="utf-8") as config:
            cfg = yaml.safe_load(config)
        ids = list(cfg["tls"].values())
        schedule = ["main_priority", "side_priority", "normal",
                    "side_priority", "main_priority", "normal"]
        step = cfg["sumo"]["step_length"]
        traci.start(["sumo", "-c", "/sumo/scenarios/surge.sumocfg", "--no-step-log", "true"])
        self.addCleanup(traci.close)
        lights = traci.trafficlight

        plans, seen, transitions, started = {}, {}, {}, {}
        for tid in ids:
            lights.setProgram(tid, "normal")
            plans[tid] = {logic.programID: logic.phases
                          for logic in lights.getAllProgramLogics(tid)}
            seen[tid] = []

        for _ in range(800):
            traci.simulationStep()
            now = traci.simulation.getTime()
            for tid in ids:
                phase = lights.getPhase(tid)
                elapsed = lights.getSpentDuration(tid)
                if phase != 0 or elapsed != step:
                    self.assertFalse(apply_at_cycle_start(lights, tid, "side_priority", step))
                    if tid in started and transitions[tid][-1][0] != phase:
                        transitions[tid].append((phase, now))
                    continue
                if tid in started:
                    start, previous = started.pop(tid)
                    expected = plans[tid][previous]
                    changes = transitions[tid] + [(len(expected), now)]
                    self.assertEqual(now - start, 90)
                    self.assertEqual([phase_id for phase_id, _ in changes],
                                     list(range(len(expected) + 1)))
                    self.assertEqual([b - a for (_, a), (_, b) in zip(changes, changes[1:])],
                                     [phase.duration for phase in expected])

                if len(seen[tid]) == len(schedule):
                    continue
                previous = lights.getProgram(tid)
                target = schedule[len(seen[tid])]
                state = lights.getRedYellowGreenState(tid)
                self.assertTrue(apply_at_cycle_start(lights, tid, target, step))
                self.assertEqual(lights.getRedYellowGreenState(tid), state)
                self.assertEqual(lights.getPhase(tid), 0)
                self.assertEqual(lights.getNextSwitch(tid) - now,
                                 plans[tid][target][0].duration - step)
                seen[tid].append((previous, target))
                started[tid] = (now, target)
                transitions[tid] = [(0, now)]

        self.assertFalse(started)
        for tid in ids:
            self.assertEqual(len(set(seen[tid])), 6, tid)
        print("18/18 program çifti: tüm faz süreleri, sarılar ve 90 saniyelik çevrim doğrulandı.")

    def test_actuated_plans_keep_yellows_and_green_limits(self):
        with open("/config/config.yaml", encoding="utf-8") as config:
            cfg = yaml.safe_load(config)
        limits, step = cfg["programs"]["actuated"], cfg["sumo"]["step_length"]
        schedule = ["act_short", "act_wide", "normal", "act_wide", "act_short", "normal"]
        traci.start(["sumo", "-c", "/sumo/scenarios/surge.sumocfg", "--no-step-log", "true"])
        self.addCleanup(traci.close)
        lights = traci.trafficlight
        short = {tid: name for name, tid in cfg["tls"].items()}
        base, count, current = {}, dict.fromkeys(short, 0), {}
        for tid in short:
            lights.setProgram(tid, "normal")
            base[tid] = next(p.phases for p in lights.getAllProgramLogics(tid) if p.programID == "normal")
        checked = 0
        for _ in range(2400):
            traci.simulationStep()
            now = traci.simulation.getTime()
            for tid, name in short.items():
                phase = lights.getPhase(tid)
                if tid not in current or current[tid][0] != phase:
                    if tid in current:
                        old, start, program = current[tid]
                        if start is not None:
                            spent = now - start
                            if old in (0, 2) and program in limits:
                                low, high = limits[program][name]["main" if old == 0 else "side"]
                                self.assertTrue(low <= spent <= high, (name, program, old, spent))
                            else:
                                self.assertEqual(spent, base[tid][old].duration, (name, program, old))
                            self.assertEqual(phase, (old + 1) % 4)
                            checked += 1
                        current[tid] = [phase, now, program]
                    else:
                        current[tid] = [phase, None, "normal"]
                # Her çevrim başında bir kez başka plana geç (köprü de komutu bir kez uygular)
                target = schedule[count[tid] % len(schedule)]
                if (phase == 0 and current[tid][1] in (now, None)
                        and apply_at_cycle_start(lights, tid, target, step)):
                    count[tid] += 1
                    current[tid][2] = target
        self.assertTrue(all(n >= 2 * len(schedule) for n in count.values()), count)
        print(f"Araç uyarmalı planlar: {checked} fazda sıra, sarılar ve yeşil sınırları doğrulandı.")


if __name__ == "__main__":
    unittest.main()
