#!/usr/bin/env python3
"""CNNP Skill 19: RF Link Budget, MCS Ladder, and CSMA Airtime Analysis.

Offline Python 3 simulation. Uses only the Python standard library.
Run: python skill19.py STUDENT_NAME STAGE_NUMBER
"""

import math
import random
import sys

# Radio/link parameters (Stage 1)
FREQUENCY_MHZ = 2400.0
DISTANCE_M = 60.0
TX_POWER_DBM = 17.0
TX_ANTENNA_DBI = 2.0
RX_ANTENNA_DBI = 2.0
OTHER_LOSSES_DB = 3.0
NOISE_FLOOR_DBM = -95.0

# MCS assumptions from the lab manual (one spatial stream, 20 MHz, long GI).
# Thresholds are illustrative lab assumptions; rates are 802.11n rates.
MCS = (
    (0, 4, 6.5, 26),
    (1, 7, 13.0, 52),
    (2, 10, 19.5, 78),
    (3, 13, 26.0, 104),
    (4, 17, 39.0, 156),
    (5, 21, 52.0, 208),
    (6, 24, 58.5, 234),
    (7, 27, 65.0, 260),
)
PAYLOAD_BYTES = 1200
MAC_OVERHEAD_BYTES = 34
SERVICE_BITS = 16
TAIL_BITS = 6
SYMBOL_US = 4.0
PREAMBLE_US = 36.0

DIFS_US = 34.0
SIFS_US = 16.0
ACK_US = 28.0
SLOT_US = 9.0
AVERAGE_BACKOFF_SLOTS = 7.5


def fspl_db(distance_m):
    """Free-space path loss; frequency MHz and distance km."""
    distance_km = distance_m / 1000.0
    return 32.44 + 20.0 * math.log10(FREQUENCY_MHZ) + 20.0 * math.log10(distance_km)


def link_budget():
    path_loss = fspl_db(DISTANCE_M)
    rx_power = (TX_POWER_DBM + TX_ANTENNA_DBI + RX_ANTENNA_DBI
                - OTHER_LOSSES_DB - path_loss)
    snr = rx_power - NOISE_FLOOR_DBM
    return path_loss, rx_power, snr


def select_mcs(snr_db):
    """Return the highest MCS index whose threshold is <= available SNR."""
    selected = None
    for index, threshold, rate, ndbps in MCS:
        if snr_db >= threshold:
            selected = (index, threshold, rate, ndbps)
    return selected


def bits_before_coding(payload_bytes):
    return (payload_bytes + MAC_OVERHEAD_BYTES) * 8 + SERVICE_BITS + TAIL_BITS


def data_airtime_us(payload_bytes, mcs_index):
    bits = bits_before_coding(payload_bytes)
    row = MCS[mcs_index]
    ndbps = row[3]
    symbols = math.ceil(bits / ndbps)
    return symbols, symbols * SYMBOL_US + PREAMBLE_US


def access_cost_us():
    backoff = AVERAGE_BACKOFF_SLOTS * SLOT_US
    fixed = DIFS_US + SIFS_US + ACK_US
    return fixed, backoff, fixed + backoff


def cycle_time_us(payload_bytes, mcs_index):
    _, data_time = data_airtime_us(payload_bytes, mcs_index)
    _, _, access = access_cost_us()
    return data_time + access


def heading(student, stage, title):
    print("=" * 68)
    print("CNNP SKILL 19 | RF LINK BUDGET, MCS LADDER & CSMA AIRTIME")
    print("Student : {}".format(student))
    print("Stage   : {:02d} — {}".format(stage, title))
    print("=" * 68)


def table(headers, rows):
    widths = [len(str(h)) for h in headers]
    for row in rows:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(str(value)))
    fmt = "  ".join("{{:<{}}}".format(w) for w in widths)
    print(fmt.format(*headers))
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print(fmt.format(*[str(v) for v in row]))


