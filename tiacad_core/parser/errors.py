"""Parser-specific error types. TiaCADParserError lives in utils.exceptions so the document layer
can raise it without importing the YAML parser."""

from ..utils.exceptions import TiaCADParserError  # noqa: F401  (re-exported)
