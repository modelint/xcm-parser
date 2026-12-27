""" test_descriptions.py - verify that optional informal descriptions are parsed """

import re
import pytest
from pathlib import Path
from xcm_parser.class_model_parser import ClassModelParser
from xcm_parser.exceptions import ModelParseError

HEADER = "domain Test, T\nsubsystem Main, MAIN 1-99\n"
BINARY = "    R1\n    drives, 1 A\n    is driven by, 1c B\n    B.A ID -> A.ID\n"
GEN = "    R2\n    A +\n        B\n        C\n    <subclass>.ID -> A.ID\n"
ORDINAL = "    OR3\n    above / below, A\n    ID : I\n"


def parse(tmp_path, text):
    path = tmp_path / "test.xcm"
    path.write_text(HEADER + text, encoding='utf-8')
    return ClassModelParser.parse_file(file_input=path, debug=False)


def without_descriptions(item):
    """Recursively strip all description keys"""
    if isinstance(item, dict):
        return {k: without_descriptions(v) for k, v in item.items() if not k.startswith(('description', 'id_description'))}
    if type(item) is not str and hasattr(item, '__iter__') and not isinstance(item, tuple):
        return [without_descriptions(i) for i in item]
    return item


def test_described_model():
    path = Path(__file__).parent / "models/ego_descriptions.xcm"
    result = ClassModelParser.parse_file(file_input=path, debug=False)
    adl = result.classes[0]
    assert adl['description'].startswith("The Driving Lane currently")
    assert adl['description'].endswith("at any given point in time.")
    assert adl['id_description'].startswith("Since there can exist")
    attrs = {a['name']: a for a in adl['attributes']}
    assert {n for n, a in attrs.items() if 'description' in a} == \
        {'Inner division traversable', 'Outer division traversable'}
    assert attrs['Inner division traversable']['default_value'] == 'false'
    assert attrs['Inner division traversable']['description'].endswith("is True, otherwise, false.")
    assert [r['rnum'] for r in result.rels if 'description' in r] == ['R150', 'R152', 'R157']
    r150 = result.rels[0]['description']
    assert len(r150.split('\n\n')) == 4  # Paragraphs preserved
    assert '“Highway 1”' in r150
    assert not any(line.startswith(' ') for line in r150.splitlines())  # Indentation removed


def test_described_model_images():
    path = Path(__file__).parent / "models/ego_descriptions.xcm"
    result = ClassModelParser.parse_file(file_input=path, debug=False)
    images = {i.get('rnum', i.get('name')): i['description_images']
              for i in [*result.classes, *result.rels] if 'description_images' in i}
    assert images == {
        'Lane Change Behavior Specification': ['images/lane-change-behavior-specification-10.png'],
        'R152': ['images/R152-10.png'],
        'R157': ['images/R157-10.png'],
    }
    r152 = next(r for r in result.rels if r['rnum'] == 'R152')
    assert '\n\n<images/R152-10.png>\n\n' in r152['description']  # Position is marked in the text


def test_descriptions_only_add_keys(tmp_path):
    """Removing the descriptions from the text yields the same parse, but without the description keys"""
    text = (Path(__file__).parent / "models/ego_descriptions.xcm").read_text(encoding='utf-8')
    described = parse(tmp_path, text[text.index("class Active"):])
    bare_text = re.sub(r"^description\n.*?(?=^attributes\n)", "", text, flags=re.M | re.S)
    bare_text = re.sub(r"^    --\n.*?^    --\n", "", bare_text, flags=re.M | re.S)
    bare = parse(tmp_path, bare_text[bare_text.index("class Active"):])
    assert 'description' not in str(bare)
    assert without_descriptions(described.classes) == without_descriptions(bare.classes)
    assert without_descriptions(described.rels) == list(bare.rels)


@pytest.mark.parametrize("rel", [BINARY, GEN, ORDINAL])
def test_each_relationship_type(tmp_path, rel):
    text = f"class A\nattributes\n    ID : ID {{I}}\n--\nrelationships\n{rel}"
    result = parse(tmp_path, text + "    --\n    Why it matters\n    --\n--\n" + BINARY + "--\n")
    assert result.rels[0]['description'] == "Why it matters"
    assert 'description' not in result.rels[1]


@pytest.mark.parametrize("sections, expected", [
    ("description\nD\n", {'description': 'D'}),
    ("identifiers\nN\n", {'id_description': 'N'}),
    ("ee SIO\ndescription\nD\nidentifiers\nN\n", {'ee': 'SIO', 'description': 'D', 'id_description': 'N'}),
    ("description\n\n", {}),
    ("description\nattributes of interest, see https://modelint.com\n    // note to self\nmore\n",
     {'description': 'attributes of interest, see https://modelint.com\nmore'}),
    ("description\n<a.png>\ntext\n<other/My pic.JPG>  // comment\n<./c.png>\nidentifiers\n<b.svg>\n",
     {'description': '<images/a.png>\ntext\n<other/My pic.JPG>\n<./c.png>',
      'description_images': ['images/a.png', 'other/My pic.JPG', './c.png'],
      'id_description': '<images/b.svg>', 'id_description_images': ['images/b.svg']}),
    ("description\nInline <a.png> and\n<subclass>\n<https://x.com/a.png>\n",
     {'description': 'Inline <a.png> and\n<subclass>\n<https://x.com/a.png>'}),
])
def test_class_sections(tmp_path, sections, expected):
    c = parse(tmp_path, f"class A\n{sections}attributes\n    ID : ID {{I}}\n--\n").classes[0]
    assert {k: v for k, v in c.items() if k not in ('name', 'attributes')} == expected


@pytest.mark.parametrize("text", [
    "class A\nattributes\n    ID : ID {I}\n    --\n    No closing divider\n--\n",
    "class A\ndescription\nNo attributes\n--\n",
])
def test_unterminated_description(tmp_path, text):
    """A missing divider or section must not silently consume the next class"""
    with pytest.raises(ModelParseError):
        parse(tmp_path, text + "class B\nattributes\n    ID : ID {I}\n    --\n    Fine\n    --\n--\n")
