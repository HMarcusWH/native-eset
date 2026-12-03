"""Declared backend capabilities. Nothing in this file grants provider admission."""
from __future__ import annotations
from dataclasses import dataclass
from types import MappingProxyType


class UnsupportedCapability(RuntimeError):
    pass


@dataclass(frozen=True)
class Capability:
    backend_id: str
    theory_id: str
    executable: bool
    observables: tuple[str, ...]
    model_role: str


CAPABILITIES = MappingProxyType({
    "external-gr-lcdm-control": Capability("external-gr-lcdm-control", "GR_LCDM_REFERENCE", True,
                                            ("E_of_z", "chi_dimensionless_of_z"), "EXTERNAL_REFERENCE_CONTROL_ONLY"),
    "legacy-june-eset3-4": Capability("legacy-june-eset3-4", "HISTORICAL_ESET3_4", False, (), "ARCHIVE_RECOVERY_PENDING"),
    "legacy-hist001-j2141-seta": Capability("legacy-hist001-j2141-seta",
        "LEGACY_ESET3_DM_A_FITTED_STRUCTURED_PROJECTION", True,
        ("historical_rotation_lensing_regression", "historical_setA_portability"),
        "HIST001_FITTED_HISTORICAL_REGRESSION_ONLY_NOT_PHYSICAL_PROVIDER"),
    "legacy-june-gd-variable-f": Capability("legacy-june-gd-variable-f", "HISTORICAL_VARIABLE_F", True,
        ("historical_gd_background_regression",), "HIST002_GD_HISTORICAL_REGRESSION_ONLY_NOT_PHYSICAL_PROVIDER"),
    "native-v1.7.2-one-map": Capability("native-v1.7.2-one-map", "NATIVE_ESET_V172", True,
        ("p1r_frozen_internal_background_regression",), "P1R_INTERNAL_BACKGROUND_REGRESSION_ONLY_NOT_PHYSICAL_PROVIDER"),
    "native-v1.7.2-one-map-lower-baryon-successor": Capability(
        "native-v1.7.2-one-map-lower-baryon-successor", "NATIVE_ESET_V172", True,
        ("p1r_successor_internal_background_execution",),
        "P1R_SUCCESSOR_SOURCE_DERIVED_INTERNAL_EXECUTION_ONLY_NOT_PHYSICAL_PROVIDER"),
    "native-bg8-primat-r31-internal": Capability(
        "native-bg8-primat-r31-internal", "NATIVE_ESET_V172", True,
        ("bg8_source_native_internal_composition_and_response",),
        "BG8_SOURCE_DERIVED_INTERNAL_EXECUTION_ONLY_NOT_PHYSICAL_PROVIDER"),
    "native-p2-hyrec2-r34-internal": Capability(
        "native-p2-hyrec2-r34-internal", "NATIVE_ESET_V172", True,
        ("p2_source_native_internal_recombination_visibility",),
        "P2_SOURCE_DERIVED_INTERNAL_EXECUTION_ONLY_NOT_PHYSICAL_PROVIDER"),
    "native-p1r-background-formulation-audit": Capability(
        "native-p1r-background-formulation-audit", "NATIVE_ESET_V172", True,
        ("p1r_replacement_independent_numeric_audit",), "INDEPENDENT_NUMERICAL_FORMULATION_AUDIT_ONLY_NO_PHYSICAL_OUTPUT_ADMISSION"),
    "native-p1r-background-correction-candidate": Capability(
        "native-p1r-background-correction-candidate", "NATIVE_ESET_V172", True,
        ("p1r_background_correction_candidate",), "REPLACEMENT_BACKGROUND_CANDIDATE_ONLY_NO_PHYSICAL_OUTPUT_ADMISSION"),
    "native-p1r-fresh-background-diagnostic": Capability(
        "native-p1r-fresh-background-diagnostic", "NATIVE_ESET_V172", True,
        ("p1r_fresh_background_geometry_diagnostic",), "FRESH_FIXED_NATIVE_BACKGROUND_DIAGNOSTIC_ONLY_NOT_PHYSICAL_PROVIDER"),
    "native-round16-admitted-archive": Capability(
        "native-round16-admitted-archive", "NATIVE_ESET_V172", True,
        ("round16_admitted_background_archive_reexport",), "ROUND16_EXACT_ARCHIVED_BACKGROUND_PRODUCTS_ONLY"),
    "external-class-v3.3.4-reference": Capability(
        "external-class-v3.3.4-reference", "GR_LCDM_REFERENCE", True,
        ("class_gr_reference_background_thermodynamics_spectra",),
        "EXTERNAL_CLASS_GR_REFERENCE_ONLY_NOT_ESET_PROVIDER"),
})


def require_capability(backend_id: str, theory_id: str, observable: str) -> Capability:
    if backend_id not in CAPABILITIES:
        raise UnsupportedCapability(f"unknown backend {backend_id}; no discovery-by-name fallback")
    cap = CAPABILITIES[backend_id]
    if not cap.executable:
        raise UnsupportedCapability(f"backend {backend_id} not implemented; physics import required")
    if cap.theory_id != theory_id or observable not in cap.observables:
        raise UnsupportedCapability("wrong theory/observable for this backend; no cross-model inference")
    return cap
