-- Les dossiers que l'identité peut ouvrir : un par conteneur
CREATE EXTERNAL LOCATION IF NOT EXISTS loc_bronze
  URL 'abfss://bronze@stsncbtfasdev26.dfs.core.windows.net/'
  WITH (STORAGE CREDENTIAL cred_sncb_lake);

CREATE EXTERNAL LOCATION IF NOT EXISTS loc_silver
  URL 'abfss://silver@stsncbtfasdev26.dfs.core.windows.net/'
  WITH (STORAGE CREDENTIAL cred_sncb_lake);

CREATE EXTERNAL LOCATION IF NOT EXISTS loc_gold
  URL 'abfss://gold@stsncbtfasdev26.dfs.core.windows.net/'
  WITH (STORAGE CREDENTIAL cred_sncb_lake);

CREATE CATALOG IF NOT EXISTS sncb
  MANAGED LOCATION 'abfss://gold@stsncbtfasdev26.dfs.core.windows.net/managed/';

-- Les schémas : bronze et silver dans leur propre conteneur ; gold hérite de l'emplacement du catalogue
CREATE SCHEMA IF NOT EXISTS sncb.bronze MANAGED LOCATION 'abfss://bronze@stsncbtfasdev26.dfs.core.windows.net/managed/';
CREATE SCHEMA IF NOT EXISTS sncb.silver MANAGED LOCATION 'abfss://silver@stsncbtfasdev26.dfs.core.windows.net/managed/';
CREATE SCHEMA IF NOT EXISTS sncb.gold MANAGED LOCATION 'abfss://gold@stsncbtfasdev26.dfs.core.windows.net/managed/';

CREATE VOLUME IF NOT EXISTS sncb.bronze.checkpoints;
