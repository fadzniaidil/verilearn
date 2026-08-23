-- Project rename: HITL-SVF -> VERILEARN. Move the seeded demo accounts from
-- the old @hitlsvf.edu.my domain to @verilearn.edu.my. Insert-only: earlier
-- migrations keep their original values, this one reconciles them.
UPDATE users
SET email = REPLACE(email, '@hitlsvf.edu.my', '@verilearn.edu.my'),
    updated_at = NOW()
WHERE email LIKE '%@hitlsvf.edu.my'
  AND NOT EXISTS (
    SELECT 1
    FROM users existing
    WHERE existing.email = REPLACE(users.email, '@hitlsvf.edu.my', '@verilearn.edu.my')
  );
