import pytest

from apps.accounts.models import Role, User
from apps.monitoring.services import check_devices
from apps.network.models import Device
from apps.notifications.models import Message
from apps.notifications.services import send_message
from integrations.health import ProbeResult
from integrations.notify import DeliveryError

UP = lambda h, p: ProbeResult(True, latency_ms=3)  # noqa: E731
DOWN = lambda h, p: ProbeResult(False, error="TimeoutError")  # noqa: E731


def staff(username, role, email, active=True):
    u = User.objects.create_user(username=username, password="x", email=email, is_active=active)
    u.roles.add(Role.objects.get_or_create(name=role)[0])
    return u


@pytest.fixture
def device(db):
    return Device.objects.create(type="olt", name="OLT-7", mgmt_ip="10.0.0.7")


def test_alert_open_and_resolve_email_noc_and_admin_only(
    device, mailoutbox, django_capture_on_commit_callbacks
):
    staff("noc1", "noc", "noc1@example.com")
    staff("adm", "admin", "adm@example.com")
    staff("bill", "billing", "bill@example.com")  # wrong role
    staff("noc2", "noc", "")  # no email
    staff("noc3", "noc", "noc3@example.com", active=False)
    with django_capture_on_commit_callbacks(execute=True):
        check_devices(DOWN)
        check_devices(DOWN)
    assert sorted(m.to[0] for m in mailoutbox) == ["adm@example.com", "noc1@example.com"]
    assert "OLT-7" in mailoutbox[0].subject and "10.0.0.7" in mailoutbox[0].body
    assert Message.objects.filter(status="sent", template_code="alert_opened").count() == 2

    with django_capture_on_commit_callbacks(execute=True):
        check_devices(UP)
    assert len(mailoutbox) == 4
    assert Message.objects.filter(status="sent", template_code="alert_resolved").count() == 2


def test_failed_send_is_logged_and_sent_message_not_resent(db, monkeypatch, mailoutbox):
    msg = Message.objects.create(
        channel="email", template_code="x", to_addr="a@example.com", body="b"
    )

    def fail(self, to, subject, body):
        raise DeliveryError("SMTPServerDisconnected")

    monkeypatch.setattr("integrations.notify.email.EmailSender.send", fail)
    with pytest.raises(DeliveryError):
        send_message(msg.pk)
    msg.refresh_from_db()
    assert msg.status == "failed" and msg.attempts == 1 and "SMTP" in msg.error

    monkeypatch.undo()
    send_message(msg.pk)
    send_message(msg.pk)  # already sent: skipped
    msg.refresh_from_db()
    assert msg.status == "sent" and msg.attempts == 2 and msg.error == ""
    assert len(mailoutbox) == 1
