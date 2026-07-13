from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from audit.models import ActivityLog

class Command(BaseCommand):
    help = 'Menghapus log audit yang lebih lama dari jumlah hari yang ditentukan (default: 90 hari)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=90,
            help='Jumlah hari retensi data. Log yang lebih tua dari ini akan dihapus.',
        )

    def handle(self, *args, **kwargs):
        days = kwargs['days']
        
        # Hitung batas tanggal
        cutoff_date = timezone.now() - timedelta(days=days)
        
        self.stdout.write(f"Mencari audit log yang dibuat sebelum {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}...")
        
        # Cari dan hapus log
        logs_to_delete = ActivityLog.objects.filter(created_at__lt=cutoff_date)
        count = logs_to_delete.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS("Tidak ada log lama yang perlu dihapus."))
            return
            
        logs_to_delete.delete()
        
        self.stdout.write(self.style.SUCCESS(f"Berhasil menghapus {count} baris audit log lama."))
