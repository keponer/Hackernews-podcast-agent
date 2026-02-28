def test_setup_works():
    """Simple test to verify the testing environment is configured correctly."""
    assert True

def test_settings_load(app_settings):
    """Verify that settings can be loaded."""
    assert app_settings.LOG_LEVEL in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
