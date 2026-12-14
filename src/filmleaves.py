"""World-space, native-keyframe falling ginkgo and backlit seed fibres.

Call add(scene, camera, spec) after setting the 24 fps shot, camera channels,
sun, depth of field and shutter. Pass effects=['gold', 'dust'] or either flag.
No frame handlers, external textures, render passes or simulation cache.
"""
from collections import Counter
from hashlib import blake2b
import json
from math import pi
import random

import bpy
import numpy as np

import leaf_flight as flight
import leaf_lamina as tissue
from leaf_space import Frusta, Airspace, channels, orientation
from motion import plot


def _seed(string):
    return int.from_bytes(blake2b(string.encode("utf8"), digest_size=4).digest(), "little")


def _sun(sc, spec, middle):
    source = sc.objects.get("Sun • 北京")
    if source is None:
        source = next((o for o in sc.objects if o.type == "LIGHT"
                       and o.data.type == "SUN" and not o.hide_render), None)
    if source:
        q = (source.matrix_world.to_quaternion() if source.parent
             else orientation(channels(source), source, middle))
        return np.asarray(q @ flight.UP)
    from rig import solar
    return np.asarray(solar(float(spec.get("h", 16.02)), int(sc.get("Beijing day of year", 282))))


def _zone(shot):
    """Different free volumes at the pool, the gate, the road and the steps."""
    x, y, z = shot.c[shot.count // 2]
    if z > 15.5:
        return "high"
    if 368.2 < x < 396. and -392. < y < -362.:
        return "pool"
    if -334. < x < -308. and -178. < y < -151.:
        return "gate" if y < -164.6 else "crossing"
    if -307. < x < -183. and -172. < y < -141.:
        return "road"
    if 336. < x < 395. and -146. < y < -97.:
        return "steps"
    return "path"


def _plan(zone, seconds, rng):
    # The open foreground of the stair and the middle of the reflecting
    # pool are intentionally quiet. Number of flights, not visible count.
    rate = dict(gate=.922, crossing=.543, road=1.178, pool=.648,
                steps=.414, path=.812, high=0.)[zone]
    if not rate:
        return []
    n = max(1, round(.66 + seconds * rate))
    times = [(i + rng.uniform(.108, .912)) / n for i in range(n)]
    if zone == "pool":
        # In longer takes an early low crossing would require a splash.
        # Begin high on the bank and leave time for a long descent instead.
        lag = flight.clip(1. - 4.163 / seconds, 0., .701)
        return [("bank", lag + t * (1. - lag)) for t in times]
    if zone == "steps":
        return [("far", t) for t in times]
    nearest = min(range(n), key=lambda i: abs(times[i] - .477))
    first = "middle" if zone == "crossing" else "near"
    plan = [(first, times.pop(nearest))]
    plan.extend(("far" if i % 2 == 0 else "middle", t) for i, t in enumerate(times))
    return plan


def _sample(shot, zone, kind, time, rng, floor, ordinal):
    """An instant of passage through free air, not a camera-relative path."""
    u = rng.uniform
    fraction = flight.clip(time + u(-.107, .107), .041, .968)
    ix = round((shot.count - 1) * fraction)
    # Set a sensible projected width while keeping physically plausible
    # depths at the extremes of a long zoom or a wide angle lens.
    gate = shot.gate[ix, 0]
    if kind == "bank":
        z = u(15.61, 23.12)
        a = u(.046, .183)
        a = a if ordinal % 5 in (0, 2) else 1. - a
        b = u(.528, .771)
    else:
        if kind == "near":
            z = flight.clip(u(2.41, 3.86) / gate, 1.916, 6.72)
        elif kind == "middle":
            z = flight.clip(u(4.317, 7.344) / gate, 3.81, 11.37)
        else:
            z = flight.clip(u(8.165, 14.394) / gate, 7.33, 19.63)
        if zone == "gate":
            # The near ginkgo is to camera left. Protect the arch inscription.
            if kind == "near":
                z = min(z, 3.974)
                a = u(.176, .322)
            elif kind == "middle":
                z = min(z, 6.637)
                a = u(.086, .356)
            else:
                z = u(5.01, 8.59)
                a = u(.064, .329) if rng.random() < .754 else u(.792, .938)
        elif zone == "road":
            a = u(.149, .713)
        else:
            a = u(.085, .335)
            if rng.random() < (.334 if zone == "crossing" else .541):
                a = 1. - a
        b = u(.366, .689) if kind == "near" else u(.315, .819)
    target = shot.point(ix, z, a, b)
    if target[2] < floor + .411:
        target = shot.point(ix, z, a, u(.546, .817))
    return ix, target


def _integer_points(track, shot):
    if track.flex is not None:
        return track.xyz[2:-2:2].copy()
    return np.stack([np.interp(shot.frames, track.frames, axis)
                     for axis in track.xyz.T], axis=1)


def _surface_reading(uv, visible, facing, span, trail, coc, q, normal, shot, sun):
    """Rank existing instants of a flight for shape, through-light and smear.

    The camera never steers a blade. The strongest passage through a patch
    can be several frames away from its original frustum intersection.
    """
    dot = np.einsum("ij,ij->i", q[:-1], q[1:])
    roll = 2. * np.arccos(np.clip(abs(dot), 0., 1.))
    twist = np.r_[roll, roll[-1] if len(roll) else 0.] * shot.shutter
    projected = np.abs(normal @ sun)
    # The petiole alone is only a couple of pixels wide. A predominantly
    # longitudinal passage keeps it legible during a real, open shutter.
    w, x, y, z = q.T
    axis = np.column_stack((2 * (x * y - z * w), 1. - 2 * (x * x + z * z),
                            2 * (y * z + x * w)))
    local = np.einsum("ijk,ik->ij", shot.axes, axis)
    tip = local[:, :2] - local[:, 2:] * ((uv - .5 + shot.shift) * shot.gate)
    velocity = (np.gradient(uv, axis=0) * shot.fit if len(uv) > 1
                else np.zeros_like(uv))
    lt = np.linalg.norm(tip, axis=1)
    lv = np.linalg.norm(velocity, axis=1)
    alignment = np.abs(np.einsum("ij,ij->i", velocity, tip)) / np.maximum(1.e-9, lt * lv)
    aligned = 1. - np.clip(1. - alignment ** 2, 0., 1.) * np.minimum(.593, trail / span * 3.)
    detail = ((.147 + .853 * facing ** .827) * (.481 + .519 * projected ** .689)
              * aligned * np.minimum(1., lt + .092)
              / (1. + 3.17 * trail / span + 1.62 * coc / span + 1.32 * twist))
    border = np.minimum(uv, 1. - uv)
    inside = np.clip(np.minimum(border[:, 0] / .114, border[:, 1] / .178), 0., 1.)
    detail *= visible * inside
    smoothed = np.convolve(np.pad(detail, (2, 2), mode="edge"),
                           [.107, .221, .344, .221, .107], mode="valid")
    best = int(np.argmax(smoothed))
    return best, float(smoothed[best])


def _evaluate(track, shot, space, floor, zone, kind, previous, rejects):
    """Screen footprint, clearances, sight lines and exposure to motion blur."""
    xyz = _integer_points(track, shot)
    ix = track.anchor - shot.start
    uv, depth = shot.project(xyz)
    scale = 1. / (shot.gate[:, 0] * np.maximum(.01, depth))
    span = 1.518 * track.radius * scale
    visible = ((depth > max(.652, shot.near)) & (depth < shot.far)
               & (uv > .008).all(axis=1) & (uv < .992).all(axis=1))
    if not visible[ix] or xyz[ix, 2] < floor + .178:
        rejects["bad anchor"] += 1
        return None
    # An airborne leaf over the pool must not hit water without a ripple.
    # Keep these paths clear of the fountain heads and pool ledges as well.
    if zone == "pool" and np.any(xyz[:, 2] < floor + .192):
        rejects["water"] += 1
        return None
    support = floor
    ground = np.flatnonzero(xyz[:, 2] < floor + .116)
    if len(ground):
        j = int(ground[0])
        surface = space.support(xyz[j, :2])
        if surface is not None and floor - .003 < surface < floor + .29:
            support = max(surface, floor)
        elif visible[j] and (surface is None or abs(surface - floor) > .006):
            rejects["unsupported landing"] += 1
            return None
        hit = np.flatnonzero(xyz[:, 2] < support + .046)
        if len(hit):
            h = int(hit[0])
            xyz[h:] = xyz[h]
            visible[h:] = False
    if not visible[ix] or visible.sum() < min(shot.count, 7):
        rejects["brief"] += 1
        return None
    if np.any((depth < 1.07) & (depth > shot.near)
              & (uv > -.236).all(axis=1) & (uv < 1.236).all(axis=1)):
        rejects["lens"] += 1
        return None
    if zone in ("gate", "crossing"):
        over_script = (np.abs(uv[:, 0] - .5) < .116) & (np.abs(uv[:, 1] - .669) < .093)
        if np.any(visible & over_script):
            rejects["inscription"] += 1
            return None
    for other in previous:
        overlap = other["visible"] & visible
        if not np.any(overlap):
            continue
        delta = (other["uv"] - uv) * shot.fit
        if np.any(overlap & (np.linalg.norm(delta, axis=1) < .053)):
            rejects["separation"] += 1
            return None
    reason = space.test(xyz, track.radius * 1.29, track.anchor, support)
    if reason:
        rejects[reason] += 1
        return None
    q = track.quat[2:-2:2]
    w, x, y, z = q.T
    normal = np.column_stack((2 * (x * z + y * w), 2 * (y * z - x * w), 1. - 2 * (x * x + y * y)))
    source = shot.c - xyz
    source /= np.maximum(np.linalg.norm(source, axis=1)[:, None], 1.e-6)
    facing = np.abs(np.einsum("ij,ij->i", normal, source))
    movement = np.linalg.norm(np.diff(uv, axis=0) * shot.fit, axis=1)
    trail = np.r_[movement, movement[-1] if len(movement) else 0.] * shot.shutter
    coc = shot.blur(depth)
    reading = (.27 + .73 * np.sqrt(facing)) * span / (span + .78 * coc + .65 * trail)
    score = np.percentile(reading[visible], 74) + .21 * reading[ix]
    score += .207 * min(1., visible.sum() / min(shot.count, 22.))
    if len(space.trees):
        drop_time = flight.clip((5.36 - xyz[ix, 2]) / track.terminal, .31, 5.78)
        upstream = xyz[ix, :2] - space.wind[:2] * drop_time
        gap = np.linalg.norm(space.trees[:, :2] - upstream, axis=1) - space.trees[:, 3]
        score -= .049 * flight.clip(float(gap.min()), 0., 8.7)
    # Give a low foreground crossing a little more contrast against trees.
    if kind == "near":
        score -= .061 * abs(span[ix] * 3840. - 111.) / 51.
    best, clarity = _surface_reading(uv, visible, facing, span, trail, coc, q,
                                     normal, shot, space.sun)
    if kind == "near":
        to_sun = xyz[best] + space.sun * 17.61
        if (space.blocked(xyz[best], to_sun, .01)
                or space.behind_trunk(xyz[best], to_sun)):
            clarity *= .761
        if (space.blocked(shot.c[best], xyz[best], track.radius)
                or space.behind_trunk(shot.c[best], xyz[best])):
            rejects["hidden turn"] += 1
            return None
        score += 4.12 * clarity
    return dict(uv=uv, visible=visible, depth=depth, span=span, coc=coc, trail=trail,
                facing=facing, score=float(score), floor=support, best=best, clarity=clarity)


def _animate(col, name, mesh, track):
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj["film_pollen"] = int(track.seed)
    obj["Passage frame"] = int(track.anchor)
    obj["Nominal terminal speed (m/s)"] = float(track.terminal)
    obj.rotation_mode = "QUATERNION"
    obj.location = track.xyz[0]
    obj.rotation_quaternion = track.quat[0]
    keys = {("location", j): vals for j, vals in enumerate(track.xyz.T)}
    keys.update({("rotation_quaternion", j): vals for j, vals in enumerate(track.quat.T)})
    plot(obj, track.frames, keys)
    obj.cycles.use_motion_blur = True
    obj.cycles.motion_steps = 2 if track.flex is not None else 1
    obj.cycles.use_deform_motion = track.flex is not None
    return obj


def _leaf_report(track, info, shot, kind, area):
    sel = info["visible"]
    ix = track.anchor - shot.start
    b = info["best"]
    lo, hi = np.flatnonzero(sel)[[0, -1]]
    return dict(
        seed=int(track.seed), kind=kind, anchor=int(track.anchor),
        best=int(shot.start + b), local_best=b, best_s=round(b / flight.RATE, 3),
        clarity=round(float(info["clarity"]), 3),
        best_facing=round(float(info["facing"][b]), 3),
        best_uv=np.round(info["uv"][b], 4).tolist(),
        best_width_4k=round(float(info["span"][b] * 3840.), 1),
        best_shutter_4k=round(float(info["trail"][b] * 3840.), 1),
        in_air_visible=[int(shot.start + lo), int(shot.start + hi)],
        moving_frames=int(sel.sum()), contact=(None if track.contact < 0
                                              else float(track.frames[track.contact])),
        support_m=round(float(info["floor"]), 4),
        nominal_terminal_mps=round(float(track.terminal), 3),
        blade_area_cm2=round(area * 1e4, 2),
        depth_m=round(float(info["depth"][ix]), 2),
        uv=np.round(info["uv"][ix], 3).tolist(),
        facing_peak=round(float(info["facing"][sel].max()), 3),
        nominal_width_4k=round(float(info["span"][ix] * 3840.), 1),
        defocus_4k=round(float(info["coc"][ix] * 3840.), 1),
        shutter_4k=round(float(info["trail"][ix] * 3840.), 1))


def _gold(col, shot, space, air, seed, zone, floor, report):
    rng = random.Random(seed)
    plan = _plan(zone, shot.count / flight.RATE, rng)
    previous, rejects = [], Counter()
    for ordinal, (kind, time) in enumerate(plan):
        # Independent streams keep the remainder of the shot stable if a
        # passing cyclist disqualifies one candidate in a different take.
        rng = random.Random(_seed(f"{seed}|{ordinal}|{kind}"))
        valid = []
        for _ in range(111 if kind == "near" else 36):
            ix, target = _sample(shot, zone, kind, time, rng, floor, ordinal)
            radius = rng.uniform(.0583, .0671) if kind == "near" else rng.uniform(.0424, .0647)
            item = flight.fly(rng.getrandbits(31), radius, shot.start, shot.count,
                              shot.start + ix, target, air, broad=kind == "near")
            info = _evaluate(item, shot, space, floor, zone, kind, previous, rejects)
            if info:
                valid.append((info, item))
                if len(valid) >= (34 if kind == "near" else 3):
                    break
        if not valid:
            continue
        info, item = max(valid, key=lambda row: row[0]["score"])
        fine = info["span"][info["visible"]].max() * 3840. > 41.
        mesh, v, modes, area = tissue.blade(item.seed, item.radius, fine, broad=kind == "near")
        if item.xyz[:, 2].min() < info["floor"] + .118:
            info["floor"] = space.landing_height(item, info["floor"])
            flight.land(item, info["floor"], v, modes)
        obj = _animate(col, "银杏 • %02d · %s" % (ordinal + 1, kind), mesh, item)
        tissue.flex(obj, v, modes, item.frames, item.flex)
        obj["Blade area (cm²)"] = float(area * 1.e4)
        previous.append(info)
        report["flights"].append(_leaf_report(item, info, shot, kind, area))
    report["leaves"] = len(previous)
    report["rejections"] = dict(rejects)
    report["planned"] = len(plan)


def _dust(col, shot, space, air, seed, sun, zone, floor, report):
    if zone == "high" or sun[2] <= 0.:
        return
    rng = random.Random(seed)
    phase = np.maximum(0., shot.axes[:, 2] @ sun)
    strength = float(np.mean(phase ** 4))
    # Forward scatter against a low sun is much more legible than dust
    # against a bright, front-lit facade. Most fibres stay near subpixel size.
    n = round((5.4 + 19.6 * strength) * (.831 + min(1.166, shot.count / 282.)))
    mat = None
    dots = []
    peaks = []
    for _ in range(n * 6):
        ix = rng.randrange(shot.count)
        # A spread of physical depths lets the lens form its own bokeh.
        gate = shot.gate[ix, 0]
        d = flight.clip(rng.uniform(1.978, 6.471) / gate, 1.18, 10.42)
        if rng.random() < .286 + .498 * strength:
            # A telephoto focus beyond the near trees would erase a cloud
            # right in front of the lens. Let most flecks travel among the
            # deeper sun gaps, with a handful much nearer the camera.
            d = flight.clip(shot.focus[ix] * rng.uniform(.29, .71), 2.37,
                            rng.uniform(12.54, 18.413) if strength > .25 else 10.117)
        a, b = rng.uniform(.023, .983), rng.uniform(.096, .946)
        target = shot.point(ix, d, a, b)
        radius = rng.uniform(.00073, .00184) * (1. + .17 * strength)
        if d > 11. and rng.random() < .437:
            radius = rng.uniform(.0018, .00271)
        if target[2] < floor + .241:
            continue
        item = flight.drift(rng.getrandbits(31), radius, shot.start, shot.count,
                            shot.start + ix, target, air)
        points = _integer_points(item, shot)
        if item.xyz[:, 2].min() <= floor + .043:
            continue
        uv, depth = shot.project(points)
        visible = ((depth > shot.near) & (depth < shot.far)
                   & (uv > -.02).all(axis=1) & (uv < 1.02).all(axis=1))
        if visible.sum() < min(9, shot.count):
            continue
        px = 3840. * 2. * radius / (shot.gate[:, 0] * np.maximum(.001, depth))
        if px[visible].max() > 8.19:
            continue
        if space.test(points, radius, item.anchor, floor, thin=True):
            continue
        if mat is None:
            mat = tissue.mote_material(sun)
        mesh = tissue.mote(item.seed, radius, mat)
        obj = _animate(col, "日光中 • %02d" % (len(dots) + 1), mesh, item)
        obj.visible_shadow = False
        obj.visible_diffuse = False
        dots.append(px[ix])
        ray = points - shot.c
        ray /= np.maximum(np.linalg.norm(ray, axis=1), 1.e-6)[:, None]
        solar = np.maximum(0., ray @ sun) ** 4.6
        inside = ((uv > .063).all(axis=1) & (uv < .937).all(axis=1)) & visible
        movement = np.linalg.norm(np.diff(uv, axis=0) * shot.fit, axis=1)
        trail = np.r_[movement, movement[-1] if len(movement) else 0.] * shot.shutter * 3840.
        coc = 3840. * shot.blur(depth)
        readability = solar * inside * px ** 2 / (px ** 2 + coc ** 2 + trail ** 2)
        for ids in np.array_split(np.arange(shot.count), 4):
            if not len(ids) or readability[ids].max() < .001:
                continue
            j = int(ids[np.argmax(readability[ids])])
            light = points[j] + sun * 24.
            if (space.behind_trunk(shot.c[j], points[j])
                    or space.blocked(shot.c[j], points[j], radius)
                    or space.behind_trunk(points[j], light)
                    or space.blocked(points[j], light, .001)):
                continue
            peaks.append((float(readability[j]), j, np.round(uv[j], 4).tolist(),
                          round(float(px[j]), 2), round(float(coc[j]), 2)))
        if len(dots) >= n:
            break
    report["dust"] = len(dots)
    report["forward_sun"] = round(strength, 3)
    if dots:
        report["dust_diameter_4k"] = np.round(np.percentile(dots, [0, 50, 100]), 2).tolist()
    report["dust_passages"] = []
    for strength, i, uv, width, coc in sorted(peaks, reverse=True):
        if all(abs(row["local"] - i) > shot.count * .17 for row in report["dust_passages"]):
            report["dust_passages"].append(dict(local=i, frame=i + shot.start,
                                                seconds=round(i / 24., 3), uv=uv,
                                                diameter_4k=width, defocus_4k=coc,
                                                phase_coverage=round(strength, 4)))
        if len(report["dust_passages"]) >= 4:
            break


def add(sc, cam, spec):
    """Bake the requested effects for one shot. Return a JSON-safe audit.

    The camera and render settings belong to the caller. Matching clips are
    idempotent and the original frame and subframe are always restored.
    """
    enabled = set(spec.get("effects") or ()) & {"gold", "dust"}
    key = str(spec["key"])
    start = max(sc.frame_start, int(spec["start"]))
    end = min(sc.frame_end, int(spec["start"]) + int(spec["count"]) - 1)
    count = end - start + 1
    report = dict(key=key, start=start, end=end, leaves=0, dust=0, flights=[])
    if not enabled or count <= 0 or cam.data.type != "PERSP":
        return report
    saved = (sc.frame_current, sc.frame_subframe)
    try:
        shot = Frusta(sc, cam, start, count)
        zone = _zone(shot)
        floor = float(spec.get("floor", .105))
        if zone == "pool":
            floor = max(floor, .445)
        wind = spec.get("wind") or (.692, .321, .012)
        sun = _sun(sc, spec, start + count // 2)
        seed = _seed(f"{key}|{spec['start']}|ginkgo")
        air = flight.Air(wind, (seed % 10007) / 10007. * 2. * pi)
        report.update(zone=zone, wind=list(map(float, wind)), floor=floor, seed=seed,
                      direct_camera=bool(shot.direct))
        if zone == "high":
            return report
        digest = blake2b(digest_size=12)
        digest.update(json.dumps([report, sorted(enabled)]).encode("utf8"))
        for a in (shot.c, shot.axes, shot.gate, shot.shift, shot.focus, shot.aperture, sun):
            digest.update(np.asarray(a, dtype="f4").tobytes())
        signature = digest.hexdigest()
        for col in sc.collection.children:
            if col.get("Film flight ID") == signature and "Flight audit" in col:
                return json.loads(col["Flight audit"])
        reach = dict(pool=24.3, gate=9.6, crossing=16.5, road=20., steps=20., path=20.)[zone]
        if "gold" not in enabled:
            reach = 18.5
        space = Airspace(sc, shot, floor, reach, min(8., 1.321 + air.mean.length * count / 24.))
        space.wind = np.asarray(wind)
        space.sun = sun
        report["local_solids"] = dict(faces=space.face_count, fixtures=len(space.columns),
                                      ginkgo=len(space.trees), traffic=len(space.actor_paths))
        col = bpy.data.collections.new("银杏与微尘 • " + key)
        sc.collection.children.link(col)
        col["Film flight ID"] = signature
        if "gold" in enabled:
            _gold(col, shot, space, air, seed, zone, floor, report)
        if "dust" in enabled:
            _dust(col, shot, space, air, seed ^ 604198, sun, zone, floor, report)
        col["Flight audit"] = json.dumps(report, ensure_ascii=False)
        print("Autumn", key, zone, report["leaves"], "leaves,", report["dust"],
              "fibres,", report["local_solids"], flush=True)
        print("Autumn timing", key, "local24",
              [(row["kind"], row["local_best"], row["best_uv"]) for row in report["flights"]],
              "potential forward scatter",
              [(row["local"], row["uv"]) for row in report.get("dust_passages", [])], flush=True)
        return report
    finally:
        sc.frame_set(saved[0], subframe=saved[1])
