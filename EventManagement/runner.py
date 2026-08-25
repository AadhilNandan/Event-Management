import sys
from django.test.runner import DiscoverRunner

class CompatibilityDiscoverRunner(DiscoverRunner):
    """
    Custom test runner ensuring cross-compatibility across Python 3.11 and Python 3.12+.
    Python 3.11's standard unittest.TextTestRunner does not accept the 'durations' parameter,
    which modern Django test runners supply by default.
    """
    def get_test_runner_kwargs(self):
        kwargs = super().get_test_runner_kwargs()
        if sys.version_info < (3, 12):
            kwargs.pop('durations', None)
        return kwargs
