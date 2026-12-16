"""Watch an ET server's map rotation; exit as soon as it runs a map we haven't converted.

usage: watch_server.py <host:port> <state.json> [interval_seconds]

state.json: {"deadline": <epoch>, "handled": [map names], "seen": {map: [first, last epoch]}}
Prints "NEW_MAP <name>" and exits 0 when an unhandled map appears; prints "DEADLINE" and
exits 0 when the deadline passes. Every poll is appended to <state dir>/watch.log.
"""
import json
import os
import sys
import time

import etstatus


def main():
    addr, state_path = sys.argv[1:3]
    interval = float(sys.argv[3]) if len(sys.argv) > 3 else 180
    log_path = os.path.join(os.path.dirname(os.path.abspath(state_path)), "watch.log")
    while True:
        state = json.load(open(state_path))
        now = time.time()
        if now > state["deadline"]:
            print("DEADLINE")
            return
        try:
            st = etstatus.query(addr)
            line = "%s %s players=%d" % (time.strftime("%Y-%m-%d %H:%M:%S"), st["map"], st["players"])
            mp = st["map"]
            seen = state.setdefault("seen", {})
            seen.setdefault(mp, [now, now])[1] = now
            json.dump(state, open(state_path, "w"), indent=1)
            with open(log_path, "a") as f:
                f.write(line + "\n")
            if mp and mp not in state["handled"]:
                print("NEW_MAP %s" % mp)
                sys.stdout.flush()
                return
        except OSError as e:
            with open(log_path, "a") as f:
                f.write("%s error %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), e))
        time.sleep(interval)


if __name__ == "__main__":
    main()
