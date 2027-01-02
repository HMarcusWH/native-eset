"""Run fixed, nonpromoting strong-field benchmarks. No holdouts or provider calls."""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import math
from pathlib import Path
import platform

import numpy
import scipy

from native_eset.evidence.receipts import canonical_json, digest_bytes, source_tree_digest, write_immutable
from native_eset.strong_field.collapse import ContractingFluid, Echo, contract, echo_history
from native_eset.strong_field.comparison import campaign_spec, run_campaign
from native_eset.strong_field.diagnostics import (
    focusing, gr_threshold_control, kerr_probe, radiation_difference, stress_and_lapse,
    transverse_length, wave_beam,
)
from native_eset.strong_field.transport import historical_gate, native_gate, weyl_diagnostics


def contraction(fluid, settings):
    fluids = []
    for n in settings["fluid_grids"]:
        history = contract(fluid, settings["end"], n)
        errors = {key: max(abs(row[key]) for row in history)
                  for key in ("constraint", "work_balance", "entropy_balance", "scaled_full_residual")}
        fluids.append(dict(steps=n, last=history[-1], max_abs=errors,
                           speed_screen_all=all(row["speed_screen"] for row in history)))
    control = contract(replace(fluid, cm2=0), settings["end"], settings["fluid_grids"][-1])[-1]
    errors = fluids[-1]["max_abs"]
    if (max(errors.values()) > 1e-9 or not fluids[-1]["speed_screen_all"]
            or abs(control["energy"]/math.exp(8)-1) > 1e-12):
        raise ArithmeticError("toy conservation, speed or control regression")
    return dict(model=asdict(fluid), convergence=fluids, perfect_fluid_control=control)


def report():
    echo = Echo()
    fluid = ContractingFluid()
    settings = dict(
        echo=asdict(echo), cycles=6, echo_grids=[256, 512, 1024],
        fluid=asdict(fluid), end=2, fluid_grids=[64, 128, 256],
        conventions="8piG=c=1, -+++, material proper time, dimensionless reference scales",
        identity="SF-DIAGNOSTICS-2", comparison=campaign_spec(),
        numpy=numpy.__version__, scipy=scipy.__version__,
        source_sha256={
            "SF-V134": "b6ad734f9ea75c5708e883b9f098fb317359f046aa72fbbcd2892b8e2bf78836",
            "V172": "9ce8b93036fb145a18666d4d54f74b90141faf1849ab33e5dbbab12e989b43d4",
            "SF-VACUUM-V": "0f9a159b0a8a2e9347d2d63d9fa7a8c67dd991b41e454b8a65793597d9163d01",
        },
        code=source_tree_digest(), runner=digest_bytes(Path(__file__).read_bytes()),
        python=platform.python_version(), system=platform.platform(),
        command="python tools/strong_field.py",
    )
    echoes = [echo_history(echo, settings["cycles"], n) for n in settings["echo_grids"]]
    isotropic = contraction(fluid, settings)
    shearing = contraction(replace(fluid, shear0=(.2, -.2, 0.)), settings)
    run_id = digest_bytes(canonical_json(settings))
    comparison = run_campaign(run_id)
    return dict(
        run_id=run_id, settings=settings, matched_echo=comparison,
        scope="NON_CANONICAL_PROPOSALS", physical_provider_admitted=False,
        historical="V134_EVEN_TRUNCATED", prescribed_full="V172_14_QUADRATURE_DUAL_TOY",
        echo_convergence=[row[-1] for row in echoes], echoes=echoes[-1],
        growing_modulus=echo_history(replace(echo, growth=echo.nu/2), 6, 1024)[-1],
        coupled_toy="BIANCHI_I_FLUID_1", isotropic=isotropic, shearing=shearing,
        cancellation=dict(**weyl_diagnostics(1, 1, 1), historical=historical_gate(0, 1),
                          native_zero_dual=native_gate(0, 0, 1), native_nonzero_dual=native_gate(0, 16, 1)),
        material_example=stress_and_lapse(1, .2, .01, -.1),
        optical_example=focusing(theta=-1, shear2=.2, vorticity2=0, ric_nn=.1, div_acceleration=1,
                                 expansion=-1, optical_shear2=.5, ric_kk=.01, pi=.01, n_dot_k=-1),
        probes=[kerr_probe(1, spin, 3, angle, 1, 10, 1)
                for spin in (0, .9, .999) for angle in (0, .5, 1)],
        synthetic_news=radiation_difference([0, 1, 2], [0, 0, 0], [0, .1, 0]),
        gr_controls=dict(role="EXTERNAL_REFERENCE_CONTROL_ONLY",
                         beam=[wave_beam(2.0**(-k)) for k in (0, 4, 8, 12)],
                         thresholds=[gr_threshold_control(b, 1, 2) for b in (0, 1, 1.5, 2, 3)],
                         finite_length_example=transverse_length(1, 7, 2, 1.5)),
        open=["active principal symbol, constraints and boundary problem",
              "inhomogeneous wave backreaction and full return spectrum",
              "causal geodesic completeness and extension uniqueness",
              "physical outgoing radiation, null infinity, concealment and exterior tolerances"],
    )


def verify(path: Path) -> str:
    """Compare every byte with a new run under the fixed specification."""
    payload = canonical_json(report())
    if path.read_bytes() != payload:
        raise ValueError("strong-field receipt differs from fresh execution")
    return digest_bytes(payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        print("STRONG_FIELD_DIAGNOSTICS_REPLAY_ONLY", verify(args.verify))
    else:
        payload = canonical_json(report())
        if args.out:
            write_immutable(args.out, payload)
        else:
            print(payload.decode(), end="")
