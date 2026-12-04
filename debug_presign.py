import json
from fastapi.testclient import TestClient
from app.main import create_app
from app.core.config import Settings
from app.services.auth import hash_password
from app.db.models import Workspace, WorkspaceMember, User
from app.db.source_repository import SourceRepository
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from uuid import uuid4
import tempfile
from pathlib import Path

# Setup
tmp_path = Path(tempfile.mkdtemp())
engine = create_engine(f'sqlite:///{tmp_path / "test.db"}')
from alembic.config import Config
from alembic import command
root = Path("C:/Users/imaja/Documents/ClipYantra/backend")
cfg = Config(str(root / 'alembic.ini'))
cfg.set_main_option('script_location', str(root / 'alembic'))
with engine.begin() as c:
    cfg.attributes['connection'] = c
    command.upgrade(cfg, 'head')

factory = sessionmaker(engine)
with factory.begin() as db:
    workspace_id = 'one'
    db.add(Workspace(id=workspace_id, name='Test Workspace'))
    user = User(
        id='user-owner-one',
        email='owner@example.com',
        password_hash=hash_password('correct-password'),
    )
    db.add(user)
    db.flush()
    db.add(WorkspaceMember(user_id=user.id, workspace_id=workspace_id, role='owner'))

repo = SourceRepository(factory)
app = create_app(settings=Settings(app_env='test'), source_store=repo)
from app.api.dependencies import get_db_session
app.dependency_overrides[get_db_session] = lambda: factory
client = TestClient(app)

# Login
login = client.post('/api/v1/auth/login', json={'email': 'owner@example.com', 'password': 'correct-password'})
print('Login:', login.status_code, login.json())
token = login.json()['access_token']
client.headers['Authorization'] = f'Bearer {token}'

# Create upload session
payload = {
    'title': 'Episode 42',
    'filename': 'episode-42.mp4',
    'content_type': 'video/mp4',
    'size_bytes': 1048576,
    'checksum': '0' * 64,
    'rights_declaration': 'owned',
    'rights_note': 'Created by the workspace owner',
    'content_profile': 'podcast_interview',
}
headers = {'Idempotency-Key': 'auth-upload-key-presign-001'}
create_resp = client.post('/api/v1/sources/uploads', json=payload, headers=headers)
print('Create:', create_resp.status_code, create_resp.json())
upload_session_id = create_resp.json()['upload_session_id']

# Presign with only upload_session_id (missing content_type and size_bytes)
presign_resp = client.post(
    '/api/v1/sources/uploads/presign',
    json={'upload_session_id': upload_session_id},
    headers={'Idempotency-Key': 'auth-presign-001'},
)
print('Presign (missing fields):', presign_resp.status_code, presign_resp.json())

# Presign with all required fields
presign_resp2 = client.post(
    '/api/v1/sources/uploads/presign',
    json={'upload_session_id': upload_session_id, 'content_type': 'video/mp4', 'size_bytes': 1048576},
    headers={'Idempotency-Key': 'auth-presign-002'},
)
print('Presign (all fields):', presign_resp2.status_code, presign_resp2.json())