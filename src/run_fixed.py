"""
Run a body in uniform flow and record the forces on it: either FIXED, or
SPRING-MOUNTED and free to move transversely (v0.2, give --Ustar).

FORCED mode (prescribed motion, 2026-11-27; give --forced-A and
--forced-Ustar): the body is moved up and down as a sine wave that we choose,
y/D = A* r(t) sin(2 pi f* t*), with f* = 1/U*_forced and r(t) a smooth
ramp from 0 to 1 over the first --forced-ramp cycles. Used for energy maps
(PRESCRIBED_MOTION_DRAFT.md, adopted by the owner 2026-11-27).

Spring mode uses the moving reference frame (V02_VALIDATION_PLAN.md): the grid
travels with the body, so the body never moves on the grid. Instead the
oncoming stream is (U, -v) and the fluid feels a fictitious force -a.

Example:
    python src/run_fixed.py --re 100 --D 20 --name re100_D20

Writes into runs/<name>/:
    config.json      all settings of the run
    progress.log     one line every few thousand steps (open it to check on a run)
    checkpoint.npz   full state, saved regularly; rerunning the same command
                     RESUMES from it instead of starting over
    timeseries.npz   time t* and force coefficients Cd, Cl at every step
    fields.npz       final density/velocity field (for the vorticity picture)
    run_info.json    wall-clock time and speed

Settings follow VALIDATION_PLAN.md section 4.
"""

import argparse
import json
import os
import time

import numpy as np

import lbm
from shapes import make_mask, link_fractions
import structure

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build_config(args):
    """Turn command-line options into all derived simulation parameters."""
    D = args.D
    nx, ny = int(round(args.lx * D)), int(round(args.ly * D))
    U = args.U
    nu = U * D / args.re                 # kinematic viscosity from Re = U D / nu
    tau = 3.0 * nu + 0.5                 # LBM relation nu = (tau - 1/2) / 3
    steps_per_tstar = D / U              # one convective time t* = D / U
    return dict(
        name=args.name, shape=args.shape, angle_deg=args.angle,
        Re=args.re, D=D, U=U, nx=nx, ny=ny,
        xc=args.xc * D + args.xshift,    # body centre, lattice units (+ optional sub-cell shift)
        xshift_cells=args.xshift,
        yc=(ny - 1) / 2.0,               # exactly mid-channel (symmetric mask)
        nu=nu, tau=tau, mach=U / np.sqrt(1 / 3),
        blockage=D / ny,
        tstar_end=args.tstar, steps_per_tstar=steps_per_tstar,
        n_steps=int(round(args.tstar * steps_per_tstar)),
        checkpoint_every=args.checkpoint_every,
        spring=None if args.Ustar is None else dict(
            Ustar=args.Ustar, mstar=args.mstar, zeta=args.zeta,
            mstar_definition="m* = 2m/(rho D^2), Menon & Mittal 2021 Eq. 2.3",
            frame="moving reference frame, transverse only"),
        forced=None if args.forced_A is None else dict(
            A_star=args.forced_A, Ustar=args.forced_Ustar,
            f_star=1.0 / args.forced_Ustar, ramp_cycles=args.forced_ramp,
            motion="y/D = A* r(t) sin(2 pi f* t*), r: 0.5(1-cos) ramp, then 1"),
        topbottom=args.topbottom,
        outlet=args.outlet,
        bounceback=args.bounceback,
        collision=args.collision,
        # open top/bottom always come with absorbing layers there (v0.1.1 plan)
        sponge=dict(edges=([] if args.sponge == "none" else args.sponge.split(","))
                    + (["top", "bottom"] if args.topbottom == "open" else []),
                    width_D=args.sponge_width, max=args.sponge_max),
        perturb=dict(box_x_D=[1.0, 3.0], box_y_D=[0.0, 1.0], uy_over_U=0.1),
    )


