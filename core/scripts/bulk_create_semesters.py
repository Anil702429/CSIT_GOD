from core.models import Semester

# List of semester names to create
semester_names = [f"Semester {i}" for i in range(1, 9)]

for name in semester_names:
    obj, created = Semester.objects.get_or_create(name=name)
    if created:
        print(f"Created: {name}")
    else:
        print(f"Already exists: {name}") 