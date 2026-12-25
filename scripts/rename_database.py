"""One-time move of an existing install from the old database name to `alkabir`.

Run from the project folder, with the app stopped, after backing up:
    python scripts/rename_database.py
It moves the tables (no data is copied or deleted), creates the `alkabir` MySQL
user with the same password as before, and updates DATABASE_URL in .env.
"""
import getpass
import re
import sys
from pathlib import Path
import pymysql
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

NEW = 'alkabir'
ENV = Path(__file__).resolve().parent.parent / '.env'


def q(name):
    return '`' + name.replace('`', '``') + '`'


def main():
    url = make_url(dotenv_values(ENV)['DATABASE_URL'])
    old = url.database
    if old == NEW:
        sys.exit('.env already points at the alkabir database. Nothing to do.')
    admin = input('MySQL admin user [root]: ').strip() or 'root'
    password = getpass.getpass(f'Password for {admin}: ')
    connection = pymysql.connect(host=url.host or '127.0.0.1', port=url.port or 3306,
                                 user=admin, password=password, autocommit=True, charset='utf8mb4')
    with connection, connection.cursor() as cur:
        def rows(sql, *args):
            cur.execute(sql, args or None)
            return cur.fetchall()

        def tables(schema):
            return [r[0] for r in rows('SELECT table_name FROM information_schema.tables '
                                       "WHERE table_schema=%s AND table_type='BASE TABLE'", schema)]
        moving, present = tables(old), tables(NEW)
        if moving and present:
            sys.exit(f'Stopped: both {old} and {NEW} contain tables. Nothing was changed.')
        if not moving and not present:
            sys.exit(f'Stopped: no tables found in {old}. Check DATABASE_URL in .env.')
        for kind, column in [('views', 'table_schema'), ('triggers', 'trigger_schema'), ('routines', 'routine_schema')]:
            if rows(f'SELECT 1 FROM information_schema.{kind} WHERE {column}=%s LIMIT 1', old):
                sys.exit(f'Stopped: {old} contains {kind}, which this script does not move. Nothing was changed.')

        cur.execute(f'CREATE DATABASE IF NOT EXISTS {q(NEW)} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
        hosts = [r[0] for r in rows('SELECT Host FROM mysql.user WHERE User=%s', url.username)] or ['localhost']
        for host in hosts:
            cur.execute('CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s', (NEW, host, url.password or ''))
            cur.execute(f'GRANT ALL PRIVILEGES ON {q(NEW)}.* TO %s@%s', (NEW, host))
        if moving:
            # A single statement, so either every table moves or none does.
            cur.execute('RENAME TABLE ' + ', '.join(f'{q(old)}.{q(t)} TO {q(NEW)}.{q(t)}' for t in moving))

    text = ENV.read_bytes().decode('utf-8')
    # Edit only the user and database names, so the password stays exactly as written.
    text = re.sub(r'(?m)^(DATABASE_URL=["\']?[^:]+://)[^:@/]+(.*/)' + re.escape(old) + r'(?=[?"\'\r\n]|$)',
                  lambda m: m[1] + NEW + m[2] + NEW, text)
    ENV.write_bytes(text.encode('utf-8'))
    print(f'Done. {len(moving or present)} tables are in {NEW}, and .env is updated.')


if __name__ == '__main__':
    main()
