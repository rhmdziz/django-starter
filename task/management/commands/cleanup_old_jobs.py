from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from task.models import ImportJob, ExportJob

class Command(BaseCommand):
    help = 'Menghapus ImportJob dan ExportJob yang lebih lama dari jumlah hari yang ditentukan (default: 7 hari)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Jumlah hari retensi data. Job yang lebih tua dari ini akan dihapus.',
        )

    def handle(self, *args, **kwargs):
        days = kwargs['days']
        
        # Hitung batas tanggal
        cutoff_date = timezone.now() - timedelta(days=days)
        
        self.stdout.write(f"Mencari ImportJob dan ExportJob yang dibuat pada atau sebelum {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}...")
        
        old_imports = ImportJob.objects.filter(created_at__lte=cutoff_date)
        imports_count = old_imports.count()
        for job in old_imports:
            if job.file:
                job.file.delete(save=False)
            job.delete()
            
        old_exports = ExportJob.objects.filter(created_at__lte=cutoff_date)
        exports_count = old_exports.count()
        for job in old_exports:
            if job.file:
                job.file.delete(save=False)
            job.delete()
            
        if imports_count == 0 and exports_count == 0:
            self.stdout.write(self.style.SUCCESS("Tidak ada job lama yang perlu dihapus."))
            return
            
        self.stdout.write(self.style.SUCCESS(f"Berhasil menghapus {imports_count} ImportJob dan {exports_count} ExportJob lama."))
