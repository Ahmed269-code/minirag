## Run Alembic Migrations

### Configuration
```bash
cp alembic.ini.example alembic.ini
Update the alembic.ini with your database credentials (sqlalchemy.url)
```

### Run Migrations
```bash
alembic revision --autogenerate -m "Initial migration"
alembic upgrade head
```

## 4. Create a Migration Manually
```bash
alembic revision --autogenerate -m "Added new column"
```
Update the migration file with your changes and then run:
```bash
alembic upgrade head
```
remove all migration files
```bash
alembic downgrade -1
```
remove specific migration files
```bash
alembic downgrade [migration_id]
```
-----------------------------------

#### If you added new col and wanted to remove so best practice is:
1. remove new col from model
2. run alembic revision --autogenerate -m "Removed new column"
3. run alembic upgrade head