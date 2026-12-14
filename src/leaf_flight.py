"""Short, deterministic autumn wind trajectories in campus world coordinates.

Translation uses gravity and quadratic drag on a light curved plate. Rotation
uses a reduced flutter oscillator, a weaker petiole mode and damped autorotation.
This is a visual model of an individual loose blade, not CFD. Substeps are
baked into ordinary object and shape-key animation by filmleaves.py.
"""
from dataclasses import dataclass
from math import atan2, cos, exp, pi, sin, sqrt
import random

from mathutils import Quaternion, Vector
import numpy as np

X, Y, Z = (1., 0., 0.), (0., 1., 0.), (0., 0., 1.)
UP = Vector(Z)
G = 9.80665
RATE = 24.


def clip(v, a=0., b=1.):
    return min(b, max(a, v))


@dataclass
class Track:
    frames: np.ndarray
    xyz: np.ndarray
    quat: np.ndarray
    flex: np.ndarray
    seed: int
    radius: float
    anchor: int
    terminal: float
    contact: int = -1


class Air:
    """Spatially coherent gusts. East and north components use world axes."""
    def __init__(self, wind, phase):
        self.mean = Vector(wind)
        u, v, _ = self.mean
        speed = max(.08, sqrt(u * u + v * v))
        self.intensity = clip(.091 + .143 * speed, .067, .453)
        self.phase = phase

    def sample(self, p, t):
        x, y, z = p
        a = .284 * x - .171 * y + .343 * z + 1.713 * t + self.phase
        b = -.729 * x + .457 * y + .184 * z - 2.891 * t + .45 * self.phase
        c = 1.146 * x + .689 * y - .431 * z - 3.744 * t + .899 * self.phase
        d = .181 * x + .109 * y + .143 * z + .811 * t - .287 * self.phase
        fluct = Vector((.87 * cos(a) + .56 * sin(d) + .24 * sin(c),
                        .646 * sin(a) - .437 * cos(b) + .21 * cos(c),
                        .527 * sin(b) + .312 * sin(c) + .385 * cos(d)))
        return self.mean + self.intensity * fluct


def rotation(yaw, pitch, roll):
    return Quaternion(Z, yaw) @ Quaternion(X, pitch) @ Quaternion(Y, roll)


def continuous(quat):
    # q and -q encode one attitude. Interpolating across the antipode would
    # produce a false mid-shutter spin and possibly the zero quaternion.
    dots = np.einsum("ij,ij->i", quat[1:], quat[:-1])
    quat[1:] *= np.cumprod(np.where(dots < 0., -1., 1.))[:, None]
    return quat


