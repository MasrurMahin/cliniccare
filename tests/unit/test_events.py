from unittest.mock import Mock

from clinic.events import EventBus


def test_every_listener_gets_the_event():
    bus, first, second = EventBus(), Mock(), Mock()
    bus.subscribe("appointment_booked", first)
    bus.subscribe("appointment_booked", second)

    bus.publish("appointment_booked", {"id": 1})

    first.assert_called_once_with({"id": 1})
    second.assert_called_once_with({"id": 1})


def test_listener_does_not_get_other_events():
    bus, listener = EventBus(), Mock()
    bus.subscribe("appointment_booked", listener)
    bus.publish("appointment_cancelled", {"id": 1})
    listener.assert_not_called()
