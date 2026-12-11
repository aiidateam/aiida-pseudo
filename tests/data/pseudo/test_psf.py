"""Tests for the :py:`~aiida_pseudo.data.pseudo.psf` module."""
import io
import pathlib

import pytest
from aiida.common.exceptions import ModificationNotAllowed
from aiida_pseudo.data.pseudo import PsfData
from aiida_pseudo.data.pseudo.psf import parse_element, parse_z_valence


@pytest.mark.parametrize(
    ('string', 'element'),
    [
        (b'c other\n', 'C'),
        (b'C other\n', 'C'),
        (b' C other\n', 'C'),
        (b'ca other\n', 'Ca'),
        (b'Ca other\n', 'Ca'),
        (b' Ca other\n', 'Ca'),
    ],
)
def test_parse_element(string, element):
    """Test the `parse_element` method."""
    assert parse_element(io.BytesIO(string)) == element


@pytest.fixture
def source(request, filepath_pseudos):
    """Return a pseudopotential, eiter as ``str``, ``Path`` or ``io.BytesIO``."""
    filepath_pseudo = filepath_pseudos(entry_point='psf') / 'Ar.psf'

    if request.param is str:
        return str(filepath_pseudo)

    if request.param is pathlib.Path:
        return filepath_pseudo

    return io.BytesIO(filepath_pseudo.read_bytes())


@pytest.mark.parametrize('source', (io.BytesIO, str, pathlib.Path), indirect=True)
def test_constructor_source_types(source):
    """Test the constructor accept the various types."""
    pseudo = PsfData(source)
    assert isinstance(pseudo, PsfData)
    assert not pseudo.is_stored


def test_constructor(filepath_pseudos):
    """Test the constructor."""
    for filepath in filepath_pseudos('psf').iterdir():
        with filepath.open('rb') as handle:
            pseudo = PsfData(handle, filename=filepath.name)
            assert isinstance(pseudo, PsfData)
            assert not pseudo.is_stored
            assert pseudo.element == filepath.name.split('.')[0]


@pytest.mark.usefixtures('aiida_profile_clean')
def test_set_file(filepath_pseudos, get_pseudo_potential_data):
    """Test the `PsfData.set_file` method.

    This method allows to change the file, as long as the node has not been stored yet. We need to verify that all the
    information, such as attributes are commensurate when it is stored.
    """
    pseudo = get_pseudo_potential_data(element='Ar', entry_point='psf')
    assert pseudo.element == 'Ar'
    assert pseudo.z_valence == 8

    with (filepath_pseudos('psf') / 'He.psf').open('rb') as handle:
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
        (
            b'Ar  ca nrl nc\nATM3\n3s 2.00/3p 6.00/\n  4  0 1000 0.1E-03 0.125E-01 8.00000000000\n',
            8,
        ),
        (
            b'He  ca nrl nc\nATM3\n1s 2.00/\n  4  0 1000 0.1E-03 0.125E-01 2\n',
            2,
        ),
        (
            b'Fe  pb rel pcec\nATM3\n4s 2.00r/3d 6.00r/\n  4  3 1123 0.95E-04 0.125E-01 8.0E+00\n',
            8,
        ),
    ),
)
def test_parse_z_valence(content, expected):
    """Test the ``parse_z_valence`` function."""
    assert parse_z_valence(io.BytesIO(content)) == expected


@pytest.mark.parametrize(
    ('content', 'match'),
    (
        (b'Ar  ca nrl nc\n', r'could not parse the Z valence from the PSF content\.'),
        (
            b'Ar  ca nrl nc\nATM3\n3s 2.00/\n  4  0 1000 0.1E-03\n',
            r'could not parse the Z valence from the PSF content\.',
        ),
        (
            b'Ar  ca nrl nc\nATM3\n3s 2.00/\n  4  0 1000 0.1E-03 0.125E-01 invalid\n',
            r'is not a valid number\.',
        ),
        (
            b'Ar  ca nrl nc\nATM3\n3s 2.00/\n  4  0 1000 0.1E-03 0.125E-01 8.5\n',
            r'is not an integer\.',
        ),
    ),
)
def test_parse_z_valence_invalid(content, match):
    """Test ``parse_z_valence`` raises ``ValueError`` on malformed input."""
    with pytest.raises(ValueError, match=match):
        parse_z_valence(io.BytesIO(content))


@pytest.mark.parametrize('value', (-1, 1.5, '8', True))
def test_z_valence_setter_invalid(get_pseudo_potential_data, value):
    """Test ``PsfData.z_valence`` rejects invalid values."""
    pseudo = get_pseudo_potential_data(element='Ar', entry_point='psf')
    with pytest.raises(ValueError, match=r'is not a positive integer'):
        pseudo.z_valence = value
