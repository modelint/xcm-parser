# Embedded descriptions and the 0.4.0 release

Session notes, December 27, 2026

## Summary

`xcm-parser` 0.4.0 is on PyPI. An xcm file can now include informal descriptions of classes, identifiers,
attributes and relationships, and those descriptions can reference image files. Everything is optional, and a model
without descriptions produces the same parser output as before.

The syntax is documented on the wiki's [Descriptions](https://github.com/modelint/xcm-parser/wiki/Descriptions) page and in the
xcm Claude skill (`~/.claude/skills/xcm/SKILL.md`), so it isn't repeated here.

## Design decisions

- **New keys only.** Descriptions are extra keys in the existing dictionaries, present only when there is text:
  `description` on classes, attributes and relationships, and `id_description` on classes. Downstream tools look records up by
  key, so they ignore keys they don't know about.
- **`id_description`, not `identifiers`.** This avoids confusion with the actual identifiers, which are still defined by `I` tags.
- **Image paths are resolved by the parser.** `<a.png>` becomes `images/a.png`, relative to the xcm file. A reference that
  includes a folder is left as written. Downstream tools don't need to know about the `images` convention.
- **Image references stay in the text** to mark their position, using the same path that is listed in `description_images`
  or `id_description_images`.
- **Missing delimiters are errors.** Description text stops at an unindented `--`, so a forgotten divider or `attributes` line
  can't swallow the next class.
- **Files are always read as UTF-8,** since descriptions are likely to contain curly quotes.

## How it was checked

- 120 xcm files from the PyCharm projects were parsed before and after descriptions were added. The only result that changed was
  the ego example, which had descriptions the old parser rejected. The 8 older files that failed before still fail with the
  same errors.
- All 22 tests pass. The new ones are in `tests/test_descriptions.py`, using `tests/models/ego_descriptions.xcm`.
- 0.4.0 was installed from PyPI into a clean environment and parsed the ego example.
- `xuml-populate` built an identical database from the driving class models with and without the ego descriptions. This used
  scratch copies with the R180 typo fixed and the state machines left out. The comparison needs a fixed `PYTHONHASHSEED`,
  because element numbering otherwise varies from run to run.

## Repository state

| Where | State |
|---|---|
| `xcm-parser` | `main` and tag `v0.4.0` are at the release commit `dc1f8b4`. `refine` is one commit ahead with `95a20ef` (R180 typo in the two ego files), not pushed. These notes are not committed. |
| Wiki | Pushed and in sync with GitHub |
| xcm skill | Updated. It is not under version control. |
| `xuml-populate` | Its environment has the published 0.4.0, not an editable install. `255295a` (requires `xcm-parser>=0.4.0`) is committed on `refine`, not pushed. |

`95a20ef` doesn't need a release, because neither file is in the installed package.

## Loose ends for the parser

1. **Nothing uses the descriptions yet.** `xuml-populate` ignores them, so they don't reach the metamodel database. `wikigen` is a
   natural first user, since it already generates a page per class and relationship from the parser output.
2. **Other environments have older parsers** that reject described models. When checked: Flatland312 (0.3.8),
   ModelExecution313, ModelDebugger313 and make-xuml-repo-py313 (0.3.6), wikigen (0.3.5), DrivingMBSE and
   mi_opensafety_mbse (0.3.3). Upgrade each one before giving it a described model. Those projects' `pyproject.toml` files
   may also need `xcm-parser>=0.4.0`.
3. **Flatland hasn't been run on a described model.** Its code reads records by key, so it should work, but that is from
   reading the code only.
4. **The parser doesn't check that image files exist.** A misspelled name goes through silently. Either the parser could log a
   warning, or the tool that uses the images could catch it.
5. **An image name in mid-line is ordinary text,** as is one with an unrecognized extension. Neither gives a warning, so the
   mistake shows up only as a missing image.
6. **Description text has no defined markup.** Line breaks are preserved as typed. Whether a tool should reflow lines, or treat
   `_text_` as emphasis (the ego model does this once), is undecided.
7. **There is no way to describe a subsystem or domain.** Only classes, identifiers, attributes and relationships are covered.
8. **`ee` is not documented on the wiki.** It appears in the class grammar excerpt with no explanation. If used, it goes before
   `description`.
9. **The README doesn't mention descriptions.** The PyPI page only picks up a README change with a new release.
10. **The wiki examples are invented.** Statements such as "We do not model a Shaft shared by more than one Cabin" were written for
    illustration and should be checked against the real elevator model.
11. **`ego_lane_change_elements.png` isn't referenced** by the ego model, though it is in the `images` folder.

## Handoff to xuml-populate

The full `driving` system does not populate yet. The causes are in the state models, not the parser or the descriptions.
Paths are under `input/driving/vehicle-guidance/ego`.

- **Fixed, not committed:** the R180 attribute name in `class-model/ego.xcm:280`, and an extra space before a comma in
  `state-machines/evtrav.xsm:30`. The ego descriptions, images and layout moves there are uncommitted too.
- **`state-machines/mlm.xsm:60`:** the action language parser stops at `/R157/EVTRAV.LCS  // In a future...`. Not diagnosed. The
  trailing comment is one suspect.
- **`state-machines/evtrav.xsm:40`:** the transition goes to `Reject lane change`, a state that doesn't exist. Either add the
  state or change the target. The event name `Invalid taget lane` also looks like a typo for "target".
- **Warning:** the default value on the derived attribute `/Inner division traversable` is ignored.
- More problems could turn up once these are fixed.
- `pytest` isn't installed in the `xuml-populate` environment, so its test suite has not been run against 0.4.0.

To test unreleased parser changes there, switch to an editable install:

    /Users/starr/SDEV/Environments/xuml-populate/bin/python -m pip install -e /Users/starr/SDEV/Python/PyCharm/xcm-parser

Then check that `xcm_parser.__file__` is under `PyCharm/xcm-parser/src`, since the version number alone may not tell you.
