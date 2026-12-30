import pytest

from quicklabel.versions import version_parts


@pytest.mark.parametrize("raw, display, prerelease", [
    ("1.0.0b1", "1.0.0-beta.1", True),
    ("1.0.0b12", "1.0.0-beta.12", True),
    ("1.0.0rc1", "1.0.0-rc.1", True),
    ("1.0.0", "1.0.0", False),
])
def test_version_formats(raw, display, prerelease):
    assert version_parts(raw) == (display, (1, 0, 0, 0), prerelease)


@pytest.mark.parametrize("invalid", ["1.0", "1.0.0b", "65536.0.0"])
def test_invalid_version(invalid):
    with pytest.raises(ValueError):
        version_parts(invalid)
