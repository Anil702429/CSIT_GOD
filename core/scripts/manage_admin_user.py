from django.contrib.auth.models import User
from core.models import UserProfile

# --- CONFIGURE THESE ---
OLD_ADMIN_USERNAME = 'rocky084806k'  # Username to delete
NEW_ADMIN_USERNAME = 'rockybhai'     # Username to create
NEW_ADMIN_EMAIL = 'rockybhai@gmail.com'  # Email for new superuser
NEW_ADMIN_PASSWORD = 'wd@hacker$$'       # Password for new superuser
# -----------------------

# Delete old admin user
User.objects.filter(username=OLD_ADMIN_USERNAME).delete()
print(f"Deleted user: {OLD_ADMIN_USERNAME}")

# Create new superuser
if not User.objects.filter(username=NEW_ADMIN_USERNAME).exists():
    user = User.objects.create_superuser(
        username=NEW_ADMIN_USERNAME,
        email=NEW_ADMIN_EMAIL,
        password=NEW_ADMIN_PASSWORD
    )
    print(f"Created new superuser: {NEW_ADMIN_USERNAME}")
else:
    user = User.objects.get(username=NEW_ADMIN_USERNAME)
    print(f"Superuser {NEW_ADMIN_USERNAME} already exists.")

# Set UserProfile role to Admin
profile, created = UserProfile.objects.get_or_create(user=user)
profile.role = 'Admin'
profile.save()
print(f"Set role to 'Admin' for user: {NEW_ADMIN_USERNAME}") 