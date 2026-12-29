"""eServiceApps onboarding must dispose its page controller."""
from dart_source import method, read


def test_the_page_controller_is_disposed():
    source = read("eserviceapps/lib/features/onboarding/screens/onboarding_screen.dart")
    state = method(source, "_OnboardingScreenState")
    assert "_pageController = PageController()" in state
    disposed = method(source, "dispose")
    assert "_pageController.dispose();" in disposed
    assert disposed.index("_pageController.dispose();") < disposed.index("super.dispose();")
