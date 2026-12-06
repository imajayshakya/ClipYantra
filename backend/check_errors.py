from fastapi.testclient import TestClient
from app.main import create_app
from app.api.dependencies import get_db_session
from app.core.config import get_settings
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from alembic import command
from alembic.config import Config
from pathlib import Path
import tempfile

tmp_path = Path(tempfile.mkdtemp())
engine = create_engine('sqlite:///' + str(tmp_path / 'test.db'))
config = Config(str(Path(__file__).resolve().parent / 'alembic.ini'))
config.set_main_option('script_location', str(Path(__file__).resolve().parent / 'alembic'))
with engine.begin() as connection:
    config.attributes['connection'] = connection
    command.upgrade(config, 'head')
sessions = sessionmaker(engine)
app = create_app()
app.dependency_overrides[get_db_session] = lambda: sessions
client = TestClient(app)

# Test 401 response format
resp = client.get('/api/v1/auth/me')
print('401 Response:')
print(resp.json())
print()

# Test 503 response format
from app.services.auth import hash_password
from app.db.models import User, Workspace, WorkspaceMember
with sessions.begin() as db:
    user = User(email='test@example.com', password_hash=hash_password('pass'))
    db.add(user)
    db.flush()
    db.add(Workspace(id='ws', name='WS'))
    db.add(WorkspaceMember(user_id=user.id, workspace_id='ws', role='owner'))
    user_id = user.id

from app.services.auth import issue_access_token
settings = get_settings()
with sessions.begin() as db:
    user = db.get(User, user_id)
    token = issue_access_token(user, settings)

from sqlalchemy.exc import OperationalError
from sqlalchemy import event

def fail_membership_read(conn, cursor, statement, parameters, context, executemany):
    if 'FROM workspace_members' in statement:
        raise OperationalError(statement, parameters, Exception('simulated outage'))

event.listen(engine, 'before_cursor_execute', fail_membership_read)
try:
    resp = client.get('/api/v1/auth/me', headers={'Authorization': 'Bearer ' + token})
    print('503 Response:')
    print(resp.json())
finally:
    event.remove(engine, 'before_cursor_execute', fail_membership_read)