from django.core.management.base import BaseCommand

from Ojek.chat import hamoos_chat_tuan


class Command(BaseCommand):
    help = "Hamoos foto/voz chat husi pedidu remata ona liu loron CHAT_LORON_RAI (testu chat rai nafatin)."

    def handle(self, *args, **options):
        total = hamoos_chat_tuan()
        self.stdout.write(self.style.SUCCESS(f'Arkivu chat hamoos: {total}'))
