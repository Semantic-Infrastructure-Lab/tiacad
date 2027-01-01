"""
Tests for JSON Schema validation in TiaCAD.

Tests schema validation functionality including:
- Valid YAML documents pass validation
- Invalid documents fail with clear errors
- Missing required fields detected
- Invalid types caught
- Schema validation can be toggled
"""

import pytest
from tiacad_core.parser.schema_validator import (
    SchemaValidator,
    SchemaValidationError,
    validate_yaml_file,
    JSONSCHEMA_AVAILABLE
)
from tiacad_core.parser.tiacad_parser import TiaCADParser, TiaCADParserError

# jsonschema is a required dependency (pyproject.toml); if it's missing, the
# schema-validation safety net silently stopped running. That's the bug this
# guards against — fail loudly instead of skipping. See
# docs/developer/VALIDATION_STRENGTHENING.md section 4.5.
assert JSONSCHEMA_AVAILABLE, (
    "jsonschema is not importable. It is a required dependency "
    "(pyproject.toml) — install it rather than letting this suite "
    "silently skip."
)


class TestConstraintSchema:
    """Schema-level coverage for constraints: — previously untested (TCAD-CON-7):
    the schema declared 'tangent' as unimplemented and didn't list its face/edge
    fields, so a malformed tangent spec passed schema validation and only failed
    later, at ConstraintBuilder build time."""

    def _base_parts(self):
        return {
            "base": {"primitive": "box", "size": [20, 20, 5]},
            "top": {"primitive": "box", "size": [10, 10, 5]},
        }

    def test_flush_constraint_valid(self):
        validator = SchemaValidator()
        data = {
            "parts": self._base_parts(),
            "constraints": [
                {"type": "flush", "faces": ["base.face_top", "top.face_bottom"]}
            ],
        }
        assert validator.validate(data) == []

    def test_tangent_constraint_with_inline_face_and_edge_valid(self):
        """tangent uses named face:/edge: fields, not the faces:/edges: list
        the other three constraint types use — this is the shape TCAD-CON-7
        added to the schema."""
        validator = SchemaValidator()
        data = {
            "parts": self._base_parts(),
            "constraints": [
                {
                    "type": "tangent",
                    "face": "base.face_top",
                    "edge": {"type": "edge", "part": "top", "selector": "%CIRCLE and >Z"},
                }
            ],
        }
        assert validator.validate(data) == []

    def test_unknown_constraint_type_invalid(self):
        validator = SchemaValidator()
        data = {
            "parts": self._base_parts(),
            "constraints": [{"type": "not_a_real_constraint"}],
        }
        errors = validator.validate(data)
        assert len(errors) > 0


class TestExpectThicknessSchema:
    """expect.thickness.min must stay > 0 even though other expect: numbers
    accept ${...} templates (TCAD-VAL-18)."""

    def _data(self, min_value):
        return {
            "parts": {"b": {"primitive": "box", 'size': [1, 1, 1]}},
            "expect": {"thickness": {"min": min_value}},
        }

    @pytest.mark.parametrize("value", [1.2, 0.001, "${wall}"])
    def test_positive_or_template_valid(self, value):
        assert SchemaValidator().validate(self._data(value)) == []

    @pytest.mark.parametrize("value", [0, -1, -0.5, "thin"])
    def test_zero_negative_or_non_template_invalid(self, value):
        assert SchemaValidator().validate(self._data(value)) != []


