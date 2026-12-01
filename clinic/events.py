"""Observer pattern.

AppointmentService *publishes* events. Billing and Notifications *subscribe*.
So the appointment code never needs to know that billing or notifications exist.
"""


class EventBus:
    def __init__(self):
        self.listeners = {}  # event name -> list of functions

    def subscribe(self, event, listener):
        self.listeners.setdefault(event, []).append(listener)

    def publish(self, event, data):
        for listener in self.listeners.get(event, []):
            listener(data)
