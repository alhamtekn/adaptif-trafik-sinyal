"""SUMO <-> Kafka köprüsü.

- SUMO'yu TraCI ile adım adım ilerletir (SIM_SPEEDUP ile gerçek zamana göre hızlandırılmış).
- Her adımda kavşak başına ölçümleri TOPIC_RAW'a yazar.
- TOPIC_COMMANDS'tan gelen plan değişikliklerini uygular ve TOPIC_APPLIED'a kaydeder.
- Senaryo olaylarını (şerit kapatma vb.) zamanı gelince uygular.

TraCI'ye bağlanan TEK servis budur; kontrol kararı burada verilmez.
"""
import json
import math
import os
import signal
import sys
import time

import traci
import yaml
from sumolib.net import readNet
from confluent_kafka import Consumer, Producer

ENV = os.environ
CONFIG_PATH = ENV.get("CONFIG_PATH", "/config/config.yaml")
SUMO_DIR = ENV.get("SUMO_DIR", "/sumo")
RESULTS_DIR = ENV.get("RESULTS_DIR", "/results")

SCENARIO = ENV["SCENARIO"]
MODE = ENV["CONTROL_MODE"]                      # fixed | adaptive
SEED = int(ENV["SEED"])
SIM_END = int(ENV.get("SIM_END", "3600"))
SPEEDUP = float(ENV.get("SIM_SPEEDUP", "5"))
RUN_ID = ENV.get("RUN_ID") or f"{SCENARIO}_{MODE}_seed{SEED}_{int(time.time())}"

TOPIC_RAW = ENV["TOPIC_RAW"]
TOPIC_COMMANDS = ENV["TOPIC_COMMANDS"]
TOPIC_APPLIED = ENV["TOPIC_APPLIED"]


def now_ms() -> int:
    return int(time.time() * 1000)


def log(msg: str) -> None:
    print(f"[bridge {RUN_ID}] {msg}", flush=True)


def queue_approach(net, lane_ids, main_lane_ids, distance_m):
    """Her şerit için dur çizgisine uzaklığı ve yönü bir kez belirle."""
    pending = [(net.getLane(lane_id), 0.0, lane_id not in main_lane_ids)
               for lane_id in lane_ids]
    closest = {}
    while pending:
        lane, offset, is_side = pending.pop()
        lane_id = lane.getID()
        candidate = (offset, is_side)
        if offset >= distance_m or candidate >= closest.get(lane_id, (distance_m, True)):
            continue
        closest[lane_id] = candidate

        edge = lane.getEdge()
        if not lane_id.startswith(":") and edge.getFromNode().getType().startswith("traffic_light"):
            continue
        next_offset = offset + lane.getLength()
        if next_offset < distance_m:
            pending.extend((upstream, next_offset, is_side)
                           for upstream in lane.getIncoming(onlyDirect=True))

    return [(lane_id, max(0.0, net.getLane(lane_id).getLength() + offset - distance_m), is_side)
            for lane_id, (offset, is_side) in closest.items()]


def count_queue(approach):
    main = side = 0
    for lane_id, start_pos, is_side in approach:
        if start_pos == 0:
            stopped = traci.lane.getLastStepHaltingNumber(lane_id)
        else:
            stopped = sum(
                traci.vehicle.getLanePosition(vehicle_id) >= start_pos
                and traci.vehicle.getSpeed(vehicle_id) < 0.1
                for vehicle_id in traci.lane.getLastStepVehicleIDs(lane_id)
            )
        if is_side:
            side += stopped
        else:
            main += stopped
    return main, side


def apply_at_cycle_start(lights, tid, program, step_length):
    """Yeni planı ilk gözlenen çevrim adımında, aynı ışık durumunda başlat."""
    elapsed = lights.getSpentDuration(tid)
    if lights.getPhase(tid) != 0 or not math.isclose(elapsed, step_length):
        return False
    if lights.getProgram(tid) == program:
        return True

    target = next(logic for logic in lights.getAllProgramLogics(tid)
                  if logic.programID == program)
    first_phase = target.phases[0]
    if first_phase.state != lights.getRedYellowGreenState(tid) or first_phase.duration <= elapsed:
        raise ValueError(f"{tid}: {program} planının ilk fazı güvenli geçişle uyumlu değil")

    lights.setProgram(tid, program)
    # SUMO ilk fazın bir adımını zaten işlemiştir; çevrim başlangıcı kaymamalı.
    lights.setPhase(tid, 0)
    lights.setPhaseDuration(tid, first_phase.duration - elapsed)
    return True

