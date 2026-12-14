-- =============================================================================
-- schema_final.sql - Schema de la base de donnees finale Bookworld
-- =============================================================================
-- RGPD : les colonnes customer_first_name et customer_last_name ont ete
-- supprimees volontairement. Ces donnees personnelles ne sont pas necessaires
-- a l'analyse des ventes et leur conservation violerait le principe de
-- minimisation des donnees (Article 5.1.c du RGPD).
-- =============================================================================

-- Table principale : commandes enrichies (sans donnees personnelles)
CREATE TABLE IF NOT EXISTS orders_enriched (
    order_id            TEXT PRIMARY KEY,
    order_date          TEXT NOT NULL,
    book_id             TEXT NOT NULL,
    country_code        TEXT NOT NULL,
    channel_code        TEXT NOT NULL,
    quantity            INTEGER NOT NULL,
    discount_rate       REAL NOT NULL,
    book_name           TEXT NOT NULL,
    -- Donnees du scraping
    price               REAL,
    rating              TEXT,
    category            TEXT,
    description         TEXT,
    upc                 TEXT,
    -- Donnees de reference pays
    country_name        TEXT,
    currency_code       TEXT,
    vat_rate            REAL,
    region              TEXT,
    -- Donnees de reference canaux
    channel_name        TEXT,
    acquisition_cost_gbp REAL,
    channel_group       TEXT,
    -- Donnees de reference categories
    margin_rate         REAL,
    strategic_flag      REAL,
    -- Colonnes calculees GBP
    ca_brut_gbp         REAL,
    montant_remise_gbp  REAL,
    ca_net_gbp          REAL,
    montant_tva_gbp     REAL,
    total_ttc_gbp       REAL,
    marge_gbp           REAL,
    cout_acquisition_total_gbp REAL,
    -- Colonnes calculees EUR
    price_eur           REAL,
    ca_brut_eur         REAL,
    montant_remise_eur  REAL,
    ca_net_eur          REAL,
    montant_tva_eur     REAL,
    total_ttc_eur       REAL,
    marge_eur           REAL,
    cout_acquisition_total_eur REAL,
    acquisition_cost_eur REAL
);

-- Table d'agregation par pays
CREATE TABLE IF NOT EXISTS sales_by_country (
    country_code        TEXT PRIMARY KEY,
    country_name        TEXT NOT NULL,
    total_orders        INTEGER NOT NULL,
    total_quantity       INTEGER NOT NULL,
    total_revenue_gbp   REAL NOT NULL,
    total_revenue_eur   REAL NOT NULL
);
