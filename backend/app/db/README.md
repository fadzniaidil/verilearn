# Database Layer

Database persistence uses raw SQL. Keep query modules, SQL files, migrations, and connection helpers here.

Rules:

- Do not introduce SQLAlchemy or another ORM.
- Use parameterized queries only.
- Keep migrations explicit and versioned.
- Keep route handlers free from large SQL blocks.

