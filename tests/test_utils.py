"""Tests for utility helpers."""

from webhookforge.utils.helpers import (
    format_bytes,
    format_duration,
    format_timestamp,
    generate_id,
    generate_secret,
    mask_secret,
    safe_json_parse,
    truncate_str,
    validate_url,
)


class TestGenerateHelpers:
    def test_generate_secret_default(self):
        secret = generate_secret()
        assert len(secret) == 32

    def test_generate_secret_custom_length(self):
        secret = generate_secret(length=16)
        assert len(secret) == 16

    def test_generate_id_no_prefix(self):
        id_val = generate_id()
        assert len(id_val) == 8

    def test_generate_id_with_prefix(self):
        id_val = generate_id(prefix="ep-", length=6)
        assert id_val.startswith("ep-")
        assert len(id_val) == 9


class TestFormatHelpers:
    def test_format_bytes(self):
        assert format_bytes(0) == "0.0 B"
        assert format_bytes(500) == "500.0 B"
        assert format_bytes(1024) == "1.0 KB"
        assert format_bytes(1048576) == "1.0 MB"

    def test_format_duration(self):
        assert "ms" in format_duration(0.5)
        assert "s" in format_duration(5.0)
        assert "m" in format_duration(120)

    def test_format_timestamp(self):
        import time
        ts = time.time()
        result = format_timestamp(ts)
        assert "202" in result  # Year

    def test_format_timestamp_none(self):
        assert format_timestamp(0) == "N/A"


class TestStringUtils:
    def test_truncate_str_short(self):
        assert truncate_str("hello", 10) == "hello"

    def test_truncate_str_long(self):
        result = truncate_str("a" * 200, 100)
        assert len(result) == 100
        assert result.endswith("...")

    def test_mask_secret(self):
        assert mask_secret("abcd1234", 2) == "ab******"

    def test_mask_secret_short(self):
        assert mask_secret("ab", 4) == "**"


class TestValidationUtils:
    def test_validate_url_valid(self):
        assert validate_url("https://example.com") is True
        assert validate_url("http://localhost:8080") is True

    def test_validate_url_invalid(self):
        assert validate_url("") is False
        assert validate_url("not-a-url") is False

    def test_safe_json_parse_valid(self):
        assert safe_json_parse('{"key": "value"}') == {"key": "value"}

    def test_safe_json_parse_invalid(self):
        assert safe_json_parse("not json") is None
        assert safe_json_parse("") is None
