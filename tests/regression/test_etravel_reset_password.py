"""eTravel must report the real result of a password reset request."""
import re

from dart_source import read, squash


def test_success_is_shown_only_after_the_request_succeeds():
    source = squash(read("etravel/lib/features/auth/screens/login_screen.dart"))
    call = re.search(r"(\w+ )?ref\.read\(authServiceProvider\)\.resetPassword\(", source)
    assert call[1] == "await ", "the request is not awaited"
    assert source[:call.start()].rstrip().endswith("try {"), "a failure is not caught"
    rest = source[call.end():]
    failure = re.search(r"catch \(\w+\) \{(.*?)\}", rest)
    assert failure and "Could not send" in failure[1]
    assert "if (mounted)" in rest[failure.end():rest.index("showSnackBar(")]
