"""
Settlement model — records debt payments between members.
Reference: AI_CONTEXT.md Section 5.2 (settlements table)
"""
import uuid
from django.conf import settings
from django.db import models


class Settlement(models.Model):
    """A payment from one member to another to settle a debt."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    group = models.ForeignKey(
        'groups.Group',
        on_delete=models.CASCADE,
        related_name='settlements',
    )
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='settlements_paid',
    )
    paid_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='settlements_received',
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    settled_at = models.DateField()
    notes = models.TextField(blank=True, default='')
    is_deleted = models.BooleanField(default=False)
    imported_from = models.ForeignKey(
        'imports.ImportJob',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='imported_settlements',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='settlements_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'settlements'
        ordering = ['-settled_at', '-created_at']

    def __str__(self):
        return f'{self.paid_by.name} → {self.paid_to.name}: ₹{self.amount}'
