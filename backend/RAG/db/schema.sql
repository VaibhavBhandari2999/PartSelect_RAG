CREATE TABLE IF NOT EXISTS products (
  ps_num TEXT PRIMARY KEY,
  mp_num TEXT,
  name TEXT NOT NULL,
  manufacturer TEXT,
  manufactured_for TEXT,
  price TEXT,
  availability TEXT,
  description TEXT,
  installation_complexity TEXT,
  installation_time TEXT,
  main_image TEXT,
  video_url TEXT,
  rating_value NUMERIC,
  rating_count INTEGER,
  appliance TEXT,
  product_url TEXT
);

CREATE INDEX IF NOT EXISTS products_appliance_idx    ON products (appliance);
CREATE INDEX IF NOT EXISTS products_manufacturer_idx ON products (manufacturer);

CREATE TABLE IF NOT EXISTS models (
  id BIGSERIAL PRIMARY KEY,
  brand TEXT,
  model_number TEXT,
  description TEXT,
  UNIQUE (brand, model_number)
);

CREATE INDEX IF NOT EXISTS models_model_number_idx ON models (model_number);

CREATE TABLE IF NOT EXISTS product_model_compat (
  ps_num   TEXT   NOT NULL REFERENCES products(ps_num) ON DELETE CASCADE,
  model_id BIGINT NOT NULL REFERENCES models(id)       ON DELETE CASCADE,
  PRIMARY KEY (ps_num, model_id)
);


CREATE TABLE IF NOT EXISTS symptoms (
  id BIGSERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  appliance TEXT,
  UNIQUE (name, appliance)
);

CREATE TABLE IF NOT EXISTS product_symptom (
  ps_num     TEXT   NOT NULL REFERENCES products(ps_num) ON DELETE CASCADE,
  symptom_id BIGINT NOT NULL REFERENCES symptoms(id)     ON DELETE CASCADE,
  PRIMARY KEY (ps_num, symptom_id)
);

CREATE TABLE IF NOT EXISTS product_replaces (
  ps_num        TEXT NOT NULL REFERENCES products(ps_num) ON DELETE CASCADE,
  replaced_code TEXT NOT NULL,
  code_type     TEXT NOT NULL,  -- 'PS' | 'MPN' | 'OTHER'
  PRIMARY KEY (ps_num, replaced_code, code_type)
);