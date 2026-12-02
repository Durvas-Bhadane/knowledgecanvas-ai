# Superseded relational implementation

Historical SQL modules, migration files, dependency snapshot and tests are kept
here for reference only. The current application imports `backend/app`, uses
PyMongo and initializes indexes with `python -m app.manage init-db`.
The current pytest configuration excludes this directory. Do not apply the old
SQL migration commands to the current application or count these tests as current
MongoDB verification. Existing local SQLite files were preserved, not imported.