def main() -> int:
    if MODE not in ("fixed", "adaptive"):
        log(f"CONTROL_MODE fixed veya adaptive olmalı, gelen: {MODE}")
        return 2
    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    scen = cfg["scenarios"][SCENARIO]
    tls_map = cfg["tls"]                                   # kısa ad -> sumo id
    sumo_to_short = {v: k for k, v in tls_map.items()}
    main_edges = set(cfg["sumo"]["main_edges"])
    step_len = float(cfg["sumo"]["step_length"])
    normal_prog = cfg["programs"]["normal"]
    events = sorted(scen.get("events", []), key=lambda e: e["time"])

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out = os.path.join(RESULTS_DIR, RUN_ID)
    sumo_cmd = [
        "sumo", "-c", os.path.join(SUMO_DIR, scen["sumocfg"]),
        "--seed", str(SEED), "--end", str(SIM_END), "--step-length", str(step_len),
        "--tripinfo-output", f"{out}_tripinfo.xml",
        "--tripinfo-output.write-unfinished",
        "--summary-output", f"{out}_summary.xml",
        "--queue-output", f"{out}_queue.xml",
    ]
    with open(f"{out}_meta.json", "w", encoding="utf-8") as f:
        json.dump({"run_id": RUN_ID, "scenario": SCENARIO, "mode": MODE, "seed": SEED,
                   "sim_end": SIM_END, "speedup": SPEEDUP, "sumo_cmd": sumo_cmd,
                   "config": cfg, "started_at": now_ms()}, f, ensure_ascii=False, indent=2)

    producer = Producer({"bootstrap.servers": ENV["KAFKA_BOOTSTRAP"], "linger.ms": 20})
    consumer = Consumer({"bootstrap.servers": ENV["KAFKA_BOOTSTRAP"],
                         "group.id": f"sumo-bridge-{RUN_ID}",
                         "auto.offset.reset": "latest", "enable.auto.commit": True})
    consumer.subscribe([TOPIC_COMMANDS])

    log(f"SUMO başlıyor: {' '.join(sumo_cmd)}")
    traci.start(sumo_cmd)
    stop = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: stop.update(flag=True))

    lanes, approaches = {}, {}
    net = readNet(os.path.join(SUMO_DIR, cfg["sumo"]["net_file"]), withInternal=True)
    for short, tid in tls_map.items():
        ls = sorted(set(traci.trafficlight.getControlledLanes(tid)))
        lanes[tid] = ls
        main_lanes = {lane for lane in ls if net.getLane(lane).getEdge().getID() in main_edges}
        approaches[tid] = queue_approach(net, ls, main_lanes, float(cfg["sumo"]["queue_distance_m"]))
        traci.trafficlight.setProgram(tid, normal_prog)    # iki modda da aynı başlangıç planı
    log(f"kavşaklar: {tls_map}, mod={MODE}, hız x{SPEEDUP}")

    step_wall = step_len / SPEEDUP
    next_t = time.perf_counter()
    sent = applied = 0
    ev_i = 0
    pending_commands = {}

    while not stop["flag"] and traci.simulation.getTime() < SIM_END:
        traci.simulationStep()
        sim_t = traci.simulation.getTime()

        # Senaryo olayları
        while ev_i < len(events) and events[ev_i]["time"] <= sim_t:
            ev = events[ev_i]
            if ev["action"] == "close_lane":
                traci.lane.setDisallowed(ev["lane"], ["passenger"])
            elif ev["action"] == "open_lane":
                traci.lane.setDisallowed(ev["lane"], [])
            log(f"olay t={sim_t:.0f}: {ev}")
            ev_i += 1

        # Ölçümler
        ts = now_ms()
        for tid, ls in lanes.items():
            q_main, q_side = count_queue(approaches[tid])
            n = 0
            wait = speed = occ = 0.0
            for l in ls:
                n += traci.lane.getLastStepVehicleNumber(l)
                wait += traci.lane.getWaitingTime(l)
                speed += traci.lane.getLastStepMeanSpeed(l)
                occ += traci.lane.getLastStepOccupancy(l)
            msg = {
                "run_id": RUN_ID, "scenario": SCENARIO, "mode": MODE,
                "tls_id": sumo_to_short[tid], "sim_time": sim_t, "produced_at": ts,
                "queue": q_main + q_side, "queue_main": q_main, "queue_side": q_side,
                "vehicle_count": n, "waiting_time": wait,
                "mean_speed": speed / len(ls), "occupancy": occ / len(ls),
                "active_program": traci.trafficlight.getProgram(tid),
            }
            producer.produce(TOPIC_RAW, key=msg["tls_id"], value=json.dumps(msg))
            sent += 1
        producer.poll(0)

        # Komutlar (bloklamadan)
        while True:
            m = consumer.poll(0)
            if m is None:
                break
            if m.error():
                log(f"kafka hata: {m.error()}")
                break
            cmd = json.loads(m.value())
            if cmd.get("run_id") != RUN_ID or MODE != "adaptive":
                continue
            tid = tls_map.get(cmd["tls_id"])
            if tid is None:
                continue
            pending_commands[tid] = (cmd, sim_t)

        for tid, (cmd, queued_sim_time) in list(pending_commands.items()):
            if sim_t >= SIM_END:
                break
            previous_program = traci.trafficlight.getProgram(tid)
            if not apply_at_cycle_start(traci.trafficlight, tid, cmd["program"], step_len):
                continue
            del pending_commands[tid]
            if previous_program == cmd["program"]:
                continue

            ack = {**cmd, "applied_at": now_ms(), "applied_sim_time": sim_t}
            producer.produce(TOPIC_APPLIED, key=cmd["tls_id"], value=json.dumps(ack))
            applied += 1
            log(f"t={sim_t:.0f} {cmd['tls_id']} -> {cmd['program']} "
                f"(çevrim bekleme {sim_t - queued_sim_time:.0f} sim sn; "
                f"uçtan uca {ack['applied_at'] - cmd['source_produced_at']} ms)")

        if int(sim_t) % 300 == 0:
            log(f"t={sim_t:.0f} gönderilen={sent} uygulanan={applied} araç={traci.vehicle.getIDCount()}")

        next_t += step_wall
        time.sleep(max(0.0, next_t - time.perf_counter()))

    traci.close()
    producer.flush(10)
    consumer.close()
    log(f"bitti. gönderilen={sent} uygulanan komut={applied}. çıktılar: {out}_*.xml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
