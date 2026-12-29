# Step 05 database foundation

Additive patch for the Step 04 configuration. Do not overwrite .env, app/config.py,
requirements.txt or existing check\_database.py.

* Use the existing Neon project. Keep an isolated dev branch, judge/demo branch
and temporary rollback branch. Use clean, non-personal data only.
* Create a fresh database named mealbridge on each branch. If cloning dev before
its migration, the rollback branch can inherit roles/schema, but rotate its
passwords or create its own roles on a clean parent. Do not rerun bootstrap
on a branch where roles already exist.
* Use the owner's direct connection URL only interactively for bootstrap.
Run python -m scripts.step05\_bootstrap once per fresh branch. Keep role passwords
in a local password manager. Do not send credentials or store owner URL in .env.
* DATABASE\_URL uses mealbridge\_app and the pooled hostname.
DIRECT\_DATABASE\_URL uses mealbridge\_migrator and the direct hostname.
Both use database mealbridge. URL-encode password special characters.
The connection code sets verify-full, certifi roots and channel binding.
* The owner retains schema administration. Runtime has no create privilege;
the migration role can create tables in the two dedicated schemas but
cannot create databases or roles. Migration metadata is inaccessible to runtime.
* Use explicit session.commit() in the service layer for writes. The dependency
rolls back on error and closes the session, including uncommitted transactions.
* Before migration: python -m scripts.step05\_check\_database
* Upgrade dev and demo from base: python -m alembic upgrade head
then python -m alembic current and python -m scripts.step05\_check\_database --migrated.
* On the independently verified disposable branch only, set STEP05\_ROLLBACK\_HOST
to its direct hostname, then python -m scripts.step05\_rollback.
Starts at base, verifies upgrade, empty base after downgrade, then re-upgrade.
* The initial probe is infrastructure only; no donor/receiver/volunteer schema
is assumed. Future revisions add business models.
* Backup plan: review Neon history retention; take a pre-migration restore
checkpoint or a backup branch if available and appropriate. Keep encrypted,
access-controlled direct pg\_dump backups for important data and verify restore
on a separate branch. Do not commit backups. Keep only synthetic judge data.
* Offline tests: python -m pytest -q and python -m pip check.
* No live database was accessed during patch generation.

\## Backup and Recovery Policy



Project: MealBridge AI

Provider: Neon PostgreSQL



Primary strategy:

\- Neon point-in-time recovery.

\- Configured history window: \[actual duration].

\- Create an isolated backup branch before major migrations.



Secondary strategy:

\- Encrypted PostgreSQL pg\_dump backups for important data.

\- Use direct, non-pooled PostgreSQL connections.

\- Store backup archives outside Git with restricted access.



Recovery validation:

\- Alembic upgrade, rollback and re-upgrade: PASS.

\- Recovery branch verification: \[actual result].

\- Development and demo branches must not be used for destructive tests.



Security:

\- Separate application and migration roles.

\- TLS certificate and hostname verification.

\- Environment files excluded from Git.

\- Synthetic data only in the demo environment.

