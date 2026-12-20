from django.db import migrations, models


SQL = """
ALTER TABLE projects_project ADD CONSTRAINT project_color_valid
CHECK (calendar_color IN ('biru', 'hijau', 'amber', 'ungu'));

CREATE FUNCTION check_assignment_integrity() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE worker_role text; recorder_role text;
BEGIN
  IF NEW.paid_on > (CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Jakarta')::date THEN
    RAISE EXCEPTION 'Payment date is in the future' USING ERRCODE = '23514';
  END IF;
  SELECT role INTO worker_role FROM accounts_user WHERE id = NEW.worker_id FOR SHARE;
  IF worker_role <> 'pekerja' THEN
    RAISE EXCEPTION 'Assignment requires a worker' USING ERRCODE = '23514';
  END IF;
  IF NEW.payment_recorded_by_id IS NOT NULL THEN
    SELECT role INTO recorder_role FROM accounts_user WHERE id = NEW.payment_recorded_by_id FOR SHARE;
    IF recorder_role <> 'admin' THEN
      RAISE EXCEPTION 'Payment recorder requires admin role' USING ERRCODE = '23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER assignment_integrity BEFORE INSERT OR UPDATE ON projects_assignment
FOR EACH ROW EXECUTE FUNCTION check_assignment_integrity();

CREATE FUNCTION check_user_business_role() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.role <> OLD.role THEN
    IF (NEW.role <> 'pekerja' AND EXISTS (SELECT 1 FROM projects_assignment WHERE worker_id=NEW.id))
       OR (NEW.role <> 'admin' AND EXISTS (SELECT 1 FROM projects_assignment WHERE payment_recorded_by_id=NEW.id)) THEN
      RAISE EXCEPTION 'Role is referenced by business records' USING ERRCODE = '23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER user_business_role BEFORE UPDATE OF role ON accounts_user
FOR EACH ROW EXECUTE FUNCTION check_user_business_role();

CREATE FUNCTION check_audit_activity_project() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE parent_id bigint;
BEGIN
  IF NEW.activity_id IS NOT NULL THEN
    SELECT project_id INTO parent_id FROM projects_activity WHERE id=NEW.activity_id FOR SHARE;
    IF parent_id <> NEW.project_id THEN
      RAISE EXCEPTION 'Audit activity belongs to another project' USING ERRCODE = '23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER audit_activity_project BEFORE INSERT OR UPDATE ON projects_projectaudit
FOR EACH ROW EXECUTE FUNCTION check_audit_activity_project();

CREATE FUNCTION check_activity_audit_project() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF EXISTS (SELECT 1 FROM projects_projectaudit WHERE activity_id=NEW.id AND project_id<>NEW.project_id) THEN
    RAISE EXCEPTION 'Activity project conflicts with audit history' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER activity_audit_project BEFORE UPDATE OF project_id ON projects_activity
FOR EACH ROW EXECUTE FUNCTION check_activity_audit_project();

DO $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM projects_assignment a
    JOIN accounts_user w ON w.id=a.worker_id
    LEFT JOIN accounts_user r ON r.id=a.payment_recorded_by_id
    WHERE w.role<>'pekerja' OR r.role<>'admin'
       OR a.paid_on>(CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Jakarta')::date
  ) OR EXISTS (
    SELECT 1 FROM projects_projectaudit a JOIN projects_activity e ON e.id=a.activity_id
    WHERE a.project_id<>e.project_id
  ) THEN
    RAISE EXCEPTION 'Existing business data requires review before integrity migration';
  END IF;
END $$;
"""

REVERSE = """
DROP TRIGGER activity_audit_project ON projects_activity;
DROP FUNCTION check_activity_audit_project();
DROP TRIGGER audit_activity_project ON projects_projectaudit;
DROP FUNCTION check_audit_activity_project();
DROP TRIGGER user_business_role ON accounts_user;
DROP FUNCTION check_user_business_role();
DROP TRIGGER assignment_integrity ON projects_assignment;
DROP FUNCTION check_assignment_integrity();
ALTER TABLE projects_project DROP CONSTRAINT project_color_valid;
"""


class Migration(migrations.Migration):
    dependencies = [("projects", "0003_activity_schedule")]
    operations = [migrations.RunSQL(SQL, REVERSE, state_operations=[
        migrations.AddConstraint(
            model_name="project",
            constraint=models.CheckConstraint(
                condition=models.Q(calendar_color__in=["biru", "hijau", "amber", "ungu"]),
                name="project_color_valid",
            ),
        ),
    ])]
