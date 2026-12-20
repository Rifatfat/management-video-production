from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta, time
from uuid import uuid4
from django.db import connection, connections, transaction, IntegrityError
from django.test import Client, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from accounts.models import User
from projects.models import Project, Assignment, AssignmentRole, Activity, ProjectAudit
from projects.forms import ActivityForm

class Audit(TransactionTestCase):
    def setUp(self):
        self.a,self.b,self.w=[Client() for i in range(3)]
        for i,client in enumerate((self.a,self.b,self.w)):
            u=User.objects.create(email=f"u{i}@example.test",first_name=f"U{i}",role="pekerja" if i==2 else "admin",whatsapp="+628123456789")
            client.force_login(u)
        self.u=u
        self.p=Project.objects.create(name="AuditDemo")
        self.m=Assignment.objects.create(project=self.p,worker=u,fee=450000)
        AssignmentRole.objects.create(assignment=self.m,name="Editor")
        self.today=timezone.localdate()

    def change(self,op,**kw):
        self.p.refresh_from_db()
        url=reverse("assignment_action",args=[self.p.pk,self.m.pk,op]) if op=="catat-bayar" else reverse("project_action",args=[self.p.pk,op])
        r=self.b.post(url,dict(version=self.p.version,request_id=uuid4(),**kw))
        self.assertEqual(r.status_code,302)

    def interleave(self,url,pattern,writer):
        fired=[]
        def run():
            try: writer()
            finally: connections.close_all()
        def hook(execute,sql,params,many,context):
            result=execute(sql,params,many,context)
            if pattern in sql and not fired:
                fired.append(True)
                with ThreadPoolExecutor(1) as pool: pool.submit(run).result(10)
            return result
        with connection.execute_wrapper(hook): r=self.a.get(url)
        self.assertTrue(fired)
        self.assertEqual(r.status_code,200)
        return r

    def pay(self):
        self.change("catat-bayar",paid_on=self.today.isoformat(),payment_method="transfer")

    def test_home(self):
        r=self.interleave("/",'SUM("projects_assignment"."fee")',self.pay)
        self.assertEqual(r.context["fee"]["unpaid"], 450000)
        self.assertEqual(len(r.context["outstanding"]), 1)

    def test_detail(self):
        def writer():
            self.change("arsipkan",confirm_archive="on")
            self.pay()
        url=reverse("project_detail",args=[self.p.pk])
        r=self.interleave(url,'FROM "projects_project"',writer)
        self.assertIsNone(r.context["team"][0].paid_on)
        self.assertEqual(list(r.context["history"]), [])

    def test_time(self):
        for h,zone in [(8,"Asia/Jakarta"),(9,"Asia/Jakarta"),(10,"Asia/Jayapura"),(9,"Asia/Jayapura")]:
            Activity.objects.create(project=self.p,name=f"{h} {zone}",starts_on=self.today+timedelta(days=1),ends_on=self.today+timedelta(days=1),starts_at=time(h),zone=zone)
        for client in (self.a,self.w):
            r=client.get("/")
            self.assertEqual(r.context["upcoming"][0]["title"], "9 Asia/Jayapura")

    def test_wa(self):
        event=Activity.objects.create(project=self.p,name="Acara Awal",starts_on=self.today,ends_on=self.today)
        def edit():
            url=reverse("activity_edit",args=[self.p.pk,event.pk])
            r=self.b.post(url,dict(step="save",version=0,request_id=uuid4(),starts_on=self.today.isoformat(),name="Acara Baru",zone="Asia/Jakarta"))
            self.assertEqual(r.status_code,302)
        url=reverse("activity_whatsapp",args=[event.pk,self.m.pk])
        r=self.interleave(url,'FROM "projects_activity"',edit)
        self.assertNotIn("Jadwal baru:", r.context["message"])

    def test_relations(self):
        with connection.cursor() as cur:
            cur.execute("""SELECT conrelid::regclass::text,contype,count(*),bool_and(convalidated) FROM pg_constraint WHERE conrelid::regclass::text ~ '^(accounts|projects)_' GROUP BY 1,2 ORDER BY 1,2""")
        for name,model,changes in [
            ("future",Assignment,dict(paid_on=self.today+timedelta(days=1))),
            ("admin_as_worker",Assignment,dict(worker=User.objects.get(email="u0@example.test"))),
            ("worker_as_recorder",Assignment,dict(paid_on=self.today,payment_recorded_by=self.u,payment_method="transfer")),
            ("invalid_color",Project,dict(calendar_color="xxx")),
            ("invalid_status",Project,dict(status="salah")),
            ("negative_fee",Assignment,dict(fee=-1))]:
            try:
                with transaction.atomic():
                    model.objects.update(**changes)
                    transaction.set_rollback(True)
                self.fail("Database accepted invalid data: " + name)
            except IntegrityError: pass
        p2=Project.objects.create(name="Other")
        ev=Activity.objects.create(project=p2,name="Other",starts_on=self.today,ends_on=self.today)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProjectAudit.objects.create(actor=self.u,action="ubah-kegiatan",project=self.p,activity=ev,request_id=uuid4(),request_digest="x")
            transaction.set_rollback(True)

    def test_calendar(self):
        for day in ("0001-01-01","9999-12-31"):
            url=reverse("activity_create",args=[self.p.pk])
            self.p.refresh_from_db()
            data=dict(request_id=uuid4(),version=self.p.version,name="Extreme",starts_on=day,zone="Asia/Jakarta")
            review=self.a.post(url,{**data,"step":"review"})
            save=self.a.post(url,{**data,"step":"save"})
            cal=self.a.get(reverse("production_calendar"),{"month":day[:7]})
            self.assertEqual(review.status_code, 400)
            self.assertEqual(save.status_code, 400)

    def test_matrix(self):
        from itertools import product
        other=User.objects.create(email="other@example.test",first_name="Other")
        for archived, status in product((True,False),Project.Status.values):
            p=Project.objects.create(name="Twin",status=status,has_started=True,archived_at=timezone.now() if archived else None)
            for u,fee in [(self.u,700000),(other,300000)]:
                m=Assignment.objects.create(project=p,worker=u,fee=0 if status=="ditunda" else fee,paid_on=self.today if u==other and status!="ditunda" else None)
                for role in ("Editor","Kamera"): AssignmentRole.objects.create(assignment=m,name=role)
        Project.objects.create(name="Empty")
        count=0
        for archived,worker,pay in product((True,False),("",self.u.pk,other.pk),("","paid","unpaid","free")):
            f={"worker":worker,"payment":pay}
            r=self.a.get(reverse("report"),dict(f,archive="archived" if archived else "active"))
            s=self.a.get(reverse("project_archive" if archived else "project_list"),f)
            self.assertEqual(r.context["fee"],s.context["fee"])
            self.assertEqual({p.pk for p,m in r.context["rows"]},{p["id"] for p in s.context["projects"]})
            self.assertEqual(r.context["project_count"],len(s.context["projects"]))
            count+=1

    def test_conflict(self):
        p2=Project.objects.create(name="Dua")
        Assignment.objects.create(project=p2,worker=self.u,fee=0)
        def data(name):
            return dict(request_id=str(uuid4()),version=0,name=name,starts_on=self.today.isoformat(),zone="Asia/Jakarta",starts_at="09:00",ends_at="10:00")
        x,y=data("Satu"),data("Dua")
        a,b=[reverse("activity_create",args=[p.pk]) for p in (self.p,p2)]
        for client,url,payload in [(self.a,a,x),(self.b,b,y)]:
            review=client.post(url,{**payload,"step":"review"})
            self.assertEqual(review.context["conflicts"],[])
        for client,url,payload in [(self.a,a,x),(self.b,b,y)]:
            response = client.post(url,{**payload,"step":"save"})
            if url == a:
                self.assertEqual(response.status_code,302)
            else:
                self.assertEqual(response.status_code,409)
                review = client.post(url,{**payload,"step":"review"})
                self.assertEqual(len(review.context["conflicts"]),1)
                self.assertEqual(client.post(url,{**payload,"step":"save","review_token":review.context["review_token"]}).status_code,302)

    def test_dashboard_worker(self):
        self.a=self.w
        r=self.interleave("/",'FROM "projects_assignment" WHERE ("projects_assignment"."worker_id"',self.pay)
        self.assertIsNone(r.context["active_projects"][0]["own_assignment"].paid_on)
        self.assertEqual(r.context["fee"]["paid"],0)

    def test_audit_and_replay(self):
        self.pay()
        self.m.refresh_from_db()
        self.assertEqual(self.m.payment_recorded_by.email,"u1@example.test")
        self.assertEqual(self.p.history.count(),1)
        self.assertEqual(self.m.paid_on,self.today)
        self.assertEqual(self.a.get("/").context["fee"]["paid"],450000)
        self.assertEqual(self.w.get(reverse("worker_history")).context["assignments"][0].paid_on,self.today)
        self.assertEqual(self.a.get(reverse("report")).context["fee"]["paid"],450000)

    def test_schema(self):
        from django.core.management import call_command
        call_command("makemigrations","accounts","projects",dry_run=True,check=True,verbosity=1)
        with connection.cursor() as cur:
            cur.execute("SELECT tablename,indexname FROM pg_indexes WHERE schemaname='public' AND indexdef LIKE 'CREATE UNIQUE%' AND (tablename LIKE 'projects_%' OR tablename LIKE 'accounts_%')")

