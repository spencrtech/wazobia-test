from django.db.models import Manager

from .constants import PENDING, SUCCESS, FAILED


class PaymentManager(Manager):

    def successful(self):
        return self.filter(status=SUCCESS)

    def failed(self):
        return self.filter(status=FAILED)

    def pending(self):
        return self.filter(status=PENDING)
