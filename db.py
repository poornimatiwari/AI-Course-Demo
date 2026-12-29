"""Save chat history to Supabase Postgres. Needs DATABASE_URL in .env.

Failures never break the chat: if the database is unreachable, we warn once and carry on.
"""
import os
import sys
import uuid
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

SCHEMA = """
create table if not exists public.messages (
    id bigint generated always as identity primary key,
    session_id uuid not null,
    role text not null check (role in ('system', 'user', 'assistant')),
    content text not null,
    model text,
    created_at timestamptz not null default now()
);
create index if not exists messages_session_idx on public.messages (session_id, created_at);
-- Public tables are exposed through the Supabase API. RLS with no policies keeps the
-- publishable key out; this app connects directly as postgres, which bypasses RLS.
alter table public.messages enable row level security;
"""


class History:
    def __init__(self, model: str | None = None) -> None:
        self.session_id = uuid.uuid4()
        self.model = model
        self.conn = None
        url = os.getenv("DATABASE_URL", "").strip()
        if not url:
            print("History not saved: DATABASE_URL is empty.", file=sys.stderr)
            return
        try:
            self.conn = psycopg.connect(url, autocommit=True, connect_timeout=10)
            self.conn.execute(SCHEMA)
        except psycopg.Error as error:
            print(f"History not saved: {error}", file=sys.stderr)
            self.conn = None

    def add(self, role: str, content: str) -> None:
        if self.conn is None:
            return
        try:
            self.conn.execute(
                "insert into public.messages (session_id, role, content, model) values (%s, %s, %s, %s)",
                (self.session_id, role, content, self.model),
            )
        except psycopg.Error as error:
            print(f"History not saved: {error}", file=sys.stderr)
            self.conn = None

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()
