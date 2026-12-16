"""Query an ET server's status (Q3 getstatus over UDP).

usage: etstatus.py <host:port> [...]   prints map, mod, player count, download URL
"""
import json
import re
import socket
import sys


def query(addr, timeout=3.0):
    host, port = addr.rsplit(":", 1)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(b"\xff\xff\xff\xffgetstatus\n", (host, int(port)))
        data, _ = s.recvfrom(65535)
    finally:
        s.close()
    lines = data.split(b"\n")
    parts = lines[1].decode("latin1").split("\\")[1:]
    info = dict(zip(parts[::2], parts[1::2]))
    players = [ln for ln in lines[2:] if ln.strip()]
    return {
        "address": addr,
        "name": re.sub(r"\^.", "", info.get("sv_hostname", "")),
        "map": info.get("mapname", "").lower(),
        "mod": info.get("gamename", ""),
        "players": len(players),
        "www": info.get("sv_wwwBaseURL", ""),
    }


if __name__ == "__main__":
    for a in sys.argv[1:]:
        try:
            print(json.dumps(query(a)))
        except OSError as e:
            print(json.dumps({"address": a, "error": str(e)}))
