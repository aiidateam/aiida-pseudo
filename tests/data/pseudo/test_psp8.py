"""Tests for the :py:`~aiida_pseudo.data.pseudo.psp8` module."""
import io
import pathlib

import pytest
from aiida.common.exceptions import ModificationNotAllowed
from aiida_pseudo.data.pseudo import Psp8Data
from aiida_pseudo.data.pseudo.psp8 import parse_z_valence


@pytest.fixture
def source(request, filepath_pseudos):
    """Return a pseudopotential, eiter as ``str``, ``Path`` or ``io.BytesIO``."""
    filepath_pseudo = filepath_pseudos(entry_point='psp8') / 'Ar.psp8'

    if request.param is str:
        return str(filepath_pseudo)

    if request.param is pathlib.Path:
        return filepath_pseudo

    return io.BytesIO(filepath_pseudo.read_bytes())


@pytest.mark.parametrize('source', (io.BytesIO, str, pathlib.Path), indirect=True)
def test_constructor_source_types(source):
    """Test the constructor accept the various types."""
    pseudo = Psp8Data(source)
    assert isinstance(pseudo, Psp8Data)
    assert not pseudo.is_stored


def test_constructor(filepath_pseudos):
    """Test the constructor."""
    for filepath in filepath_pseudos('psp8').iterdir():
        with filepath.open('rb') as handle:
            pseudo = Psp8Data(handle, filename=filepath.name)
            assert isinstance(pseudo, Psp8Data)
            assert not pseudo.is_stored
            assert pseudo.element == filepath.name.split('.')[0]


@pytest.mark.usefixtures('aiida_profile_clean')
def test_set_file(filepath_pseudos, get_pseudo_potential_data):
    """Test the `Psp8Data.set_file` method.

    This method allows to change the file, as long as the node has not been stored yet. We need to verify that all the
    information, such as attributes are commensurate when it is stored.
    """
    pseudo = get_pseudo_potential_data(element='Ar', entry_point='psp8')
    assert pseudo.element == 'Ar'
    assert pseudo.z_valence == 8

    with (filepath_pseudos('psp8') / 'He.psp8').open('rb') as handle:
        pseudo.set_file(handle)
        assert pseudo.element == 'He'
        assert pseudo.z_valence == 2

        pseudo.store()
        assert pseudo.element == 'He'
        assert pseudo.z_valence == 2

        with pytest.raises(ModificationNotAllowed):
            pseudo.set_file(handle)


@pytest.mark.parametrize(
    ('content', 'expected'),
    (
        (b'Ar header\n18.0000 8.0000 180423 zatom,zion,pspd\n', 8),
        (b'He header\n2.0 2 180423\n', 2),
        (b'Fe header\n26.0000 1.60E+01 180423\n', 16),
    ),
)
def test_parse_z_valence(content, expected):
    """Test the ``parse_z_valence`` function."""
    assert parse_z_valence(io.BytesIO(content)) == expected


@pytest.mark.parametrize(
    ('content', 'match'),
    (
        (b'Ar header only\n', r'could not parse the Z valence from the Psp8 content\.'),
        (b'Ar header\n18.0000\n', r'could not parse the Z valence from the Psp8 content\.'),
        (b'Ar header\n18.0000 invalid 180423\n', r'is not a valid number\.'),
        (b'Ar header\n18.0000 8.5 180423\n', r'is not an integer\.'),
    ),
)
def test_parse_z_valence_invalid(content, match):
    """Test ``parse_z_valence`` raises ``ValueError`` on malformed input."""
    with pytest.raises(ValueError, match=match):
        parse_z_valence(io.BytesIO(content))


@pytest.mark.parametrize('value', (-1, 1.5, '8', True))
def test_z_valence_setter_invalid(get_pseudo_potential_data, value):
    """Test ``Psp8Data.z_valence`` rejects invalid values."""
    pseudo = get_pseudo_potential_data(element='Ar', entry_point='psp8')
    with pytest.raises(ValueError, match=r'is not a positive integer'):
        pseudo.z_valence = value
