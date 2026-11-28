class DeliveryError(Exception):
    pass


class Sender:
    def send(self, notification):
        raise NotImplementedError


def send_one(sender, notification):
    try:
        sender.send(notification)
    except TimeoutError:
        notification.status = "timeout"
        raise
    except DeliveryError:
        notification.status = "failed"
        raise
    notification.status = "sent"
