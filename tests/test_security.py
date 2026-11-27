import security


def test_blocked_files():
    pats, dirs = [".env", "*.pem"], ["node_modules"]
    assert security.is_blocked(".env", pats, dirs)
    assert security.is_blocked("certs/server.pem", pats, dirs)
    assert security.is_blocked("node_modules/x/index.js", pats, dirs)
    assert not security.is_blocked("src/app.py", pats, dirs)


def test_scan_detects_secrets_without_echoing_them():
    diff = "+++ b/app.py\n+key = 'AKIAABCDEFGHIJKLMNOP'\n+x = 1\n"
    findings = security.scan_diff(diff)
    assert findings == ["AWS access key in app.py"]
    assert "AKIA" not in findings[0]


def test_scan_ignores_removed_lines_and_clean_code():
    assert security.scan_diff("+++ b/a.py\n-password = 'supersecretvalue123'\n+print('hi')\n") == []
