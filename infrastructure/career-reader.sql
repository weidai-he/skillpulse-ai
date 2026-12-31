-- Run once as the database administrator. Provision authentication separately.
CREATE ROLE skillpulse_career LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
ALTER ROLE skillpulse_career SET default_transaction_read_only = on;
GRANT USAGE ON SCHEMA public TO skillpulse_career;
GRANT SELECT ON career_documents, career_tags TO skillpulse_career;
