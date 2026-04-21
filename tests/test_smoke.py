import todo


def test_package_importable():
    assert hasattr(todo, "__version__")