def initial_state(cfg, solid):
    """Uniform flow u = (U, 0), rho = 1, plus a small symmetry-breaking kick."""
    ny, nx, D = cfg["ny"], cfg["nx"], cfg["D"]
    rho = np.ones((ny, nx))
    ux = np.full((ny, nx), cfg["U"])
    uy = np.zeros((ny, nx))

    # Perturbation: small upward velocity in a box just behind the body.
    # A perfectly symmetric start could stay symmetric for a long time
    # (shedding has to grow from round-off error); this kick just speeds up
    # the start. It is gone long before the analysis window begins.
    p = cfg["perturb"]
    X, Y = np.meshgrid(np.arange(nx), np.arange(ny))
    box = ((X >= cfg["xc"] + p["box_x_D"][0] * D) & (X <= cfg["xc"] + p["box_x_D"][1] * D)
           & (Y >= cfg["yc"] + p["box_y_D"][0] * D) & (Y <= cfg["yc"] + p["box_y_D"][1] * D))
    uy[box] = p["uy_over_U"] * cfg["U"]

    ux[solid] = 0.0
    uy[solid] = 0.0
    return lbm.equilibrium(rho, ux, uy)


def sponge_field(cfg):
    """
    Strength of the absorbing layer at each node: 0 in the interior, rising
    smoothly (quadratically) to sponge.max at each chosen edge over sponge.width_D.
    A gradual ramp matters: a sudden jump in damping would itself reflect waves.
    """
    ny, nx, D = cfg["ny"], cfg["nx"], cfg["D"]
    sp = cfg["sponge"]
    L = sp["width_D"] * D
    X, Y = np.meshgrid(np.arange(nx, dtype=float), np.arange(ny, dtype=float))
    depth = np.zeros((ny, nx))   # how far into a layer each node is (0..1)
    dist = {"inlet": X, "outlet": (nx - 1) - X, "bottom": Y, "top": (ny - 1) - Y}
    for e in sp["edges"]:
        depth = np.maximum(depth, np.clip(1 - dist[e] / L, 0, 1))
    return sp["max"] * depth**2


def forced_motion(t, A_lat, omega, t_ramp):
    """Prescribed position, velocity, acceleration (lattice units) at time t
    (in steps). y = A r(t) sin(omega t); r ramps smoothly from 0 to 1 as
    0.5 (1 - cos(pi t / t_ramp)) so the body starts at rest without a jolt.
    v and a are the exact time derivatives (product rule)."""
    sn, cs = np.sin(omega * t), np.cos(omega * t)
    if t < t_ramp:
        k = np.pi / t_ramp
        r, r1, r2 = 0.5 * (1 - np.cos(k * t)), 0.5 * k * np.sin(k * t), 0.5 * k * k * np.cos(k * t)
    else:
        r, r1, r2 = 1.0, 0.0, 0.0
    y = A_lat * r * sn
    v = A_lat * (r1 * sn + r * omega * cs)
    a = A_lat * (r2 * sn + 2 * r1 * omega * cs - r * omega * omega * sn)
    return y, v, a