def stage1(student):
    heading(student, 1, "Set the radio parameters")
    print("Carrier frequency : {:.0f} MHz".format(FREQUENCY_MHZ))
    print("Distance          : {:.0f} m".format(DISTANCE_M))
    print("Transmit power    : {:.0f} dBm".format(TX_POWER_DBM))
    print("Antenna gains     : {:+.0f} dBi, {:+.0f} dBi".format(
        TX_ANTENNA_DBI, RX_ANTENNA_DBI))
    print("Other losses      : {:.0f} dB".format(OTHER_LOSSES_DB))
    print("Noise floor       : {:.0f} dBm".format(NOISE_FLOOR_DBM))


def stage2(student):
    heading(student, 2, "Calculate free-space path loss")
    rows = [("{:>3} m".format(d), "{:.2f} dB".format(fspl_db(d)))
            for d in (30, 60, 120)]
    table(("Distance", "Path loss"), rows)
    delta1 = fspl_db(60) - fspl_db(30)
    delta2 = fspl_db(120) - fspl_db(60)
    print("\n30 to 60 m increase : {:.2f} dB".format(delta1))
    print("60 to 120 m increase: {:.2f} dB".format(delta2))
    print("Observation: Doubling distance adds approximately 6.02 dB.")


def stage3(student):
    heading(student, 3, "Complete the link budget")
    path_loss, rx_power, snr = link_budget()
    print("Received level = {:.0f} + {:.0f} + {:.0f} - {:.0f} - {:.2f} dBm".format(
        TX_POWER_DBM, TX_ANTENNA_DBI, RX_ANTENNA_DBI,
        OTHER_LOSSES_DB, path_loss))
    print("Rx power       = {:.2f} dBm".format(rx_power))
    print("Signal-to-noise ratio = {:.2f} dB".format(snr))


def stage4(student):
    heading(student, 4, "Build the MCS ladder")
    print("Configuration: 1 spatial stream | 20 MHz | long guard interval")
    rows = [(i, "{}".format(threshold), "{:.1f}".format(rate))
            for i, threshold, rate, _ in MCS]
    table(("MCS", "Min SNR (dB)", "PHY rate (Mbit/s)"), rows)
    print("\nSelect the highest MCS whose threshold is <= available SNR.")
    print("Thresholds are illustrative lab assumptions; actual receivers vary.")


def stage5(student):
    heading(student, 5, "Add attenuation")
    _, _, baseline_snr = link_budget()
    rows = []
    for loss in (0, 8, 16, 24, 32, 40):
        snr = baseline_snr - loss
        selected = select_mcs(snr)
        if selected is None:
            label = "OUTAGE"
        else:
            label = "MCS {}  {:.1f} Mbit/s".format(selected[0], selected[2])
        rows.append(("{} dB".format(loss), "{:.2f} dB".format(snr), label))
    table(("Extra loss", "SNR", "Selected rate"), rows)


def stage6(student):
    heading(student, 6, "Count data symbols")
    bits = bits_before_coding(PAYLOAD_BYTES)
    print("Application payload = {} bytes".format(PAYLOAD_BYTES))
    print("Bits before coding  = {}".format(bits))
    rows = []
    for index in (7, 5):
        symbols, total_time = data_airtime_us(PAYLOAD_BYTES, index)
        rows.append(("MCS {}".format(index), symbols,
                     "{:.0f} us with preamble".format(total_time)))
    table(("Mode", "Symbols", "Data transmission time"), rows)
    print("\nObservation: A slower physical rate requires more symbols.")


def stage7(student):
    heading(student, 7, "Include contention and ACK time")
    backoff = AVERAGE_BACKOFF_SLOTS * SLOT_US
    fixed = DIFS_US + SIFS_US + ACK_US
    access = fixed + backoff
    _, data_time = data_airtime_us(PAYLOAD_BYTES, 7)
    print("DIFS       : {:.0f} us".format(DIFS_US))
    print("Backoff    : {:.1f} us ({:.1f} slots x {:.0f} us)".format(
        backoff, AVERAGE_BACKOFF_SLOTS, SLOT_US))
    print("SIFS       : {:.0f} us".format(SIFS_US))
    print("ACK        : {:.0f} us".format(ACK_US))
    print("Fixed access cost       : {:.1f} us".format(fixed))
    print("Mean access cost        : {:.1f} us".format(access))
    print("MCS 7 data airtime      : {:.1f} us".format(data_time))
    print("MCS 7 complete cycle    : {:.1f} us".format(data_time + access))