def fly(seed, radius, start, count, anchor, target, air, broad=False):
    """Warm up before the cut and retain extra shutter samples at both ends.

    Position is solved relative to an origin, then translated once so that
    one instant intersects a selected patch of free air. Camera movement
    never enters the forces, speed, attitude or wind vector.
    """
    rng = random.Random(seed ^ 0xD90A81B7)
    u = rng.uniform
    # Effective dry mass per blade area, in kg/m². The aerodynamic reference
    # area divides out of the force / mass ratio. Larger blades fall a bit
    # more slowly and shed eddies at a lower frequency.
    # Broad, freshly dried fans have lower wing loading than narrow, curled
    # specimens. They linger longer in a gust before the petiole turns over.
    loading = (u(.033, .054) if broad else u(.044, .077)) * (.057 / radius) ** .313
    drag = .5 * 1.214 * u(1.01, 1.254) / loading
    terminal = sqrt(G / drag)
    phi, psi, beta = (u(-pi, pi) for _ in range(3))
    handed = rng.choice((-1., 1.))
    amp = u(.481, .941)
    freq = u(1.19, 1.893) * (.058 / radius) ** .57
    roll = amp * sin(phi)
    wr = amp * 2. * pi * freq * cos(phi)
    pitch, wp = u(-.213, .241), u(-.691, .54)
    pitch0 = u(-.209, .126)
    yaw = u(-pi, pi)
    spin = handed * u(.95, 4.31)
    wz = spin * u(.78, 1.31)
    tumble = rng.choice((0., pi))
    wt = 0.
    # An occasional stalled wing crosses one unstable edge-on equilibrium.
    flip = rng.random() < .29
    kick = (anchor - start) / RATE + u(-.631, .583)
    kick_power = u(69., 86.) * rng.choice((-1., 1.))
    frames = np.arange(start - 1., start + count + .25, .5)
    dt = 1. / (6. * RATE)
    preroll = 120
    t0 = (-1 / RATE) - preroll * dt
    enter = (anchor - start) / RATE - t0
    origin = Vector(target) - (air.mean - terminal * UP) * enter
    pos = Vector((0., 0., 0.))
    vel = air.mean + Vector((u(-.173, .182), u(-.149, .175), -terminal))
    xyz, q, flex = [], [], []
    mode1 = mode2 = 0.
    for i in range(preroll + 3 * (len(frames) - 1) + 1):
        t = t0 + i * dt
        attitude = rotation(yaw, pitch, roll + tumble)
        n = attitude @ UP
        rel = air.sample(origin + pos, t) - vel
        speed = rel.length
        normal = n.dot(rel)
        pressure = normal * abs(normal)
        if i >= preroll and (i - preroll) % 3 == 0:
            xyz.append(tuple(pos))
            q.append(tuple(attitude))
            flex.append((mode1, mode2))
        # Pressure normal to the blade provides both braking and lateral
        # glide. Small isotropic drag accounts for curled edges & petiole.
        acc = drag * (.878 * pressure * n + .122 * speed * rel) - G * UP
        pos += (vel + .5 * dt * acc) * dt
        vel += acc * dt
        load = clip(abs(pressure) / (terminal * terminal), .166, 2.3)
        omega = (2. * pi * freq * clip(.618 + .349 * speed / terminal, .821, 1.34)
                 * (1. + .069 * cos(2.711 * t + psi)))
        port = rel.x * cos(yaw) + rel.y * sin(yaw)
        # Limit-cycle flutter with changing dynamic pressure. The weak
        # secondary pitch mode accounts for the off-centre petiole.
        limit = amp * (.93 + .139 * sin(3.287 * t + beta))
        drive = (.813 * (1. - 4. * (roll / limit) ** 2) * wr / omega
                 - roll * (.862 + .176 * abs(roll)) + .113 * port / terminal
                 + .053 * sin(5.387 * t + phi))
        wr += dt * omega * omega * drive
        roll += wr * dt
        p0 = pitch0 + .126 * sin(1.913 * t + beta) + .073 * handed * roll
        wp += dt * ((.665 * omega) ** 2 * (p0 - pitch) - 2.64 * wp
                    + 1.263 * wr * sin(2.427 * t + psi) + 1.63 * (load - 1.))
        pitch += wp * dt
        # Thin plate drag brakes excessive spin, with a small torque when
        # one shoulder turns into the flow earlier than the other.
        tz = spin * (.814 + .343 * load) + .894 * sin(2.471 * t + beta)
        wz += (3.764 * (tz - wz) + 1.116 * wr * pitch) * dt
        yaw += wz * dt
        moment = kick_power * exp(-((t - kick) / .143) ** 2) if flip else 0.
        wt += (moment - 18.1 * sin(2. * tumble) - 5.709 * wt) * dt
        tumble += wt * dt
        # Small elastic lag. Twist switches polarity as lift reverses.
        twist = clip(.084 * wr + .373 * port + .178 * sin(t * 23.411 + phi), -.927, .927)
        cup = clip(.669 * pressure / terminal ** 2 + .157 * cos(t * 16.913 + psi), -.941, .941)
        mode1 += (twist - mode1) * (dt * 31.2)
        mode2 += (cup - mode2) * (dt * 22.8)
    xyz = np.asarray(xyz)
    xyz += np.asarray(target) - xyz[int((anchor - start + 1) * 2)]
    return Track(frames, xyz, continuous(np.asarray(q)), np.asarray(flex),
                 seed, radius, anchor, terminal)


