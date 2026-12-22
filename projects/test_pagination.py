from django.test import TransactionTestCase
from accounts.models import User
from projects.models import Project,Assignment
from pypdf import PdfReader
from io import BytesIO

class PaginationTests(TransactionTestCase):
    def setUp(self):
        self.admin=User.objects.create(email='paging-admin@example.test',role='admin')
        self.worker=User.objects.create(email='paging-worker@example.test')
        self.client.force_login(self.admin)
        ps=Project.objects.bulk_create([Project(name=f'Paging {i}') for i in range(51)])
        Assignment.objects.bulk_create([Assignment(project=p,worker=self.worker,fee=1000) for p in ps])

    def test_full_totals_and_pages(self):
        for path,key in [('/project/','projects'),('/rekap/','rows')]:
            first=self.client.get(path,{'q':'Paging'})
            second=self.client.get(path,{'q':'Paging','page':2})
            self.assertEqual(first.status_code,200)
            self.assertEqual(len(first.context[key]),50)
            self.assertEqual(len(second.context[key]),1)
            self.assertEqual(first.context['fee']['total'],51000)
            self.assertEqual(second.context['fee']['total'],51000)
            self.assertIn('q=Paging',first.context['page_query'])
            self.assertEqual(first.context['page'].paginator.count,51)

    def test_pdf_contains_last_and_first_page(self):
        r=self.client.get('/rekap/pdf/',{'q':'Paging','page':2})
        self.assertEqual(r.status_code,200)
        text=' '.join(p.extract_text() for p in PdfReader(BytesIO(r.content)).pages)
        self.assertIn('Paging 0',text)
        self.assertIn('Paging 50',text)
        self.assertIn('Rp51.000',text)
