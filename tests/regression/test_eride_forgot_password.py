"""eRide must not claim to have sent a password reset email."""
import re

from dart_source import ROOT, method, read


def test_no_email_is_claimed_while_nothing_can_send_one():
    dialog = method(
        read("eride/lib/features/auth/screens/login_screen.dart"), "_showForgotPasswordDialog"
    )
    app = "".join(read(f.relative_to(ROOT / "mobile-apps"))
                  for f in (ROOT / "mobile-apps/eride/lib").rglob("*.dart"))
    can_send = re.search(r"resetPassword\(|sendPasswordResetEmail\(", app)
    assert can_send or not re.search(r"email sent", dialog, re.I)
    assert "showSnackBar(" in dialog, "the Send button gives no answer"
