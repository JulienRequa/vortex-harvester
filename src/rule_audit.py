"""
RULE AUDIT (owner request, 2026-11-27): for every pass/fail test in every
plan, feed the analysis code AS WRITTEN synthetic signals with known answers
(clear pass, near-limit pass, near-limit fail, clear fail; exact-limit cases
where meaningful) and check that it returns the right verdict.

    python src/rule_audit.py   -> figures/rule_audit.json (+ printed table)

How: the current src/*.py are copied UNCHANGED into a scratch tree
(<scratch>/src, <scratch>/runs, <scratch>/figures), so every script's REPO
points at the scratch tree and nothing in the real runs/ or figures/ is read
or written. Synthetic "runs" (config.json + timeseries.npz) and result
JSONs are written there and the real analysis functions / scripts are run.
No past verdict is touched.
"""
import importlib
import json
import math
import os
import runpy
import shutil
import sys
import tempfile
import traceback

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix="rule_audit_")
shutil.copytree(os.path.join(REPO, "src"), os.path.join(TMP, "src"),
                ignore=shutil.ignore_patterns("__pycache__", "rule_audit.py"))
os.makedirs(os.path.join(TMP, "runs"))
os.makedirs(os.path.join(TMP, "figures"))
sys.path.insert(0, os.path.join(TMP, "src"))
RUNS, FIG = os.path.join(TMP, "runs"), os.path.join(TMP, "figures")

ROWS = []


def check(test, case, expected, got, note=""):
    ok = (expected == got)
    ROWS.append(dict(test=test, case=case, expected=expected, got=got, ok=bool(ok), note=note))


def crash(test, case, expected, exc, note=""):
    ROWS.append(dict(test=test, case=case, expected=expected, got=f"CRASH: {type(exc).__name__}: {exc}",
                     ok=False, note=note))


