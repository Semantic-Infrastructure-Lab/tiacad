"""What an error says: where it is, and what to do about it."""

from tiacad_core.utils.exceptions import TiaCADError


class TestBasicErrorMessages:
    """Test basic error message formatting"""

    def test_simple_error(self):
        """Simple error message (backward compatible)"""
        error = TiaCADError("Something went wrong")
        assert "Something went wrong" in str(error)

    def test_error_with_path(self):
        """Error with key path"""
        error = TiaCADError(
            "Part not found",
            path=["parts", "box1", "input"]
        )
        error_str = str(error)
        assert "Part not found" in error_str
        assert "parts → box1 → input" in error_str

    def test_error_with_line(self):
        """Error with line number"""
        error = TiaCADError(
            "Invalid value",
            line=42
        )
        error_str = str(error)
        assert "Invalid value" in error_str
        assert "42" in error_str

    def test_error_with_file(self):
        """Error with file path"""
        error = TiaCADError(
            "Parse error",
            file_path="design.tiacad",
            line=15,
            column=10
        )
        error_str = str(error)
        assert "design.tiacad" in error_str
        assert "15" in error_str
        assert "10" in error_str

    def test_error_with_suggestion(self):
        """Error with suggestion"""
        error = TiaCADError(
            "Part 'box' not found",
            suggestion="Did you mean 'plate'?"
        )
        error_str = str(error)
        assert "Part 'box' not found" in error_str
        assert "Did you mean 'plate'?" in error_str
        assert "💡" in error_str