def save_checkpoint(path, f, n_done, fx, fy, wall, body=None, obuf=None):
    """Write atomically (temp file + rename) so a crash never leaves a broken checkpoint.
    body = (ys, vs, as_) history arrays of the spring-mounted body, if any."""
    tmp = path + ".tmp.npz"
    extra = {}
    if body is not None:
        extra = dict(ys=body[0][:n_done], vs=body[1][:n_done], as_=body[2][:n_done])
    if obuf is not None:
        extra["obuf"] = obuf
    np.savez(tmp, f=f, n_done=n_done, fx=fx[:n_done], fy=fy[:n_done], wall=wall, **extra)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--re", type=float, required=True, help="Reynolds number U D / nu")
    ap.add_argument("--D", type=int, required=True, help="body size in lattice cells")
    ap.add_argument("--name", required=True, help="run name (folder under runs/)")
    ap.add_argument("--shape", default="circle")
    ap.add_argument("--angle", type=float, default=0.0, help="body angle, degrees")
    ap.add_argument("--U", type=float, default=0.08, help="inlet speed, lattice units")
    ap.add_argument("--lx", type=float, default=40.0, help="domain length / D")
    ap.add_argument("--ly", type=float, default=20.0, help="domain height / D")
    ap.add_argument("--xc", type=float, default=10.0, help="body centre from inlet / D")
    ap.add_argument("--xshift", type=float, default=0.0,
                    help="extra downstream shift of the body centre, in cells (0.5 = half-cell shift test)")
    ap.add_argument("--tstar", type=float, default=350.0, help="run length in t* = t U / D")
    ap.add_argument("--topbottom", choices=["open", "freeslip", "periodic"], default="open",
                    help="v0.1 used freeslip; v0.1.1+ default is open (far field + absorbing layers)")
    ap.add_argument("--collision", choices=["bgk", "trt"], default="trt",
                    help="trt (default since v0.1.2): two-relaxation-time, LAMBDA = 3/16; bgk = v0.1/v0.1.1")
    ap.add_argument("--bounceback", choices=["interp", "halfway"], default="interp",
                    help="v0.1 used halfway (staircase); v0.1.1+ default is interp (Bouzidi)")
    ap.add_argument("--sponge", default="inlet,outlet",
                    help="comma list of edges with an absorbing layer: inlet,outlet,top,bottom (or none)")
    ap.add_argument("--sponge-width", type=float, default=3.0, help="sponge thickness / D")
    ap.add_argument("--sponge-max", type=float, default=0.1, help="max sponge strength per step")
    ap.add_argument("--checkpoint-every", type=int, default=10000, help="steps")
    ap.add_argument("--Ustar", type=float, default=None,
                    help="spring-mounted (v0.2): reduced velocity U/(f_n D); omit for a fixed body")
    ap.add_argument("--mstar", type=float, default=10.0, help="mass ratio m* = 2m/(rho D^2) (Menon & Mittal 2021)")
    ap.add_argument("--zeta", type=float, default=0.0, help="damping ratio c/(2 sqrt(k m))")
    ap.add_argument("--outlet", choices=["zerograd", "convective"], default="zerograd",
                    help="outflow condition; convective was added for the Sohankar-domain test")
    ap.add_argument("--forced-A", type=float, default=None,
                    help="prescribed-motion amplitude A* = A/D (forced mode)")
    ap.add_argument("--forced-Ustar", type=float, default=None,
                    help="prescribed-motion frequency given as U* = 1/f*, f* = f D / U")
    ap.add_argument("--forced-ramp", type=float, default=3.0,
                    help="cycles over which the amplitude ramps up smoothly")
    args = ap.parse_args()
    if args.forced_A is not None and (args.forced_Ustar is None or args.Ustar is not None):
        raise SystemExit("forced mode needs --forced-Ustar and cannot be combined with --Ustar")

    run_dir = os.path.join(REPO, "runs", args.name)
    os.makedirs(run_dir, exist_ok=True)
    cfg = build_config(args)
    if cfg["tau"] <= 0.51:
        raise SystemExit(f"tau = {cfg['tau']:.4f} <= 0.51: unstable, refusing to run")
    if cfg["U"] > 0.1:
        raise SystemExit("U > 0.1: Mach number too high for this validation")

    solid = make_mask(cfg["nx"], cfg["ny"], cfg["D"], cfg["xc"], cfg["yc"],
                      cfg["shape"], cfg["angle_deg"])
    cfg["solid_nodes"] = int(solid.sum())
    if cfg["bounceback"] == "interp":
        qlink, n_links = link_fractions(solid, cfg["D"], cfg["xc"], cfg["yc"],
                                        cfg["shape"], cfg["angle_deg"])
        # links with q < 1/2 whose second fluid node (x + c_i) is missing fall
        # back to plain bounce-back inside the kernel; count them for the record
        n_fallback = 0
        for i in range(1, 9):
            yy, xx = np.nonzero((qlink[i] >= 0) & (qlink[i] < 0.5))
            x2, y2 = xx + lbm.CX[i], yy + lbm.CY[i]
            bad = (x2 < 0) | (x2 >= cfg["nx"]) | (y2 < 0) | (y2 >= cfg["ny"])
            bad[~bad] = solid[y2[~bad], x2[~bad]]
            n_fallback += int(bad.sum())
        cfg["boundary_links"] = int(n_links)
        cfg["interp_fallback_links"] = n_fallback
    else:
        qlink = np.zeros((1, 1, 1), dtype=np.float32)   # unused
    # Diameter of a circle with the same area as the staircase mask
    cfg["D_effective_area"] = float(2 * np.sqrt(solid.sum() / np.pi))
    with open(os.path.join(run_dir, "config.json"), "w") as fh:
        json.dump(cfg, fh, indent=2)

    n_steps = cfg["n_steps"]
    fx = np.zeros(n_steps)
    fy = np.zeros(n_steps)
    spring = cfg["spring"]
    ys, vs, as_ = np.zeros(n_steps), np.zeros(n_steps), np.zeros(n_steps)
    forced = cfg["forced"]
    moving = bool(spring or forced)
    body = (ys, vs, as_) if moving else None
    if forced:
        A_lat = forced["A_star"] * cfg["D"]
        omega_f = 2 * np.pi * forced["f_star"] * cfg["U"] / cfg["D"]   # rad per step
        t_ramp = forced["ramp_cycles"] * 2 * np.pi / omega_f
    ybody = vbody = abody = 0.0           # body starts at rest at y = 0
    if spring:
        m_s, k_s, c_s = structure.parameters(spring["mstar"], spring["Ustar"], spring["zeta"],
                                             cfg["D"], cfg["U"])
        spring.update(m_lattice=m_s, k_lattice=k_s, c_lattice=c_s)
    ckpt = os.path.join(run_dir, "checkpoint.npz")
    log_path = os.path.join(run_dir, "progress.log")

    # ---- start fresh, or resume from checkpoint ----
    if os.path.exists(ckpt):
        d = np.load(ckpt)
        f = d["f"].copy()
        n_done = min(int(d["n_done"]), n_steps)
        fx[:n_done] = d["fx"][:n_done]
        fy[:n_done] = d["fy"][:n_done]
        if moving and n_done > 0:
            ys[:n_done], vs[:n_done], as_[:n_done] = d["ys"][:n_done], d["vs"][:n_done], d["as_"][:n_done]
            ybody, vbody, abody = ys[n_done - 1], vs[n_done - 1], as_[n_done - 1]
        wall_before = float(d["wall"])
        obuf_saved = d["obuf"].copy() if "obuf" in d.files else None
        msg = f"RESUMED from checkpoint at step {n_done}"
    else:
        f = initial_state(cfg, solid)
        n_done = 0
        wall_before = 0.0
        obuf_saved = None
        msg = "STARTED fresh"

    log = open(log_path, "a")
    def say(s):
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {s}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    say(f"{msg}: {cfg['name']}  Re={cfg['Re']} D={cfg['D']} grid={cfg['nx']}x{cfg['ny']} "
        f"tau={cfg['tau']:.4f} Ma={cfg['mach']:.3f} steps={n_steps}")

    f2 = f.copy()
    sponge = sponge_field(cfg)
    tb_mode = {"freeslip": 0, "periodic": 1, "open": 2}[cfg["topbottom"]]
    outlet_mode = {"zerograd": 0, "convective": 1}[cfg["outlet"]]
    # virtual column beyond the outlet (convective outflow only); starts as a
    # copy of the last real column
    obuf = obuf_saved if obuf_saved is not None else f[:, :, -1].copy()
    interp = cfg["bounceback"] == "interp"
    omega = 1.0 / cfg["tau"]
    if cfg["collision"] == "trt":
        tau_m = 0.5 + lbm.TRT_LAMBDA / (cfg["tau"] - 0.5)
    else:
        tau_m = cfg["tau"]
    omega_m = 1.0 / tau_m
    cfg["tau_minus"] = tau_m
    with open(os.path.join(run_dir, "config.json"), "w") as fh:
        json.dump(cfg, fh, indent=2)
    U = cfg["U"]
    ny = cfg["ny"]
    fxr = np.zeros(ny)
    fyr = np.zeros(ny)
    norm = 0.5 * 1.0 * U**2 * cfg["D"]   # 1/2 rho U^2 D  (rho0 = 1)
    nodes = cfg["nx"] * cfg["ny"]
    mass0 = None

    # Compile the kernel once before timing (first call triggers Numba).
    t_c = time.time()
    if forced and n_done == 0:
        ybody, vbody, abody = forced_motion(0.0, A_lat, omega_f, t_ramp)
    elif forced:
        ybody, vbody, abody = forced_motion(float(n_done), A_lat, omega_f, t_ramp)
    lbm.step(f, f2, solid, qlink, interp, omega, omega_m, U, -vbody, -abody, fxr, fyr, tb_mode, sponge,
             outlet_mode, obuf.copy())
    say(f"Numba kernel ready ({time.time() - t_c:.1f} s incl. compile); "
        "the warm-up step is not counted in the results")

    log_every = max(1, int(round(10 * cfg["steps_per_tstar"])))   # every 10 t*
    t0 = time.time()
    n_start = n_done
    while n_done < n_steps:
        # In the body's frame the stream arrives at (U, -v) and every fluid
        # node feels the fictitious force -a (both 0 for a fixed body).
        if outlet_mode == 1:
            lbm.update_convective_outlet(obuf, f, U)
        lbm.step(f, f2, solid, qlink, interp, omega, omega_m, U, -vbody, -abody,
                 fxr, fyr, tb_mode, sponge, outlet_mode, obuf)
        f, f2 = f2, f                        # swap buffers: output becomes input
        fx[n_done] = fxr.sum()
        fy[n_done] = fyr.sum()
        if spring:
            # move the body one step under this step's lift force
            ybody, vbody, abody = structure.newmark_step(ybody, vbody, abody, fy[n_done],
                                                         m_s, c_s, k_s)
            ys[n_done], vs[n_done], as_[n_done] = ybody, vbody, abody
        elif forced:
            # same bookkeeping as spring mode: store the state at the END of
            # this step, which is what the next step uses
            ybody, vbody, abody = forced_motion(float(n_done + 1), A_lat, omega_f, t_ramp)
            ys[n_done], vs[n_done], as_[n_done] = ybody, vbody, abody
        n_done += 1

        if n_done % log_every == 0 or n_done == n_steps:
            elapsed = time.time() - t0
            mlups = (n_done - n_start) * nodes / elapsed / 1e6
            eta = (n_steps - n_done) * nodes / (mlups * 1e6)
            rho, ux, uy = lbm.macroscopic(f)
            fluid = ~solid
            mass = rho[fluid].sum()
            mass0 = mass if mass0 is None else mass0
            ma_max = np.sqrt(ux**2 + uy**2)[fluid].max() * np.sqrt(3)
            if not np.isfinite(mass):
                say("NaN detected: simulation blew up. Stopping.")
                save_checkpoint(ckpt, f, n_done, fx, fy, wall_before + elapsed, body,
                                obuf if outlet_mode == 1 else None)
                raise SystemExit(1)
            say(f"step {n_done}/{n_steps}  t*={n_done / cfg['steps_per_tstar']:.1f}  "
                f"Cd={fx[n_done - 1] / norm:.4f}  Cl={fy[n_done - 1] / norm:+.4f}  "
                f"maxMa={ma_max:.3f}  mass/mass0-1={mass / mass0 - 1:+.2e}  "
                + (f"y/D={ybody / cfg['D']:+.4f}  " if moving else "") +
                f"{mlups:.1f} MLUPS  ETA {eta / 60:.1f} min")

        if n_done % cfg["checkpoint_every"] == 0:
            save_checkpoint(ckpt, f, n_done, fx, fy, wall_before + time.time() - t0, body,
                            obuf if outlet_mode == 1 else None)

    wall = wall_before + (time.time() - t0)
    save_checkpoint(ckpt, f, n_done, fx, fy, wall, body, obuf if outlet_mode == 1 else None)

    # ---- final outputs ----
    t_star = np.arange(1, n_steps + 1) / cfg["steps_per_tstar"]
    np.savez(os.path.join(run_dir, "timeseries.npz"),
             t_star=t_star, Cd=fx / norm, Cl=fy / norm,
             **(dict(y_D=ys / cfg["D"], v_U=vs / U, a=as_) if moving else {}))
    rho, ux, uy = lbm.macroscopic(f)
    ux[solid] = 0.0
    uy[solid] = 0.0
    np.savez_compressed(os.path.join(run_dir, "fields.npz"),
                        rho=rho.astype(np.float32), ux=ux.astype(np.float32),
                        uy=uy.astype(np.float32), solid=solid)
    seg_mlups = (n_done - n_start) * nodes / (time.time() - t0) / 1e6 if n_done > n_start else None
    info = dict(wall_seconds=wall, steps=n_steps, nodes=nodes,
                mlups_this_session=seg_mlups,
                mlups_overall=n_steps * nodes / wall / 1e6 if wall > 0 else None,
                numba_threads=int(os.environ.get("NUMBA_NUM_THREADS", 0)) or os.cpu_count())
    with open(os.path.join(run_dir, "run_info.json"), "w") as fh:
        json.dump(info, fh, indent=2)
    say(f"FINISHED in {wall / 60:.1f} min total ({info['mlups_overall']:.1f} MLUPS overall)")


if __name__ == "__main__":
    main()
