import pytest
from native_eset.backends.legacy_june import LegacyJuneBackend
from native_eset.backends.v172 import NativeV172Backend, P1RIntegrityError
from native_eset.identity import ScientificIdentity


def test_unimported_physics_cannot_be_executed():
    x = ScientificIdentity("TEST_ONLY", "a"*64, "A","B","C")
    with pytest.raises(NotImplementedError):
        LegacyJuneBackend().solve(x)
    with pytest.raises(P1RIntegrityError, match="explicit exact external VC1 archive required"):
        NativeV172Backend().solve(x)
