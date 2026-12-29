import app


def test_app_package_is_importable():
    assert app.__version__ == "0.1.0"
