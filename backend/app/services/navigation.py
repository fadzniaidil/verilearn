from uuid import uuid4

from psycopg import Connection

from app.schemas.navigation import NavigationItemCreate, NavigationItemDetail, NavigationItemUpdate


def list_navigation_items(
    connection: Connection, *, role: str | None = None, include_inactive: bool = False
) -> list[NavigationItemDetail]:
    clauses: list[str] = []
    params: list[object] = []
    if role:
        clauses.append("%s = ANY(allowed_roles)")
        params.append(role)
    if not include_inactive:
        clauses.append("is_active = TRUE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = connection.execute(
        f"""
        SELECT id::text, label, route, page_key, icon, permission,
               allowed_roles, sort_order, is_active, created_at, updated_at
        FROM navigation_items
        {where}
        ORDER BY sort_order, label
        """,
        params,
    ).fetchall()
    return [NavigationItemDetail(**row) for row in rows]


def create_navigation_item(
    connection: Connection, payload: NavigationItemCreate
) -> NavigationItemDetail:
    row = connection.execute(
        """
        INSERT INTO navigation_items
          (id, label, route, page_key, icon, permission, allowed_roles, sort_order, is_active)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id::text, label, route, page_key, icon, permission,
                  allowed_roles, sort_order, is_active, created_at, updated_at
        """,
        (str(uuid4()), payload.label, payload.route, payload.page_key, payload.icon,
         payload.permission, payload.allowed_roles, payload.sort_order, payload.is_active),
    ).fetchone()
    return NavigationItemDetail(**row)


def update_navigation_item(
    connection: Connection, item_id: str, payload: NavigationItemUpdate
) -> NavigationItemDetail:
    row = connection.execute(
        """
        UPDATE navigation_items
        SET label = %s, route = %s, page_key = %s, icon = %s, permission = %s,
            allowed_roles = %s, sort_order = %s, is_active = %s, updated_at = NOW()
        WHERE id = %s::uuid
        RETURNING id::text, label, route, page_key, icon, permission,
                  allowed_roles, sort_order, is_active, created_at, updated_at
        """,
        (payload.label, payload.route, payload.page_key, payload.icon, payload.permission,
         payload.allowed_roles, payload.sort_order, payload.is_active, item_id),
    ).fetchone()
    if row is None:
        raise KeyError(item_id)
    return NavigationItemDetail(**row)
