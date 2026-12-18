"""Tests for the cleaning module — email, date, phone, country, amount parsing."""

from src.clean import clean_email, clean_phone, normalise_country, parse_amount, parse_date


class TestCleanEmail:
    def test_valid_email(self):
        email, err = clean_email("Test@Example.com")
        assert email == "test@example.com"
        assert err is None

    def test_missing_email(self):
        email, err = clean_email("")
        assert email is None
        assert err == "email_missing"

    def test_invalid_email(self):
        email, err = clean_email("not-an-email")
        assert email is None
        assert "email_invalid" in err

    def test_padded_email(self):
        email, err = clean_email("  user@test.com  ")
        assert email == "user@test.com"
        assert err is None


class TestParseDate:
    def test_iso_format(self):
        d, err = parse_date("2026-04-09")
        assert d == "2026-04-09"
        assert err is None

    def test_dd_mm_yyyy(self):
        d, err = parse_date("09/04/2026")
        assert d is not None
        assert err is None

    def test_dd_mon_yyyy(self):
        d, err = parse_date("09-Apr-2026")
        assert d == "2026-04-09"
        assert err is None

    def test_missing_date(self):
        d, err = parse_date("")
        assert d is None
        assert err == "date_missing"

    def test_garbage_date(self):
        d, err = parse_date("not-a-date")
        assert d is None
        assert "unparseable" in err


class TestCleanPhone:
    def test_international(self):
        assert clean_phone("+91 9877834855") == "+919877834855"

    def test_parentheses(self):
        assert clean_phone("(885) 555-6147") == "8855556147"

    def test_empty(self):
        assert clean_phone("") == ""


class TestNormaliseCountry:
    def test_usa_variations(self):
        assert normalise_country("us") == "USA"
        assert normalise_country("USA") == "USA"
        assert normalise_country("United States") == "USA"

    def test_unknown_passthrough(self):
        assert normalise_country("Brazil") == "Brazil"

    def test_empty(self):
        assert normalise_country("") == "Unknown"


class TestParseAmount:
    def test_plain_number(self):
        amt, err = parse_amount("5000")
        assert amt == 5000.0
        assert err is None

    def test_currency_string(self):
        amt, err = parse_amount("$12,500")
        assert amt == 12500.0
        assert err is None

    def test_missing(self):
        amt, err = parse_amount("")
        assert amt is None
        assert "amount_missing" in err
