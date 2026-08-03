from app.services.jsearch_client import parse_job


class TestJobParser:
    def test_parse_complete_job(self):
        raw = {
            "job_id": "abc123",
            "job_title": "Data Engineer",
            "employer_name": "Empresa SA",
            "job_city": "Santiago",
            "job_country": "CL",
            "job_description": "Descripción del trabajo",
            "job_min_salary": 3000000,
            "job_max_salary": 5000000,
            "job_apply_link": "https://empresa.com/apply",
        }
        parsed = parse_job(raw)
        assert parsed["external_id"] == "abc123"
        assert parsed["title"] == "Data Engineer"
        assert parsed["company"] == "Empresa SA"
        assert parsed["location"] == "Santiago CL"
        assert parsed["salary_min"] == 3000000
        assert parsed["source"] == "jsearch"

    def test_parse_missing_fields(self):
        """Parser no debe fallar con campos faltantes."""
        parsed = parse_job({})
        assert parsed["external_id"] == ""
        assert parsed["title"] == ""
        assert parsed["source"] == "jsearch"

    def test_parse_truncates_long_description(self):
        raw = {"job_description": "x" * 10000}
        parsed = parse_job(raw)
        assert len(parsed["description"]) <= 5000

    def test_parse_location_format(self):
        raw = {"job_city": "Viña del Mar", "job_country": "CL"}
        parsed = parse_job(raw)
        assert parsed["location"] == "Viña del Mar CL"

    def test_parse_empty_city(self):
        raw = {"job_city": "", "job_country": "CL"}
        parsed = parse_job(raw)
        assert parsed["location"] == "CL"