class TestSchemaValidator:
    """Test SchemaValidator class"""

    def test_schema_loads_successfully(self):
        """Schema file loads without errors"""
        validator = SchemaValidator()
        assert validator.schema is not None
        assert validator.schema.get("title") == "TiaCAD YAML Schema"

    def test_schema_info(self):
        """get_schema_info returns correct metadata"""
        validator = SchemaValidator()
        info = validator.get_schema_info()

        assert info["loaded"] is True
        assert info["available"] is True
        assert "tiacad-schema.json" in info["path"]
        assert info["title"] == "TiaCAD YAML Schema"
        assert "parts" in info["required_fields"]

    def test_valid_minimal_yaml(self):
        """Minimal valid YAML passes validation"""
        validator = SchemaValidator()
        data = {
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": [10, 10, 10]
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) == 0

    def test_valid_complete_yaml(self):
        """Complete valid YAML passes validation"""
        validator = SchemaValidator()
        data = {
            "schema_version": "3.0",
            "metadata": {
                "name": "Test Design",
                "author": "Test Author"
            },
            "parameters": {
                "width": 100,
                "height": 50
            },
            "parts": {
                "plate": {
                    "primitive": "box",
                    "size": ["${width}", "${height}", 10],
                    "origin": "center"
                },
                "hole": {
                    "primitive": "cylinder",
                    "radius": 5,
                    "length": 12,
                    "origin": "base"
                }
            },
            "operations": {
                "subtract_hole": {
                    "type": "boolean",
                    "operation": "difference",
                    "base": "plate",
                    "subtract": ["hole"]
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) == 0

    def test_missing_required_parts(self):
        """Missing required 'parts' field fails validation"""
        validator = SchemaValidator()
        data = {
            "metadata": {
                "name": "Invalid Design"
            }
        }
        errors = validator.validate(data)
        assert len(errors) > 0
        assert "parts" in errors[0].lower()

    def test_imports_only_assembly_is_valid_without_parts(self):
        """An assembly built purely from imported components has no `parts:` of its own."""
        validator = SchemaValidator()
        data = {
            "schema_version": "3.0",
            "imports": [{"path": "./bin.yaml", "as": "bin_a"}],
            "operations": {},
        }

        assert validator.validate(data) == []

    def test_operations_without_parts_or_imports_still_fails(self):
        """The imports exemption must not open a hole for docs with neither."""
        validator = SchemaValidator()

        errors = validator.validate({"schema_version": "3.0", "operations": {}})

        assert errors == ["Missing required field 'parts' at root"]

    def test_invalid_primitive_type(self):
        """Invalid primitive type fails validation"""
        validator = SchemaValidator()
        data = {
            "parts": {
                "bad_part": {
                    "primitive": "invalid_primitive",
                    "size": [10, 10, 10]
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) > 0
        assert "primitive" in errors[0].lower() or "enum" in errors[0].lower()

    def test_invalid_schema_version(self):
        """Invalid schema_version fails validation"""
        validator = SchemaValidator()
        data = {
            "schema_version": "9.9",  # Invalid version
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": [10, 10, 10]
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) > 0

    def test_invalid_operation_type(self):
        """Invalid operation type fails validation"""
        validator = SchemaValidator()
        data = {
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": [10, 10, 10]
                }
            },
            "operations": {
                "bad_op": {
                    "type": "invalid_operation"
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) > 0

    def test_missing_primitive_in_part(self):
        """Part without 'primitive' field fails validation"""
        validator = SchemaValidator()
        data = {
            "parts": {
                "bad_part": {
                    "size": [10, 10, 10]
                    # Missing 'primitive'
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) > 0
        assert "primitive" in errors[0].lower()

    def test_invalid_origin_value(self):
        """Invalid origin value fails validation"""
        validator = SchemaValidator()
        data = {
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": [10, 10, 10],
                    "origin": "invalid_origin"  # Should be 'center', 'corner', or 'base'
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) > 0


class TestParserIntegration:
    """Test schema validation integration with TiaCADParser"""

    def test_parser_validation_disabled_by_default(self):
        """Schema validation is disabled by default"""
        # This should parse without requiring schema validation
        yaml_data = {
            "parts": {
                "box1": {
                    "primitive": "box",
                    'size': [10, 10, 10]
                }
            }
        }
        # Should not raise error even without schema validation
        doc = TiaCADParser.parse_dict(yaml_data, validate_schema=False)
        assert doc is not None

    def test_parser_with_validation_enabled(self):
        """Parser accepts validate_schema parameter"""
        yaml_data = {
            "parts": {
                "box1": {
                    "primitive": "box",
                    'size': [10, 10, 10]
                }
            }
        }
        # Should pass validation
        doc = TiaCADParser.parse_dict(yaml_data, validate_schema=True)
        assert doc is not None

    def test_parser_rejects_invalid_with_validation(self):
        """Parser rejects invalid YAML when validation enabled"""
        yaml_data = {
            "parts": {
                "bad_part": {
                    "primitive": "invalid_type",
                    "size": [10, 10, 10]
                }
            }
        }
        # Should fail validation
        with pytest.raises(TiaCADParserError) as exc_info:
            TiaCADParser.parse_dict(yaml_data, validate_schema=True)
        assert "schema validation" in str(exc_info.value).lower()


class TestConvenienceFunctions:
    """Test convenience functions for validation"""

    def test_validate_yaml_file_nonexistent(self):
        """validate_yaml_file handles nonexistent files"""
        result = validate_yaml_file("/nonexistent/file.yaml", strict=False)
        assert result is False

    def test_validate_yaml_file_strict_mode(self):
        """validate_yaml_file raises in strict mode"""
        with pytest.raises(SchemaValidationError):
            validate_yaml_file("/nonexistent/file.yaml", strict=True)


class TestPrimitives:
    """Test schema validation for all primitive types"""

    @pytest.mark.parametrize("primitive,params", [
        ("box", {"size": [10, 10, 10]}),
        ("cylinder", {"radius": 5, "height": 10}),
        ("sphere", {"radius": 5}),
        ("cone", {"radius1": 5, "radius2": 3, "height": 10}),
        ("torus", {"major_radius": 10, "minor_radius": 2}),
    ])
    def test_primitive_types(self, primitive, params):
        """All supported primitive types validate correctly"""
        validator = SchemaValidator()
        data = {
            "parts": {
                "test_part": {
                    "primitive": primitive,
                    **params
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) == 0, f"Primitive '{primitive}' should be valid"


class TestOperations:
    """Test schema validation for operations"""

    @pytest.mark.parametrize("op_type", [
        "transform",
        "attach",
        "boolean",
        "pattern",
        "mirror",
        "finishing"
    ])
    def test_operation_types(self, op_type):
        """All supported operation types validate correctly"""
        validator = SchemaValidator()
        data = {
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": [10, 10, 10]
                }
            },
            "operations": {
                "test_op": {
                    "type": op_type,
                    "input": "box1"
                }
            }
        }
        errors = validator.validate(data)
        # Note: Some operations may require additional fields,
        # but the 'type' itself should be valid
        # We're just testing that the enum value is accepted
        assert len(errors) == 0 or "type" not in str(errors).lower()


class TestParameterExpressions:
    """Test schema validation with parameter expressions"""

    def test_string_expressions_allowed(self):
        """Parameter expressions as strings are allowed"""
        validator = SchemaValidator()
        data = {
            "parameters": {
                "width": 100,
                "derived": "${width * 2}"
            },
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": ["${width}", 50, 10]
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) == 0

    def test_numeric_parameters(self):
        """Numeric parameter values are allowed"""
        validator = SchemaValidator()
        data = {
            "parameters": {
                "width": 100,
                "height": 50.5,
                "count": 4,
                "enabled": True
            },
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": [10, 10, 10]
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) == 0


class TestColors:
    """Test schema validation for colors"""

    def test_color_palette(self):
        """Color palette validates correctly"""
        validator = SchemaValidator()
        data = {
            "colors": {
                "red": "#FF0000",
                "blue": [0, 0, 255],
                "green": [0, 255, 0, 1.0]
            },
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": [10, 10, 10],
                    "color": "red"
                }
            }
        }
        errors = validator.validate(data)
        assert len(errors) == 0


class TestExport:
    """Test schema validation for export configuration"""

    def test_export_config(self):
        """Export configuration validates correctly"""
        validator = SchemaValidator()
        data = {
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": [10, 10, 10]
                }
            },
            "export": {
                "default_part": "box1",
                "formats": [
                    {
                        "type": "stl",
                        "path": "output.stl"
                    },
                    {
                        "type": "3mf",
                        "path": "output.3mf"
                    }
                ]
            }
        }
        errors = validator.validate(data)
        assert len(errors) == 0

    def test_invalid_export_format(self):
        """Invalid export format fails validation"""
        validator = SchemaValidator()
        data = {
            "parts": {
                "box1": {
                    "primitive": "box",
                    "size": [10, 10, 10]
                }
            },
            "export": {
                "formats": [
                    {
                        "type": "invalid_format"
                    }
                ]
            }
        }
        errors = validator.validate(data)
        assert len(errors) > 0


# ---------------------------------------------------------------------------
# Schema-truth gate (VALIDATION_STRENGTHENING.md section 4.8)
#
# Every committed example must validate against tiacad-schema.json. The examples
# are the reviewed corpus of real, building models, so a schema that rejects one
# of them is *lying* — the schema is wrong, not the model. This gate is what
# keeps the schema honest as the parser grows: add a new construct to the parser
# and an example that uses it, and the schema must be widened to match or CI
# fails here. Previously this was a single non-asserting smoke test over one
# file; it now covers the whole examples/ tree and asserts zero errors.
# ---------------------------------------------------------------------------

import glob
import os

_EXAMPLES_DIR = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "examples")
)


