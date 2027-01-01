"""Tests for AI/debug bundle generation."""

import json
from pathlib import Path

from tiacad_core.debug_bundle import (
    create_debug_bundle,
    default_debug_bundle_dir,
)


def test_default_debug_bundle_dir_uses_input_stem(tmp_path):
    input_file = tmp_path / "hanger.tiacad"
    input_file.write_text("a = 1\n", encoding="utf-8")

    bundle_dir = default_debug_bundle_dir(input_file)

    assert bundle_dir == tmp_path / "hanger.tiacad-debug"


def test_create_debug_bundle_writes_expected_artifacts(tmp_path, monkeypatch):
    input_file = tmp_path / "box.tiacad"
    input_file.write_text(
        "cube = box(width=10, depth=30, height=20)\nexport(cube)\n",
        encoding="utf-8",
    )
    bundle_dir = tmp_path / "bundle"

    def fake_render(doc, output_path, title, issues):
        output = tmp_path / output_path if not str(output_path).startswith("/") else output_path
        output = bundle_dir / "final_trust.png"
        output.write_bytes(b"fake-png")
        return str(output)

    monkeypatch.setattr('tiacad_core.debug_bundle._render_trust_preview', fake_render)

    manifest = create_debug_bundle(input_file, bundle_dir=bundle_dir)

    assert manifest['outputs']['resolved_model'] == 'resolved_model.json'
    assert manifest['outputs']['build_trace'] == 'build_trace.json'
    assert manifest['outputs']['part_summaries'] == 'part_summaries.json'
    assert manifest['outputs']['validation_report'] == 'validation_report.json'
    assert manifest['outputs']['trust_render_manifest'] == 'trust_render_manifest.json'
    assert manifest['outputs']['final_trust'] == 'final_trust.png'

    for filename in (
        'manifest.json',
        'resolved_model.json',
        'build_trace.json',
        'part_summaries.json',
        'validation_report.json',
        'trust_render_manifest.json',
        'final_trust.png',
    ):
        assert (bundle_dir / filename).exists()

    resolved_model = json.loads((bundle_dir / 'resolved_model.json').read_text(encoding='utf-8'))
    assert resolved_model['resolved']['default_part'] == 'cube'
    assert resolved_model['resolved']['visible_parts'] == ['cube']

    build_trace = json.loads((bundle_dir / 'build_trace.json').read_text(encoding='utf-8'))
    assert build_trace['default_part'] == 'cube'
    assert build_trace['nodes'][0]['name'] == 'cube'
    assert build_trace['nodes'][0]['source'] == 'box(width=10, depth=30, height=20)'
    assert build_trace['nodes'][0]['piece']['extents']['y'] == 30.0

    part_summaries = json.loads((bundle_dir / 'part_summaries.json').read_text(encoding='utf-8'))
    assert 'cube' in part_summaries
    assert part_summaries['cube']['extents']['x'] == 10.0
    assert part_summaries['cube']['extents']['y'] == 30.0
    assert part_summaries['cube']['extents']['z'] == 20.0

    validation_report = json.loads((bundle_dir / 'validation_report.json').read_text(encoding='utf-8'))
    assert validation_report['passed'] is True

    trust_manifest = json.loads((bundle_dir / 'trust_render_manifest.json').read_text(encoding='utf-8'))
    assert trust_manifest['status'] == 'ok'
    assert trust_manifest['output'] == 'final_trust.png'


def test_create_debug_bundle_records_trust_render_failure(tmp_path, monkeypatch):
    input_file = tmp_path / "box.tiacad"
    input_file.write_text(
        "cube = box(width=5, depth=5, height=5)\nexport(cube)\n",
        encoding="utf-8",
    )
    bundle_dir = tmp_path / "bundle"

    def fake_render(_doc, _output_path, _title, _issues):
        raise RuntimeError("render backend unavailable")

    monkeypatch.setattr('tiacad_core.debug_bundle._render_trust_preview', fake_render)

    manifest = create_debug_bundle(input_file, bundle_dir=bundle_dir)

    assert manifest['outputs']['final_trust'] is None
    trust_manifest = json.loads((bundle_dir / 'trust_render_manifest.json').read_text(encoding='utf-8'))
    assert trust_manifest['status'] == 'failed'
    assert 'render backend unavailable' in trust_manifest['error']


def test_create_debug_bundle_compare_report_detects_changes(tmp_path, monkeypatch):
    previous_input = tmp_path / "previous.tiacad"
    current_input = tmp_path / "current.tiacad"
    previous_input.write_text(
        "cube = box(width=10, depth=10, height=10)\nexport(cube)\n",
        encoding="utf-8",
    )
    current_input.write_text(
        "cube = box(width=20, depth=10, height=10)\nmoved = move(cube, toward=right, by=5)\nexport(moved)\n",
        encoding="utf-8",
    )

    def fake_render(_doc, output_path, _title, _issues):
        Path(output_path).write_bytes(b"fake-png")
        return str(output_path)

    monkeypatch.setattr('tiacad_core.debug_bundle._render_trust_preview', fake_render)

    previous_bundle = tmp_path / "previous-bundle"
    current_bundle = tmp_path / "current-bundle"
    create_debug_bundle(previous_input, bundle_dir=previous_bundle)
    manifest = create_debug_bundle(
        current_input,
        bundle_dir=current_bundle,
        compare_bundle_dir=previous_bundle,
    )

    assert manifest['outputs']['compare_report'] == 'compare_report.json'
    compare_report = json.loads((current_bundle / 'compare_report.json').read_text(encoding='utf-8'))
    assert compare_report['summary']['changed_parts_total'] >= 1
    assert compare_report['summary']['changed_steps_total'] == 1
    assert compare_report['summary']['added_steps_total'] == 1
    assert compare_report['default_part']['previous'] == 'cube'
    assert compare_report['default_part']['current'] == 'moved'
    assert any(item['name'] == 'cube' for item in compare_report['changed_parts'])
