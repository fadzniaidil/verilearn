ALTER TABLE users
ADD COLUMN IF NOT EXISTS username TEXT;

ALTER TABLE users
ADD COLUMN IF NOT EXISTS password_hash TEXT;

UPDATE users
SET username = email
WHERE username IS NULL;

UPDATE users
SET password_hash = 'disabled'
WHERE password_hash IS NULL;

UPDATE users
SET
  username = 'student',
  password_hash = 'pbkdf2_sha256$260000$aGl0bC1zdmYtc3R1ZGVudC1kZW1vLXNhbHQ=$9XU0NzBw+6u+AXHnq0OIf+trTDPs62DE4Xl4DfyPT3E=',
  updated_at = NOW()
WHERE email = 'student@hitlsvf.edu.my';

UPDATE users
SET
  username = 'supervisor',
  password_hash = 'pbkdf2_sha256$260000$aGl0bC1zdmYtc3VwZXJ2aXNvci1kZW1vLXNhbHQ=$Xf6AXpFAKRsxOMLF4MLLgWtCXsYMqhdcbYzKMUuB4w4=',
  updated_at = NOW()
WHERE email = 'supervisor@hitlsvf.edu.my';

UPDATE users
SET
  username = 'admin',
  password_hash = 'pbkdf2_sha256$260000$aGl0bC1zdmYtYWRtaW4tZGVtby1zYWx0$RlW/OCU78r7ZEsjvo7Us4lSP6/X1ng41wcc4tLw9/x4=',
  updated_at = NOW()
WHERE email = 'admin@hitlsvf.edu.my';

UPDATE users
SET
  username = 'examiner',
  password_hash = 'pbkdf2_sha256$260000$aGl0bC1zdmYtZXhhbWluZXItZGVtby1zYWx0$0QVbwA1OmFqneJe0C4ZSzThiFhxJZoCCPQEouOe5mXg=',
  updated_at = NOW()
WHERE email = 'examiner@hitlsvf.edu.my';

UPDATE users
SET
  username = 'coordinator',
  password_hash = 'pbkdf2_sha256$260000$aGl0bC1zdmYtY29vcmRpbmF0b3ItZGVtby1zYWx0$3/dm3x9ejD75jksaePgcwrvqdzdy1vTCD+vpkicjmFY=',
  updated_at = NOW()
WHERE email = 'coordinator@hitlsvf.edu.my';

ALTER TABLE users
ALTER COLUMN username SET NOT NULL;

ALTER TABLE users
ALTER COLUMN password_hash SET NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS users_username_idx ON users (username);
