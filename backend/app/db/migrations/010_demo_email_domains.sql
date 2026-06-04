UPDATE users
SET email = 'student@hitlsvf.edu.my',
    updated_at = NOW()
WHERE username = 'student'
  AND email = 'student@hitl-svf.test';

UPDATE users
SET email = 'supervisor@hitlsvf.edu.my',
    updated_at = NOW()
WHERE username = 'supervisor'
  AND email = 'supervisor@hitl-svf.test';

UPDATE users
SET email = 'admin@hitlsvf.edu.my',
    updated_at = NOW()
WHERE username = 'admin'
  AND email = 'admin@hitl-svf.test';

UPDATE users
SET email = 'examiner@hitlsvf.edu.my',
    updated_at = NOW()
WHERE username = 'examiner'
  AND email = 'examiner@hitl-svf.test';

UPDATE users
SET email = 'coordinator@hitlsvf.edu.my',
    updated_at = NOW()
WHERE username = 'coordinator'
  AND email = 'coordinator@hitl-svf.test';
