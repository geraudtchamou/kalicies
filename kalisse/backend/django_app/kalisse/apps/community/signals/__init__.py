"""
Community signals for automatic point rewards and badge awards
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from kalisse.apps.community.models import UserProfile, UserBadge, AddressValidation, CommunityReport, POIContribution


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    """Create community profile when user is created"""
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=AddressValidation)
def reward_address_validation(sender, instance, created, **kwargs):
    """Reward users for validating addresses"""
    if created and instance.status == 'verified':
        try:
            profile = instance.validator.community_profile
            profile.addresses_validated += 1
            profile.save(update_fields=['addresses_validated'])
            profile.add_points(25, reason='address_validation')
            
            # Check for validator badge
            if profile.addresses_validated >= 10:
                badge = UserBadge.objects.filter(badge_type='validator').first()
                if badge:
                    UserBadgeAward.objects.get_or_create(
                        user=instance.validator,
                        badge=badge,
                        defaults={'reason': 'Validated 10+ addresses'}
                    )
        except UserProfile.DoesNotExist:
            pass


@receiver(post_save, sender=CommunityReport)
def reward_report_submission(sender, instance, created, **kwargs):
    """Reward users for submitting community reports"""
    if created:
        try:
            profile = instance.reporter.community_profile
            profile.reports_submitted += 1
            profile.save(update_fields=['reports_submitted'])
            profile.add_points(15, reason='report_submission')
        except UserProfile.DoesNotExist:
            pass


@receiver(post_save, sender=POIContribution)
def reward_poi_contribution(sender, instance, created, **kwargs):
    """Reward users for contributing POIs"""
    if created and instance.status == 'approved':
        try:
            profile = instance.contributor.community_profile
            profile.add_points(30, reason='poi_addition')
        except UserProfile.DoesNotExist:
            pass
