"""How the rides move: plain maths, no bpy, shared by the build and the Cycles films. web/ridemotion.js is the same in
JavaScript; eval/run_eval.py compares the two at several times.

A moving form's place at second t is a chain of steps in the ride's own frame (metres, z up):
  ["move", x, y, z]            shift
  ["turn", "x"|"y"|"z", a]     turn by a degrees about that axis
Each number may be a plain number, a name, or a list of terms that are added up; a term is a number, a name or [name, factor].
Names are looked up in the copy first (its own numbers) and then in the ride's signals:
  turn  360 * t / period
  sine  sin(2 pi (t / period + phase)), phase = a name of the copy or a number
  keys  smooth curve through [second, value, slope] that repeats every period
  wave  sin(2 pi t / period) times a keys curve that repeats every cycle
Tracks are tables written by the build: position and up vector every ds metres and the second at which a car gets there.
Functions only."""
import math

IDENTITY = ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))


def mul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)) for i in range(4))


def shift(x, y, z):
    return ((1.0, 0.0, 0.0, x), (0.0, 1.0, 0.0, y), (0.0, 0.0, 1.0, z), (0.0, 0.0, 0.0, 1.0))


def turn(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    if axis == "x":
        return ((1.0, 0.0, 0.0, 0.0), (0.0, c, -s, 0.0), (0.0, s, c, 0.0), (0.0, 0.0, 0.0, 1.0))
    if axis == "y":
        return ((c, 0.0, s, 0.0), (0.0, 1.0, 0.0, 0.0), (-s, 0.0, c, 0.0), (0.0, 0.0, 0.0, 1.0))
    return ((c, -s, 0.0, 0.0), (s, c, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))


def keys_at(keys, t):
    """Cubic Hermite curve through [second, value, slope]."""
    for (t0, v0, m0), (t1, v1, m1) in zip(keys, keys[1:]):
        if t <= t1:
            h = t1 - t0
            u = (t - t0) / h
            return ((2 * u ** 3 - 3 * u * u + 1) * v0 + (u ** 3 - 2 * u * u + u) * h * m0 + (3 * u * u - 2 * u ** 3) * v1 + (u ** 3 - u * u) * h * m1)
    return keys[-1][1]


def signal(spec, copy, t):
    kind = spec["type"]
    if kind == "turn":
        return 360.0 * ((t / spec["period"]) % 1.0)
    if kind == "sine":
        p = spec.get("phase", 0.0)
        return math.sin(2.0 * math.pi * (t / spec["period"] + (copy.get(p, 0.0) if isinstance(p, str) else p)))
    if kind == "keys":
        return keys_at(spec["keys"], t % spec["period"])
    return keys_at(spec["keys"], t % spec["cycle"]) * math.sin(2.0 * math.pi * (t % spec["cycle"]) / spec["period"])


def value(v, copy, signals, t):
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        return float(copy[v]) if v in copy else signal(signals[v], copy, t)
    return sum(value(q[0], copy, signals, t) * q[1] if isinstance(q, list) else value(q, copy, signals, t) for q in v)


def chain_matrix(chain, copy, signals, t):
    m = IDENTITY
    for step in chain:
        if step[0] == "move":
            m = mul(m, shift(*(value(v, copy, signals, t) for v in step[1:4])))
        else:
            m = mul(m, turn(step[1], value(step[2], copy, signals, t)))
    return m


def place_matrix(place):
    x, y, z, yaw = place
    return mul(shift(x, y, z), turn("z", yaw))


# ---------- tracks ----------

def distance_at(track, t):
    """Metres along the track of a car that left the start at second 0."""
    times, ds = track["t"], track["ds"]
    t = t % times[-1]
    lo, hi = 0, len(times) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if times[mid] <= t else (lo, mid)
    return ds * (lo + (t - times[lo]) / ((times[hi] - times[lo]) or 1.0))


def track_frame(track, s):
    """(position, forward, up) at s metres; the table is closed (last row = first row)."""
    ds, n = track["ds"], len(track["t"]) - 1
    u = (s / ds) % n
    i = int(u)
    f, a, b = u - i, track["p"][i], track["p"][i + 1]
    c, d = track["p"][i - 1 if i else n - 1], track["p"][i + 2 if i + 2 <= n else 1]
    pos = [a[k] + (b[k] - a[k]) * f for k in range(3)]
    fwd = [(b[k] - c[k]) * (1.0 - f) + (d[k] - a[k]) * f for k in range(3)]
    up = [a[k + 3] + (b[k + 3] - a[k + 3]) * f for k in range(3)]
    n1 = math.sqrt(sum(v * v for v in fwd)) or 1.0
    fwd = [v / n1 for v in fwd]
    q = sum(p * w for p, w in zip(up, fwd))
    up = [p - q * w for p, w in zip(up, fwd)]
    n2 = math.sqrt(sum(v * v for v in up)) or 1.0
    return pos, fwd, [v / n2 for v in up]


def car_matrix(track, train, j, k, t):
    """Car k of train j: x forward, z up."""
    s = distance_at(track, t + track["t"][-1] * j / train["trains"]) - k * train["gap_m"]
    p, x, z = track_frame(track, s)
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    lift = train.get("lift_m", 0.0)
    m = tuple((x[i], y[i], z[i], p[i] + z[i] * lift) for i in range(3)) + ((0.0, 0.0, 0.0, 1.0),)
    if train.get("spin_s"):
        m = mul(m, turn("z", 360.0 * ((t / train["spin_s"] + 0.37 * j) % 1.0)))
    return m


# ---------- everything at once ----------

def all_copies(data, built):
    """Every moving copy: (key, form, tint, pose function of t). built = ride_tracks.json: {"places", "tracks", "trains"}."""
    out = []
    for ride in data["rides"]:
        base = place_matrix(built["places"][ride["id"]])
        for i, part in enumerate(ride["parts"]):
            for k, copy in enumerate(part["copies"]):
                out.append(("%s_%d_%02d" % (ride["id"], i, k), part["form"], copy.get("tint", "white"),
                            lambda t, b=base, c=part["chain"], q=copy, s=ride["signals"]: mul(b, chain_matrix(c, q, s, t))))
    for tid, train in built["trains"].items():
        track = built["tracks"][tid]
        for j in range(train["trains"]):
            for k in range(train["cars"]):
                n = j * train["cars"] + k
                out.append(("%s_%02d" % (tid, n), train["form"], train["tints"][n % len(train["tints"])],
                            lambda t, tr=track, tn=train, a=j, b=k: car_matrix(tr, tn, a, b, t)))
    return out


def seat_pose(data, built, rid, t):
    """(eye, forward, up) of the rider of a ride or track."""
    ride = next((r for r in data["rides"] if r["id"] == rid), None)
    if ride:
        seat, part = ride["seat"], ride["parts"][ride["seat"]["part"]]
        m = mul(place_matrix(built["places"][rid]), chain_matrix(part["chain"], part["copies"][seat["copy"]], ride["signals"], t))
        a = math.radians(seat.get("look_deg", 0.0))
    else:
        seat, a = next((q for q in data["tracks"] if q["id"] == rid), data["tracks"][0])["seat"], 0.0
        m = car_matrix(built["tracks"][rid], dict(built["trains"][rid], spin_s=None), 0, 0, t)
    e, look = seat["eye"], (math.cos(a), math.sin(a), 0.0)
    eye = [sum(m[i][k] * e[k] for k in range(3)) + m[i][3] for i in range(3)]
    return eye, [sum(m[i][k] * look[k] for k in range(3)) for i in range(3)], [m[i][2] for i in range(3)]


def still_second(data, rid=None):
    for r in data["rides"] + data["tracks"]:
        if r["id"] == rid and "still_s" in r:
            return r["still_s"]
    return data["still_s"]
