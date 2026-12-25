"""SEC-001 unit tests: security headers middleware (header presence)."""

from app.middleware.security_headers import SecurityHeadersMiddleware


class TestSecurityHeadersMiddleware:
    def test_default_csp_policy(self):
        mw = SecurityHeadersMiddleware(app=None)
        csp = mw.csp_policy
        assert "default-src 'self'" in csp
        assert "frame-ancestors 'none'" in csp

    def test_hsts_value(self):
        mw = SecurityHeadersMiddleware(app=None)
        hsts = mw._hsts_value()
        assert "max-age=31536000" in hsts
        assert "includeSubDomains" in hsts

    def test_hsts_no_subdomains(self):
        mw = SecurityHeadersMiddleware(app=None, hsts_include_subdomains=False)
        hsts = mw._hsts_value()
        assert "includeSubDomains" not in hsts
        assert "max-age=31536000" in hsts

    def test_hsts_preload(self):
        mw = SecurityHeadersMiddleware(app=None, hsts_preload=True)
        hsts = mw._hsts_value()
        assert "preload" in hsts

    def test_custom_csp_policy(self):
        custom = "default-src 'self'; script-src 'self'"
        mw = SecurityHeadersMiddleware(app=None, csp_policy=custom)
        assert mw.csp_policy == custom
