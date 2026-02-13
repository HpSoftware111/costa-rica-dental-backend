from django.core.management.base import BaseCommand
from faker import Faker
import random

from patients.models import Patient

class Command(BaseCommand):
    help = "Seed the database with fake Patient records"

    def handle(self, *args, **kwargs):
        fake = Faker("en_US")

        genders = ["M", "F", "O"]

        for _ in range(50):  # number of fake patients
            first_name = fake.first_name()
            last_name = fake.last_name()

            Patient.objects.create(
                first_name=first_name,
                last_name=last_name,
                birth_date=fake.date_of_birth(minimum_age=18, maximum_age=90),
                gender=random.choice(genders),
                id_document=fake.bothify(text="ID##########"),
                phone=fake.phone_number(),
                email=fake.email(),
                address=fake.address(),
                notes=fake.sentence(),
                is_active=True,
            )

        self.stdout.write(self.style.SUCCESS("Successfully seeded fake patients"))
