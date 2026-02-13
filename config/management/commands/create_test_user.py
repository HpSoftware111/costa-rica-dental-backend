"""
Create a test account for local development.
Usage: python manage.py create_test_user
Default: username=test, password=test123
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Create a test user (username: test, password: test123) for development.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            default='test',
            help='Username for the test account (default: test)',
        )
        parser.add_argument(
            '--password',
            default='test123',
            help='Password for the test account (default: test123)',
        )

    def handle(self, *args, **options):
        User = get_user_model()
        username = options['username']
        password = options['password']

        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.WARNING(f'User "{username}" already exists. No change made.'))
            self.stdout.write(f'  You can log in at /login with: {username} / {password}')
            return

        User.objects.create_user(username=username, password=password)
        self.stdout.write(self.style.SUCCESS(f'Test user created: {username}'))
        self.stdout.write(f'  Log in at http://localhost:3000/login with:')
        self.stdout.write(f'    Usuario: {username}')
        self.stdout.write(f'    Contraseña: {password}')