def drift(seed, radius, start, count, anchor, target, air):
    """Damped advection for small husks and fibres between moving trees."""
    rng = random.Random(seed)
    u = rng.uniform
    tau = u(.073, .226)
    slip = u(.029, .137)
    settle = u(.009, .071)
    phase = u(0., 2. * pi)
    spin = u(-2.291, 2.466)
    vel = air.mean * (1. - slip) - settle * UP
    origin = Vector(target) - vel * ((anchor - start + 1.) / RATE)
    p = Vector((0., 0., 0.))
    xyz, q = [], []
    frames = np.arange(start - 1, start + count + 1, dtype=float)
    dt = 1. / (2 * RATE)
    for i in range(2 * len(frames)):
        t = (i - 2) * dt
        if not (i % 2):
            xyz.append(tuple(p))
            q.append(tuple(rotation(phase + spin * t, .83 * sin(t * 2.93 + phase),
                                    .884 * cos(2.37 * t - phase) + .33 * spin * t)))
        stream = air.sample(origin + p, t)
        vorticity = Vector((.049 * cos(phase + t * 3.444),
                            .048 * sin(phase - t * 4.51),
                            .073 * cos(phase - 3.114 * t)))
        wanted = stream * (1. - slip) + vorticity - UP * settle
        vel += (wanted - vel) * (dt / tau)
        p += vel * dt
    xyz = np.asarray(xyz)
    xyz += np.asarray(target) - xyz[anchor - start + 1]
    # Keep the outer shutter samples even for a one-frame shot.
    keep = np.unique(np.r_[np.arange(0, len(frames), 3), len(frames) - 1])
    return Track(frames[keep], xyz[keep], continuous(np.asarray(q)[keep]),
                 None, seed, radius, anchor, settle)


def land(track, floor, vertices, modes):
    """Contact-aware arrest on a horizontal support.

    Flatten the aerodynamic mode into a short, low skid. The lowest point
    of the *deformed mesh* seats on the surface after each angular step.
    The caller only permits landings on a verified solid horizontal floor.
    """
    coords, quat, flex = track.xyz, track.quat, track.flex
    lows = np.empty(len(coords))
    for i, q in enumerate(quat):
        zrow = np.asarray(Quaternion(q).to_matrix()[2])
        z = vertices @ zrow
        z[:len(modes)] += (modes @ flex[i]) * zrow[2]
        lows[i] = -z.min()
    hits = np.flatnonzero(coords[:, 2] - lows < floor + .0017)
    if not len(hits):
        return
    j = int(hits[0])
    track.contact = j
    dt = (track.frames[1] - track.frames[0]) / RATE
    q0 = Quaternion(quat[j])
    forward = q0 @ Vector((0., 1., 0.))
    yaw = atan2(-forward.x, forward.y)
    upside = 0. if (q0 @ UP).z >= 0. else pi
    v = (coords[j, :2] - coords[max(0, j - 2), :2]) / (dt * min(2, max(1, j)))
    xy0, flex0 = coords[j, :2].copy(), flex[j].copy()
    sign = 1. if track.seed % 2 else -1.
    for i in range(j, len(coords)):
        t = (i - j) * dt
        # Critically damped slide followed by a tiny diminishing wobble.
        slip = 1. - exp(-12.7 * t)
        tail = exp(-10.1 * t)
        settle = rotation(yaw + .138 * sign * slip,
                          .114 * tail * sin(t * 38.), upside + .142 * tail * sin(t * 33.7))
        q = q0.slerp(settle, 1. - exp(-22.2 * t))
        quat[i] = q
        flex[i] = flex0 * tail
        zrow = np.asarray(q.to_matrix()[2])
        z = vertices @ zrow
        z[:len(modes)] += (modes @ flex[i]) * zrow[2]
        coords[i, :2] = xy0 + (v / 12.7) * slip
        coords[i, 2] = floor + .00088 - z.min() + .0054 * tail * abs(sin(t * 24.))
    continuous(quat)
    # Rotation between two linear animation keys can move a pointed lobe
    # below the chord of its trajectory. Bound this at the short impact
    # transient, *including* the subframes sampled by a centred shutter.
    for i in range(max(0, j - 1), min(len(coords) - 1, j + 11)):
        lift = 0.
        for f in (.25, .5, .75):
            q = Quaternion((1. - f) * quat[i] + f * quat[i + 1]).normalized()
            zrow = np.asarray(q.to_matrix()[2])
            z = vertices @ zrow
            z[:len(modes)] += (modes @ ((1. - f) * flex[i] + f * flex[i + 1])) * zrow[2]
            gap = (1. - f) * coords[i, 2] + f * coords[i + 1, 2] + z.min() - floor
            lift = max(lift, .00027 - gap)
        coords[i:i + 2, 2] += lift