def discover_example_files():
    """All example .yaml files, sorted for stable parametrization ids."""
    fixtures = os.path.join(os.path.dirname(__file__), "..", "fixtures", "*.yaml")
    return sorted(glob.glob(os.path.join(_EXAMPLES_DIR, "**", "*.yaml"), recursive=True) + glob.glob(fixtures))


def _example_id(path):
    return os.path.relpath(path, _EXAMPLES_DIR)


_EXAMPLE_FILES = discover_example_files()


def test_examples_directory_is_discoverable():
    """The example corpus exists and is non-empty.

    If discovery silently returns nothing, the parametrized gate below would
    vacuously pass with zero cases — a green run that checked nothing. Fail
    loudly instead. See VALIDATION_STRENGTHENING.md section 4.5.
    """
    assert _EXAMPLE_FILES, (
        f"No example .yaml files found under {_EXAMPLES_DIR!r}. The schema-truth "
        "gate would otherwise pass without validating anything."
    )


@pytest.mark.parametrize("example_path", _EXAMPLE_FILES, ids=_example_id)
def test_every_example_validates_against_schema(example_path):
    """Every committed example passes schema validation with zero errors.

    A failure here means the schema and the parser disagree about what a valid
    model looks like. Because the example builds (it's in the reviewed corpus),
    the schema is the thing that's wrong: widen tiacad-schema.json to accept the
    real construct rather than editing the example to appease a stale schema.
    """
    import yaml

    with open(example_path) as fh:
        data = yaml.safe_load(fh)

    # A handful of docs (component fragments) may not be top-level design dicts;
    # schema validation only applies to full design documents.
    if not isinstance(data, dict):
        pytest.skip(f"{_example_id(example_path)} is not a design document")

    validator = SchemaValidator()
    errors = validator.validate(data)
    assert not errors, (
        f"{_example_id(example_path)} failed schema validation. The schema is "
        f"lying about a construct this example uses — widen tiacad-schema.json "
        f"to match parser reality. Errors:\n  " + "\n  ".join(errors)
    )