def wjson(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w"))


def clean():
    for d in (RUNS, FIG):
        shutil.rmtree(d)
        os.makedirs(d)


# =====================================================================================
# A. Fixed-body analysis (analyze.py): St / Cd / Cl-amplitude bands, saturation rule
# =====================================================================================
def fixed_run(name, St, Cd, Clamp, Re=100, growth=0.0, T=350.0, spt=250, mean_cl=0.0):
    t = np.arange(1, int(T * spt) + 1) / spt
    env = Clamp * (1 + growth * (t - (T - 100)) / 200.0)        # growth = relative change across window
    cl = mean_cl + env * np.sin(2 * np.pi * St * t)
    cd = Cd + 0.05 * Clamp**2 * np.sin(4 * np.pi * St * t)
    d = os.path.join(RUNS, name)
    os.makedirs(d, exist_ok=True)
    np.savez(os.path.join(d, "timeseries.npz"), t_star=t, Cd=cd, Cl=cl)
    wjson(os.path.join(d, "config.json"), dict(Re=Re, D=20, U=0.08, nx=80, ny=40, xc=20.0, yc=19.5,
                                               shape="circle", tau=0.55, mach=0.14, blockage=0.05))
    wjson(os.path.join(d, "run_info.json"), dict(wall_seconds=1.0, mlups_overall=1.0, steps=1, nodes=1))
    np.savez(os.path.join(d, "fields.npz"), ux=np.zeros((40, 80), np.float32),
             uy=np.zeros((40, 80), np.float32), solid=np.zeros((40, 80), bool))


def audit_fixed():
    import analyze
    T = "v0.1 targets (analyze.py)"
    cases = [  # name, St, Cd, Clamp, Re, growth, expected overall
        ("clear pass Re100", 0.165, 1.33, 0.33, 100, 0, "PASS"),
        ("St near-limit inside (0.1552 vs 0.155)", 0.1552, 1.33, 0.33, 100, 0, "PASS"),
        ("St near-limit outside (0.1548)", 0.1548, 1.33, 0.33, 100, 0, "FAIL"),
        ("St exactly at limit 0.155 (inclusive band)", 0.155, 1.33, 0.33, 100, 0, "PASS"),
        ("Cd near-limit inside (1.462 vs 1.463)", 0.165, 1.462, 0.33, 100, 0, "PASS"),
        ("Cd near-limit outside (1.464)", 0.165, 1.464, 0.33, 100, 0, "FAIL"),
        ("clear fail St 0.20 at Re100", 0.20, 1.33, 0.33, 100, 0, "FAIL"),
        ("Re200 pass near upper St 0.2045", 0.2045, 1.50, 0.7, 200, 0, "PASS"),
        ("Re200 fail St 0.2055", 0.2055, 1.50, 0.7, 200, 0, "FAIL"),
        ("secondary Cl amp fails (0.40) -> overall still PASS", 0.165, 1.33, 0.40, 100, 0, "PASS"),
        # the rule compares the mean amplitude of the two window HALVES: a linear growth of g over the
        # window gives a halves difference of about g/2
        ("saturation: halves differ ~1.9% -> converged", 0.165, 1.33, 0.33, 100, 0.038, "PASS"),
        ("saturation: halves differ ~2.1% -> NOT CONVERGED", 0.165, 1.33, 0.33, 100, 0.043, "NOT CONVERGED"),
    ]
    for i, (case, St, Cd, A, Re, g, exp) in enumerate(cases):
        n = f"fx{i}"
        fixed_run(n, St, Cd, A, Re=Re, growth=g)
        try:
            r = analyze.analyse(n)
            check(T, case, exp, r["overall"], f"St est {r['St']:.5f}, Cd {r['Cd_mean']:.4f}, "
                  f"Cl amp {r['Cl_amp']:.4f} ({r['grades'].get('Cl_amp')}), sat dCl {r['saturation']['Cl_amp_change']:.4f}")
        except Exception as e:
            crash(T, case, exp, e)
    # grid check
    T = "v0.1 grid check (analyze.grid_check)"
    for case, dst, dcd, exp in [("St 2.9%, Cd 4.9%", 0.029, 0.049, "PASS"), ("St 3.1%", 0.031, 0.01, "FAIL"),
                                ("Cd 5.1%", 0.01, 0.051, "FAIL"), ("clear pass 0.1%/0.1%", 0.001, 0.001, "PASS")]:
        wjson(os.path.join(FIG, "gA_results.json"), dict(St=0.17 * (1 + dst), Cd_mean=1.4 * (1 + dcd)))
        wjson(os.path.join(FIG, "gB_results.json"), dict(St=0.17, Cd_mean=1.4))
        try:
            check(T, case, exp, analyze.grid_check("gA", "gB")["overall"])
        except Exception as e:
            crash(T, case, exp, e)
    clean()


# =====================================================================================
# B. v0.1.1 / v0.1.2 reports, square checks, grid study, D30 test
# =====================================================================================
def res(name, St=0.17, Cd=1.4, Cl_amp=0.35, Cl_rms=None, Cl_mean=0.0, overall="PASS"):
    wjson(os.path.join(FIG, f"{name}_results.json"),
          dict(name=name, St=St, Cd_mean=Cd, Cl_amp=Cl_amp, Cl_rms=Cl_rms if Cl_rms is not None else Cl_amp / math.sqrt(2),
               Cl_mean=Cl_mean, grades={}, overall=overall, saturation=dict(converged=True)))


def audit_square_angle_v011():
    T = "v0.1.1 square S1-S3 (report_v011.square_check)"
    for case, cl, exp in [("smooth 0/0.02/0.05 (ratio 1.0)", (0.0, 0.02, 0.05), "PASS"),
                          ("S1 near-limit |Cl0| 0.0199", (0.0199, 0.0399, 0.0699), "PASS"),
                          ("S1 fail |Cl0| 0.0201", (0.0201, 0.0401, 0.0701), "FAIL"),
                          ("S3 ratio 0.51", (0.0, 0.02, 0.0353), "PASS"),
                          ("S3 ratio 0.49", (0.0, 0.02, 0.0347), "FAIL"),
                          ("S3 ratio 1.99", (0.0, 0.02, 0.0797), "PASS"),
                          ("S3 ratio 2.01", (0.0, 0.02, 0.0803), "FAIL"),
                          ("S2 non-monotonic", (0.0, 0.05, 0.03), "FAIL"),
                          ("flat 0->2 deg (s1 = 0)", (0.0, 0.0, 0.03), "FAIL")]:
        clean()
        for a, c in zip((0, 2, 5), cl):
            res(f"v011_sq{a}_re200_D40", Cl_mean=c)
        try:
            g = runpy.run_path(os.path.join(TMP, "src", "report_v011.py"), run_name="audit")
            check(T, case, exp, g["rep"]["square"]["interp_D40 (graded)"]["verdict"])
        except Exception as e:
            crash(T, case, exp, e)


def square_fixture(benchmark=None, means=(0.0, 0.02, 0.05), shift40=0.0, shift20=0.0, d30=(0.0, 0.0)):
    clean()
    REF = {200: (0.150, 1.462, 0.377), 100: (0.146, 1.478, 0.153)}
    bm = benchmark or {200: (0.0, 0.0, 0.0), 100: (0.0, 0.0, 0.0)}
    for re in (200, 100):
        s, c, r = REF[re]
        e = bm[re]
        res(f"sqT_re{re}_D40_a0", St=s * (1 + e[0]), Cd=c * (1 + e[1]), Cl_rms=r * (1 + e[2]),
            Cl_mean=means[0] if re == 200 else 0.0)
    for a, m in zip((2, 5), means[1:]):
        res(f"sqT_re200_D40_a{a}", Cl_mean=m)
    base = json.load(open(os.path.join(FIG, "sqT_re200_D40_a0_results.json")))
    res("sqT_re200_D40_a0_sh", St=base["St"], Cd=base["Cd_mean"], Cl_rms=base["Cl_rms"] * (1 + shift40),
        Cl_mean=base["Cl_mean"])
    res("sqT_re200_D20_a0", St=0.15, Cd=1.46, Cl_rms=0.38)
    res("sqT_re200_D20_a0_sh", St=0.15, Cd=1.46, Cl_rms=0.38 * (1 + shift20))
    res("sqT_re200_D30_a0", St=base["St"], Cd=base["Cd_mean"] * (1 + d30[1]), Cl_rms=base["Cl_rms"] * (1 + d30[0]))


def audit_square_followup():
    T = "square benchmark A (report_square_followup)"
    path = os.path.join(TMP, "src", "report_square_followup.py")
    cases = [("all inside: +4.9% / +9.9% / +24.9%", (0.049, 0.099, 0.249), "PASS"),
             ("rms +25.1%", (0.0, 0.0, 0.251), "FAIL"),
             ("St +5.1%", (0.051, 0.0, 0.0), "FAIL"),
             ("Cd -10.1%", (0.0, -0.101, 0.0), "FAIL"),
             ("rms exactly +25.0% ('within 25%')", (0.0, 0.0, 0.25), "PASS")]
    for case, e, exp in cases:
        square_fixture(benchmark={200: e, 100: (0, 0, 0)})
        try:
            g = runpy.run_path(path, run_name="audit")
            check(T, case, exp, g["rep"]["A_benchmark"]["Re200"]["verdict"],
                  "code uses strict '<' on |difference|" if "exactly" in case else "")
        except Exception as e2:
            crash(T, case, exp, e2)
    T = "square smoothness B (report_square_followup)"
    for case, m, exp in [("smooth ratio 1.0", (0.0, 0.02, 0.05), "PASS"),
                         ("ratio 0.17 (as measured)", (0.0035, 0.1244, 0.1548), "FAIL"),
                         ("flat 0->2 deg (s1 = 0)", (0.0, 0.0, 0.03), "FAIL")]:
        square_fixture(means=m)
        try:
            g = runpy.run_path(path, run_name="audit")
            check(T, case, exp, g["rep"]["B_smoothness"]["verdict"])
        except Exception as e2:
            crash(T, case, exp, e2, "unguarded slope_ratio = s2 / s1")
    T = "square shift diagnostic C (report_square_followup)"
    for case, sh, exp in [("rms shift 4.9%", 0.049, "NOT SIGNIFICANT"), ("rms shift 5.1%", 0.051, "SIGNIFICANT")]:
        square_fixture(shift40=sh)
        try:
            g = runpy.run_path(path, run_name="audit")
            check(T, case, exp, g["rep"]["C_shift"]["D40"]["verdict"])
        except Exception as e2:
            crash(T, case, exp, e2)
    T = "D30 adoption part c (report_square_followup)"
    for case, d, exp in [("rms 1.9%, Cd 1.9%", (0.019, 0.019), "PASS"), ("rms 2.1%", (0.021, 0.0), "FAIL"),
                         ("Cd 2.1%", (0.0, 0.021), "FAIL")]:
        square_fixture(d30=d)
        try:
            g = runpy.run_path(path, run_name="audit")
            check(T, case, exp, g["rep"]["D30_test_part_c"]["verdict"])
        except Exception as e2:
            crash(T, case, exp, e2)


def audit_hand_graded():
    """D60 test and Sohankar-domain test were graded with one-off inline calculations,
    not a committed script. Re-grade the RECORDED values with the same tolerance logic
    as report_square_followup (strict '<') to show the recorded verdicts follow from the rule."""
    T = "hand-graded (no committed script): D60 test / Sohankar-domain test"
    REF = {200: (0.150, 1.462, 0.377), 100: (0.146, 1.478, 0.153)}
    tol = (0.05, 0.10, 0.25)

    def bench(re, v):
        return all(abs(x / r - 1) < t for x, r, t in zip(v, REF[re], tol))
    d60 = bench(200, (0.1583, 1.525, 0.4595)) and bench(100, (0.1514, 1.534, 0.1954)) \
        and abs(0.4218 / 0.4595 - 1) < 0.05 and abs(0.1909 / 0.1954 - 1) < 0.05
    check(T, "D60 fix rule on recorded values", "FAIL", "PASS" if d60 else "FAIL",
          "no committed grader; recommend one")
    sq = bench(200, (0.1559, 1.514, 0.4814)) and bench(100, (0.1493, 1.513, 0.2083))
    check(T, "Sohankar-domain rule on recorded values", "FAIL", "PASS" if sq else "FAIL",
          "no committed grader; recommend one")


def audit_gridstudy():
    T = "lift grid study 2% rule (report_gridstudy.py)"
    gs = runpy.run_path(os.path.join(TMP, "src", "report_gridstudy.py"), run_name="audit")
    for case, k, exp in [("D40 vs D60 differs 1.9% (p = 2)", 54.6, "CONVERGED"),
                         ("D40 vs D60 differs 2.1% (p = 2)", 60.4, "NOT CONVERGED"),
                         ("clear: 0.2%", 5.0, "CONVERGED")]:
        clean()
        for re in (100, 200):
            for D in (20, 30, 40, 60):
                n = f"v012_re{re}_D{D}" if D in (20, 40) else f"gs_v012_re{re}_D{D}"
                res(n, Cl_amp=0.36 * (1 - k / D**2))
        try:
            gs["main"]("v012", addition=True)
            r = json.load(open(os.path.join(FIG, "gridstudy_v012_with_re200_D60.json")))
            check(T, case, exp, r["Re100"]["verdict_D40"],
                  f"D40-D60 {r['Re100']['Cl_D40_vs_D60']:.4f}; Richardson p = {r['Re100']['richardson_Cl'].get('p', float('nan')):.2f}"
                  f" reliable={r['Re100']['richardson_Cl']['reliable']}")
        except Exception as e:
            crash(T, case, exp, e)
    T = "Richardson reliability (report_gridstudy.richardson)"
    for case, vals, exp in [("monotone p = 2", [0.36 * (1 - 50 / D**2) for D in (30, 40, 60)], True),
                            ("oscillatory", [0.35, 0.36, 0.355], False),
                            ("monotone p = 6 (outside 0.5-4)", [0.36 * (1 - 5e6 / D**6) for D in (30, 40, 60)], False)]:
        check(T, case, exp, gs["richardson"]((30, 40, 60), vals)["reliable"])
    T = "D30 adoption parts a/b (Cl_D30_vs_D60 < 2%)"
    for case, d, exp in [("1.9%", 0.019, True), ("2.1%", 0.021, False)]:
        clean()
        for re in (100, 200):
            for D in (20, 30, 40, 60):
                n = f"v012_re{re}_D{D}" if D in (20, 40) else f"gs_v012_re{re}_D{D}"
                res(n, Cl_amp=0.36 * (1 + (d if D == 30 else 0.0)))
        gs["main"]("v012", addition=True)
        r = json.load(open(os.path.join(FIG, "gridstudy_v012_with_re200_D60.json")))
        check(T, case, exp, r["Re100"]["Cl_D30_vs_D60"] < 0.02, "the 2% comparison is written by hand in the plan; the script only reports the number")


def audit_v012():
    T = "v0.1.2 decision (report_v012.py)"
    old = {"Re100": dict(St=0.0051, Cd=0.0011, Cl=0.0374), "Re200": dict(St=0.0042, Cd=0.0137, Cl=0.0703)}
    for case, cl_gap, st_gap, exp in [("lift gaps shrink, St gap 0.4% (<0.5%)", 0.03, 0.004, "PASS"),
                                      ("lift gap grows at Re100", 0.04, 0.004, "FAIL"),
                                      ("St gap 0.6% > old 0.51%", 0.03, 0.006, "FAIL")]:
        clean()
        wjson(os.path.join(FIG, "v011_report.json"), dict(A_final=dict(grid=old)))
        for re, (St, Cd) in ((100, (0.17, 1.40)), (200, (0.20, 1.40))):
            res(f"v012_re{re}_D40", St=St, Cd=Cd, Cl_amp=0.35)
            res(f"v012_re{re}_D20", St=St * (1 + st_gap), Cd=Cd, Cl_amp=0.35 * (1 + cl_gap))
        try:
            g = runpy.run_path(os.path.join(TMP, "src", "report_v012.py"), run_name="audit")
            check(T, case, exp, g["out"]["verdict"])
        except Exception as e:
            crash(T, case, exp, e)


# =====================================================================================
# C. Spring runs (analyze_spring.py): settling, energy, lock-in, F1/F2, Option A, sweep
# =====================================================================================
def spring_run(name, Ustar, A, f_y=None, phase=0.0, cl_amp=0.3, cl_freq_mult=1.0, growth_per_block=0.0,
               T=500.0, spt=40, mstar=10.0, dip=None, A_t=None):
    f_y = f_y if f_y is not None else 1.0 / Ustar
    t = np.arange(1, int(T * spt) + 1) / spt
    if A_t is not None:
        amp = A_t(t)
    else:
        # amplitude changing by growth_per_block per 10-period block, ending at A
        amp = A * (1 + growth_per_block) ** ((t - T) * f_y / 10.0)
    if dip is not None:   # amplitude dips below dip[1] in the window for a while
        amp = np.where((t > T - dip[0]) & (t < T - dip[0] + 10), dip[1], amp)
    th = 2 * np.pi * f_y * t
    y = amp * np.sin(th)
    v = np.gradient(y, t)
    cl = cl_amp * np.sin(cl_freq_mult * th + phase)
    d = os.path.join(RUNS, name)
    os.makedirs(d, exist_ok=True)
    np.savez(os.path.join(d, "timeseries.npz"), t_star=t, y_D=y, v_U=v, Cl=cl, Cd=1.3 + 0 * t)
    wjson(os.path.join(d, "config.json"), dict(Re=100, D=20, U=0.08, collision="trt",
                                               spring=dict(Ustar=Ustar, mstar=mstar, zeta=0.0, c_lattice=0.0)))


def audit_spring():
    import analyze_spring as S
    T = "v0.2 run-level rules (analyze_spring.analyse)"
    clean()
    cases = []
    spring_run("s_lock", 6.0, 0.4); cases.append(("s_lock", "locked, settled, energy ok",
                                                  dict(settled=True, energy_check="PASS", large_amplitude_branch=True,
                                                       F1=True, synchronised=True)))
    spring_run("s_set1", 6.0, 0.4, growth_per_block=0.009); cases.append(("s_set1", "settling: 0.9%/block", dict(settled=True)))
    spring_run("s_set2", 6.0, 0.4, growth_per_block=0.011); cases.append(("s_set2", "settling: 1.1%/block", dict(settled=False)))
    spring_run("s_en1", 6.0, 0.4, phase=-math.asin(0.019)); cases.append(("s_en1", "energy ratio 0.019", dict(energy_check="PASS")))
    spring_run("s_en2", 6.0, 0.4, phase=-math.asin(0.021)); cases.append(("s_en2", "energy ratio 0.021", dict(energy_check="FAIL")))
    spring_run("s_en3", 6.0, 0.4, phase=-math.asin(0.03)); cases.append(("s_en3", "energy ratio 0.030", dict(energy_check="FAIL")))
    spring_run("s_A1", 6.0, 0.1005); cases.append(("s_A1", "A* 0.1005 (rule A* >= 0.1)", dict(large_amplitude_branch=True)))
    spring_run("s_A2", 6.0, 0.0995); cases.append(("s_A2", "A* 0.0995", dict(large_amplitude_branch=False)))
    spring_run("s_F1a", 8.0, 0.3, f_y=0.13, cl_freq_mult=1.019); cases.append(("s_F1a", "lift freq 1.9% off", dict(F1=True)))
    spring_run("s_F1b", 8.0, 0.3, f_y=0.13, cl_freq_mult=1.021); cases.append(("s_F1b", "lift freq 2.1% off", dict(F1=False)))
    spring_run("s_F2a", 8.0, 0.3, f_y=0.13); cases.append(("s_F2a", "U* 8, f_y 0.13 (nearer f_n 0.125)", dict(F2=True, near_resonance=False, synchronised=True)))
    spring_run("s_F2b", 8.0, 0.3, f_y=0.16); cases.append(("s_F2b", "U* 8, f_y 0.16 (nearer f_St0)", dict(F2=False, synchronised=False)))
    spring_run("s_OA", 6.0, 0.4, cl_freq_mult=3.0); cases.append(("s_OA", "lift dominated by 3rd harmonic", dict(F1=False, F1_posthoc=True)))
    spring_run("s_uns1", 7.5, 0.15, growth_per_block=0.05); cases.append(("s_uns1", "not settled, A >= 0.1 all window", dict(settled=False, large_amplitude_branch=True)))
    spring_run("s_uns2", 7.5, 0.15, growth_per_block=0.05, dip=(150, 0.05)); cases.append(("s_uns2", "not settled, dips to 0.05", dict(settled=False, large_amplitude_branch=False)))
    for n, case, exp in cases:
        try:
            r = S.analyse(n)
            got = {k: r[k] for k in exp}
            check(T, case, exp, got, f"A* {r['A_star']:.4f}, energy {r['energy_ratio']:.4f}, f_cl/f_y {r['lift_over_motion_freq']:.4f}")
        except Exception as e:
            crash(T, case, exp, e)
    # ---- sweep-level onset / end ----
    T = "v0.2 sweep onset/end (analyze_spring.sweep)"
    Us = [3.0, 3.5, 4.0, 4.25, 4.5, 4.75, 5.0, 5.5, 6.0, 6.5, 7.0, 7.25, 7.5, 7.75, 8.0, 8.25, 8.5, 9.0]
    for case, lo, hi, exp in [("lock-in 4.75-7.75", 4.75, 7.75, ("PASS", "PASS", 4.75, 7.75)),
                              ("lock-in 5.5-8.75 -> onset outside band", 5.5, 9.0, ("FAIL", "FAIL", 5.5, 9.0)),
                              ("lock-in 4.25-8.5 (both exactly at band edges)", 4.25, 8.5, ("PASS", "PASS", 4.25, 8.5))]:
        clean()
        for u in Us:
            if lo <= u <= hi:
                spring_run(f"sw_us{u}", u, 0.4, f_y=1.0 / u * 1.0)
            else:
                spring_run(f"sw_us{u}", u, 0.02, f_y=0.1713, cl_amp=0.3)
        try:
            o = S.sweep("sw_us")
            fq, am = o["frequency_rule_amendment2"], o["original_amplitude_rule_section4"]
            got = (fq.get("benchmark"), am.get("benchmark"), fq.get("onset"), fq.get("end"))
            check(T, case, exp, got, "frequency-rule benchmark, amplitude-rule benchmark, onset, end")
        except Exception as e:
            crash(T, case, exp, e)


# =====================================================================================
# D. Settling calibration (report_settling_cal.py)
# =====================================================================================
def landau(Af, A0, sigma):
    return lambda t: Af / np.sqrt(1 + (Af**2 / A0**2 - 1) * np.exp(-2 * sigma * t))


def audit_settling():
    T = "settling calibration b rule (report_settling_cal.py)"
    for case, power, exp in [("t_s ~ m*^1 (linear)", 1, True), ("t_s ~ m*^2", 2, False)]:
        clean()
        lengths = {10: 500, 20: 800, 50: 1500, 100: 3000}
        pats = {10: "v02c_us{U}", 20: "v02m20_us{U}", 50: "v02cal_m50_us{U}", 100: "v02cal_m100_us{U}"}
        import analyze_spring as S
        for U in (5.0, 6.0, 7.0):
            for m, L in lengths.items():
                if m == 20 and U == 6.0:
                    continue
                sig = 0.06 * (10 / m) ** power
                spring_run(pats[m].format(U=U), U, 0.4, T=L, spt=20, mstar=m, A_t=landau(0.4, 1e-3, sig))
                S.analyse(pats[m].format(U=U))
        try:
            g = runpy.run_path(os.path.join(TMP, "src", "report_settling_cal.py"), run_name="audit")
            g["main"]()
            r = json.load(open(os.path.join(FIG, "settling_calibration.json")))
            fits = {U: r[f"Ustar_{U}"]["fit"] for U in ("5.0", "6.0", "7.0")}
            got = all(f and f["graded"] and f["linear_supported"] for f in fits.values())
            check(T, case, exp, bool(got), "b = " + ", ".join(f"{f['b']:.2f}" if f else "n/a" for f in fits.values()))
        except Exception as e:
            crash(T, case, exp, e)


# =====================================================================================
# E. Forced runs (analyze_forced.py) and v0.3 grading (report_v03.py)
# =====================================================================================
def forced_run(name, A, Ustar, Clv, Cly, extra=None, Cd=1.42, T=250.0, spt=50, drift=0.0):
    f = 1.0 / Ustar
    t = np.arange(int(T * spt)) / spt
    th = 2 * np.pi * f * t
    cl = (Clv * (1 + drift * t / T)) * np.cos(th) + Cly * np.sin(th)
    if extra:                       # (amplitude, frequency) of an unlocked shedding component
        cl = cl + extra[0] * np.sin(2 * np.pi * extra[1] * t + 0.3)
    d = os.path.join(RUNS, name)
    os.makedirs(d, exist_ok=True)
    np.savez(os.path.join(d, "timeseries.npz"), t_star=t + 1 / spt, Cl=cl, Cd=Cd + 0 * t, y_D=A * np.sin(th))
    wjson(os.path.join(d, "config.json"), dict(Re=100, D=20, shape="circle", steps_per_tstar=spt, tstar_end=T,
                                               forced=dict(A_star=A, f_star=f, Ustar=Ustar, ramp_cycles=3.0)))


def audit_forced():
    import analyze_forced as F
    T = "forced-run analysis (analyze_forced.analyse)"
    clean()
    forced_run("f_pure", 0.3, 6.0, 0.05, -0.2)
    r = F.analyse("f_pure")
    check(T, "recovers Cl_v 0.05, Cl_y -0.2", True,
          abs(r["Cl_v"] - 0.05) < 1e-3 and abs(r["Cl_y"] + 0.2) < 1e-3, f"Cl_v {r['Cl_v']:.5f}, Cl_y {r['Cl_y']:.5f}")
    check(T, "stationary pure signal -> settled", True, r["settled"])
    forced_run("f_drift", 0.3, 6.0, 0.2, -0.2, drift=0.2)
    check(T, "Cl_v drifting 20% over the run -> not settled", False, F.analyse("f_drift")["settled"])
    forced_run("f_unl", 0.01, 8.0, 0.002, 0.001, extra=(0.33, 0.17131))
    r = F.analyse("f_unl")
    check(T, "STATIONARY but with unlocked shedding at 0.1713 (forcing 0.125) -> should be settled",
          True, r["settled"], f"blocks {r['blocks_Clv_Cly']}")
    forced_run("f_unl2", 0.2, 7.5, 0.05, 0.1, extra=(0.15, 0.17131))
    r = F.analyse("f_unl2")
    check(T, "STATIONARY, A* 0.2, U* 7.5, weaker unlocked shedding 0.15 -> should be settled",
          True, r["settled"], f"blocks {r['blocks_Clv_Cly']}")
    check(T, "same signal: 20-cycle Cl_v within 0.005 of the true 0.05", True, abs(r["Cl_v"] - 0.05) < 0.005,
          f"Cl_v {r['Cl_v']:.4f} (true 0.05), Cl_y {r['Cl_y']:.4f} (true 0.1)")
    # T1 frequency estimator
    T = "v0.3 T1 (analyze_forced + report_v03)"
    import report_v03 as R
    for case, fs, Cd, exp in [("St exact, Cd exact", 0.17131, 1.4190, "PASS"),
                              ("St +0.45%", 0.17131 * 1.0045, 1.4190, "PASS"),
                              ("St +0.55%", 0.17131 * 1.0055, 1.4190, "FAIL"),
                              ("Cd +0.51%", 0.17131, 1.4190 * 1.0051, "FAIL")]:
        clean()
        forced_run("fm20_A0.01_U8", 0.01, 8.0, 0.001, 0.0005, extra=(0.33, fs), Cd=Cd)
        r = F.analyse("fm20_A0.01_U8")
        check(T, case, exp, R.grade_T1(r)["verdict"],
              f"refined {r['f_lift_dominant']:.5f}, plain FFT (pre-Amendment-1) {r['f_lift_dominant_plainFFT']:.5f}")
    T1plain = R.grade_T1(dict(r, f_lift_dominant=r["f_lift_dominant_plainFFT"], Cd_mean=1.4190))
    # show the pre-amendment estimator cannot pass an exact signal (the T1 flaw)
    clean()
    forced_run("fm20_A0.01_U8", 0.01, 8.0, 0.001, 0.0005, extra=(0.33, 0.17131), Cd=1.4190)
    r = F.analyse("fm20_A0.01_U8")
    check("v0.3 T1 as originally coded (plain FFT)", "exact St 0.17131 with the plain-FFT estimator", "PASS",
          R.grade_T1(dict(r, f_lift_dominant=r["f_lift_dominant_plainFFT"]))["verdict"],
          f"plain FFT gives {r['f_lift_dominant_plainFFT']:.5f} (bin spacing 1/160 = 0.00625): could not pass by design")
    # T2
    T = "v0.3 T2 (report_v03.grade_T2)"
    A, f = R.FREE[6.0]
    Uv = 6.0

    def cly_for(frel):
        fp = f * (1 + frel)
        return (1 - (fp * Uv) ** 2) * 4 * math.pi**2 * R.MSTAR * A / Uv**2
    for case, ratio, frel, exp in [("phase 0.099, freq exact", 0.099, 0.0, "PASS"), ("phase 0.101", 0.101, 0.0, "FAIL"),
                                   ("freq +1.9%", 0.0, 0.019, "PASS"), ("freq -2.1%", 0.0, -0.021, "FAIL")]:
        cy = cly_for(frel)
        cv = ratio * abs(cy) / math.sqrt(1 - ratio**2) if ratio else 0.0
        check(T, case, exp, R.grade_T2(dict(Cl_v=cv, Cl_y=cy, settled=True), Uv)["verdict"])
    # T3: synthetic map with a known zero crossing, through the real analysis + grader
    T = "v0.3 T3 (analyze_forced + report_v03.grade_T3)"
    for case, shift, exp in [("A0 = A_free", 0.0, "PASS"),
                             ("A0 = A_free + 0.9 tol", 0.9, "PASS"),
                             ("A0 = A_free + 1.1 tol", 1.1, "FAIL"),
                             ("A0 = A_free - 1.1 tol", -1.1, "FAIL"),
                             ("Cl_v < 0 at all amplitudes", None, "FAIL")]:
        clean()
        U = 6.0
        Af, fstar = R.FREE[U]
        tol = max(R.A_REL * Af, R.A_ABS)
        A0 = Af + (shift or 0) * tol
        cy_needed = lambda a: (1 - (fstar * U) ** 2) * 4 * math.pi**2 * R.MSTAR * a / U**2
        rows = []
        for a in R.AMPS:
            clv = 0.5 * (A0 - a) if shift is not None else -0.05 - 0.1 * a
            n = f"fm20_U{U}_A{a}"
            forced_run(n, a, 1 / fstar, clv, cy_needed(a))
            rows.append(F.analyse(n))
        g = R.grade_T3(rows, U)
        check(T, case, exp, g["verdict"], f"A0 {g.get('A0')}, f_rel {g.get('f_rel')}")


def audit_structure():
    T = "v0.2 integrator unit test (test_structure.py, as amended)"
    try:
        g = runpy.run_path(os.path.join(TMP, "src", "test_structure.py"), run_name="audit")
        check(T, "exact free vibration (self-test)", "PASS", g["res"]["overall"],
              "the test generates its own known answer; it passed on the real code (amended tolerance)")
    except Exception as e:
        crash(T, "self-test", "PASS", e)


def main():
    for fn in (audit_fixed, audit_square_angle_v011, audit_square_followup, audit_hand_graded,
               audit_gridstudy, audit_v012, audit_spring, audit_settling, audit_forced, audit_structure):
        try:
            fn()
        except Exception as e:
            ROWS.append(dict(test=fn.__name__, case="(whole block)", expected="run", ok=False,
                             got="CRASH: " + "".join(traceback.format_exception_only(type(e), e)).strip()))
    out = dict(n=len(ROWS), n_ok=sum(r["ok"] for r in ROWS), rows=ROWS, scratch="(temporary folder, path not recorded)")
    json.dump(out, open(os.path.join(REPO, "figures", "rule_audit.json"), "w"), indent=2, default=str)
    for r in ROWS:
        print(("ok  " if r["ok"] else "XX  ") + f"[{r['test']}] {r['case']}: expected {r['expected']}, got {r['got']}"
              + (f"   ({r['note']})" if r.get("note") else ""))
    print(f"\n{out['n_ok']} / {out['n']} cases return the expected verdict")


if __name__ == "__main__":
    main()
