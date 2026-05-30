CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE workspace (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name        text NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app_user (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email       text UNIQUE NOT NULL,
  display     text NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE member (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id  uuid NOT NULL REFERENCES workspace(id) ON DELETE CASCADE,
  user_id       uuid NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
  role          text NOT NULL CHECK (role IN ('owner','member')),
  UNIQUE (workspace_id, user_id)
);

CREATE TABLE space (
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id         uuid NOT NULL REFERENCES workspace(id) ON DELETE CASCADE,
  name                 text NOT NULL,
  ai_mode              text NOT NULL DEFAULT 'facilitator',
  ai_proactivity_cap   int  NOT NULL DEFAULT 0,
  created_at           timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ai_output (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  space_id        uuid NOT NULL REFERENCES space(id) ON DELETE CASCADE,
  mode            text NOT NULL,
  prompt_version  text NOT NULL,
  model           text NOT NULL,
  input_ids       jsonb NOT NULL,
  body            jsonb NOT NULL,
  citations       jsonb NOT NULL DEFAULT '[]'::jsonb,
  thinking        text,
  created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE idea (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  space_id       uuid NOT NULL REFERENCES space(id) ON DELETE CASCADE,
  author_id      uuid REFERENCES app_user(id),
  ai_output_id   uuid REFERENCES ai_output(id),
  title          text NOT NULL,
  body           text NOT NULL,
  status         text NOT NULL DEFAULT 'new'
                 CHECK (status IN ('new','active','tested','merged','archived')),
  created_at     timestamptz NOT NULL DEFAULT now(),
  embedding      vector(1024),
  CHECK (author_id IS NOT NULL OR ai_output_id IS NOT NULL)
);
CREATE INDEX idea_space ON idea(space_id);
CREATE INDEX idea_title_trgm ON idea USING gin (title gin_trgm_ops);
CREATE INDEX idea_body_trgm  ON idea USING gin (body  gin_trgm_ops);
CREATE INDEX idea_embedding_ivf ON idea USING ivfflat (embedding vector_cosine_ops);

CREATE TABLE comment (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  idea_id       uuid NOT NULL REFERENCES idea(id) ON DELETE CASCADE,
  author_id     uuid REFERENCES app_user(id),
  ai_output_id  uuid REFERENCES ai_output(id),
  body          text NOT NULL,
  created_at    timestamptz NOT NULL DEFAULT now(),
  CHECK (author_id IS NOT NULL OR ai_output_id IS NOT NULL)
);
CREATE INDEX comment_idea ON comment(idea_id);

CREATE TABLE reaction (
  idea_id    uuid NOT NULL REFERENCES idea(id) ON DELETE CASCADE,
  user_id    uuid NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
  kind       text NOT NULL,
  PRIMARY KEY (idea_id, user_id, kind)
);

CREATE TABLE link (
  from_idea  uuid NOT NULL REFERENCES idea(id) ON DELETE CASCADE,
  to_idea    uuid NOT NULL REFERENCES idea(id) ON DELETE CASCADE,
  kind       text NOT NULL CHECK (kind IN ('merged_into','related_to','contradicts')),
  PRIMARY KEY (from_idea, to_idea, kind)
);

CREATE TABLE ai_feedback (
  ai_output_id  uuid NOT NULL REFERENCES ai_output(id) ON DELETE CASCADE,
  user_id       uuid NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
  vote          int  NOT NULL CHECK (vote IN (-1, 1)),
  note          text,
  created_at    timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (ai_output_id, user_id)
);

CREATE TABLE invite (
  token         text PRIMARY KEY,
  workspace_id  uuid NOT NULL REFERENCES workspace(id) ON DELETE CASCADE,
  role          text NOT NULL CHECK (role IN ('owner','member')),
  expires_at    timestamptz NOT NULL,
  used_at       timestamptz
);
