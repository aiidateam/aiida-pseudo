"""Tests for the :py:`~aiida_pseudo.data.pseudo.jthxml` module."""
import io
import pathlib

import pytest
from aiida.common.exceptions import ModificationNotAllowed
from aiida_pseudo.data.pseudo import JthXmlData
from aiida_pseudo.data.pseudo.jthxml import parse_z_valence


@pytest.fixture
def source(request, filepath_pseudos):
    """Return a pseudopotential, eiter as ``str``, ``Path`` or ``io.BytesIO``."""
    filepath_pseudo = filepath_pseudos(entry_point='jthxml') / 'Ar.jthxml'

    if request.param is str:
        return str(filepath_pseudo)

    if request.param is pathlib.Path:
        return filepath_pseudo

    return io.BytesIO(filepath_pseudo.read_bytes())


@pytest.mark.parametrize('source', (io.BytesIO, str, pathlib.Path), indirect=True)
def test_constructor_source_types(source):
    """Test the constructor accept the various types."""
    pseudo = JthXmlData(source)
    assert isinstance(pseudo, JthXmlData)
    assert not pseudo.is_stored


def test_constructor(filepath_pseudos):
    """Test the constructor."""
    for filepath in filepath_pseudos('jthxml').iterdir():
        with filepath.open('rb') as handle:
            pseudo = JthXmlData(handle, filename=filepath.name)
            assert isinstance(pseudo, JthXmlData)
            assert not pseudo.is_stored
            assert pseudo.element == filepath.name.split('.')[0]


@pytest.mark.usefixtures('aiida_profile_clean')
def test_set_file(filepath_pseudos, get_pseudo_potential_data):
    """Test the `JthXmlData.set_file` method.

    This method allows to change the file, as long as the node has not been stored yet. We need to verify that all the
    information, such as attributes are commensurate when it is stored.
    """
    pseudo = get_pseudo_potential_data(element='Ar', entry_point='jthxml')
    assert pseudo.element == 'Ar'
    assert pseudo.z_valence == 8

    with (filepath_pseudos('jthxml') / 'He.jthxml').open('rb') as handle:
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
            (
                b'<?xml version="1.0"?><paw_dataset>'
                b'<atom symbol="Ar" Z="18.00" core="10.00" valence="8.00"/></paw_dataset>'
            ),
            8,
        ),
        (b'<?xml version="1.0"?><paw_dataset><atom symbol="He" Z="2" core="0" valence="2"/></paw_dataset>', 2),
        (b'<?xml version="1.0"?><paw_dataset><atom symbol="Fe" Z="26" core="10" valence="1.6E+01"/></paw_dataset>', 16),
    ),
)
def test_parse_z_valence(content, expected):
    """Test the ``parse_z_valence`` function."""
    assert parse_z_valence(io.BytesIO(content)) == expected


@pytest.mark.parametrize(
    ('content', 'match'),
    (
        (b'<?xml version="1.0"?><paw_dataset></paw_dataset>', r'could not parse the Z valence from the XML content'),
        (
            b'<?xml version="1.0"?><paw_dataset><atom symbol="Ar" Z="18.00"/></paw_dataset>',
            r'could not parse the Z valence from the XML content',
        ),
        (
            b'<?xml version="1.0"?><paw_dataset><atom symbol="Ar" valence="invalid"/></paw_dataset>',
            r'is not a valid number\.',
        ),
        (
            b'<?xml version="1.0"?><paw_dataset><atom symbol="Ar" valence="8.5"/></paw_dataset>',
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
    """Test ``JthXmlData.z_valence`` rejects invalid values."""
    pseudo = get_pseudo_potential_data(element='Ar', entry_point='jthxml')
    with pytest.raises(ValueError, match=r'is not a positive integer'):
        pseudo.z_valence = value