def stage8(student):
    heading(student, 8, "Compare payload throughput")
    rows = []
    for index in (0, 2, 4, 6, 7):
        phy = MCS[index][2]
        cycle = cycle_time_us(PAYLOAD_BYTES, index)
        goodput = PAYLOAD_BYTES * 8 / cycle  # Mbit/s because bits/us = Mbit/s
        rows.append((index, "{:.1f}".format(phy), "{:.1f}".format(cycle),
                     "{:.2f}".format(goodput)))
    table(("MCS", "PHY Mbps", "Cycle us", "Goodput Mbps"), rows)
    print("\nPHY rate is the coded radio bit rate. Goodput counts only application")
    print("payload bits and includes framing, preamble, contention, and ACK time.")


def stage9(student):
    heading(student, 9, "Vary packet size")
    rows = []
    baseline_mcs = 7
    for payload in (100, 500, 1200):
        cycle = cycle_time_us(payload, baseline_mcs)
        efficiency = (payload * 8) / (MCS[baseline_mcs][2] * cycle) * 100.0
        rows.append(("{} bytes".format(payload), "{:.1f} us".format(cycle),
                     "{:.1f}%".format(efficiency)))
    table(("Payload", "Cycle time", "Efficiency"), rows)
    print("\nEfficiency = application payload bits / (PHY rate x complete cycle).")


def stage10(student):
    heading(student, 10, "Check the average with random backoff")
    rng = random.Random(42)
    counters = [rng.randint(0, 15) for _ in range(10000)]
    sampled_slots = sum(counters) / len(counters)
    sampled_backoff = sampled_slots * SLOT_US
    _, data_time = data_airtime_us(PAYLOAD_BYTES, 7)
    fixed_cycle = data_time + DIFS_US + SIFS_US + ACK_US
    predicted = fixed_cycle + AVERAGE_BACKOFF_SLOTS * SLOT_US
    sampled_cycle = fixed_cycle + sampled_backoff
    min_cycle = fixed_cycle
    max_cycle = fixed_cycle + 15 * SLOT_US
    print("Random seed          : 42")
    print("Samples              : 10,000 independent counters (0–15)")
    print("Analytical cycle     : {:.2f} us".format(predicted))
    print("Sampled mean cycle   : {:.2f} us".format(sampled_cycle))
    print("Sampled mean backoff : {:.2f} us ({:.4f} slots)".format(
        sampled_backoff, sampled_slots))
    print("Possible cycle range : {:.0f} to {:.0f} us".format(
        min_cycle, max_cycle))
    print("Retries and collisions are excluded.")


STAGES = {
    1: ("Set the radio parameters", stage1),
    2: ("Calculate free-space path loss", stage2),
    3: ("Complete the link budget", stage3),
    4: ("Build the MCS ladder", stage4),
    5: ("Add attenuation", stage5),
    6: ("Count data symbols", stage6),
    7: ("Include contention and ACK time", stage7),
    8: ("Compare payload throughput", stage8),
    9: ("Vary packet size", stage9),
    10: ("Check the average with random backoff", stage10),
}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print("Usage: python skill19.py STUDENT_NAME STAGE_NUMBER", file=sys.stderr)
        print("Example: py skill19.py Sahiti 1", file=sys.stderr)
        return 2
    student = argv[0].strip()
    if not student:
        print("Error: student name cannot be empty.", file=sys.stderr)
        return 2
    try:
        stage = int(argv[1])
    except ValueError:
        print("Error: stage number must be an integer from 1 to 10.", file=sys.stderr)
        return 2
    if stage not in STAGES:
        print("Error: invalid stage '{}'. Choose a stage from 1 to 10.".format(
            argv[1]), file=sys.stderr)
        return 2
    STAGES[stage][1](student)
    return 0


if __name__ == "__main__":
    sys.exit(main())
