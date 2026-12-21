# The weather job: its own identity, image and schedule, separate from the iRail jobs.

resource "azurerm_user_assigned_identity" "weather" {
  location            = azurerm_resource_group.rg.location
  name                = "id-weather-ingest-${var.env}"
  resource_group_name = azurerm_resource_group.rg.name
  tags                = local.tags
}

resource "azurerm_role_assignment" "weather_acr" {
  scope                = azurerm_container_registry.acr.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_user_assigned_identity.weather.principal_id
}

resource "azurerm_role_assignment" "weather_lake" {
  scope                = "${module.lake.id}/blobServices/default/containers/bronze"
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.weather.principal_id
}

resource "azurerm_container_app_job" "weather" {
  name                         = "caj-weather-ingest-${var.env}"
  location                     = azurerm_resource_group.rg.location
  resource_group_name          = azurerm_resource_group.rg.name
  container_app_environment_id = azurerm_container_app_environment.env.id
  workload_profile_name        = "Consumption"
  tags                         = local.tags

  replica_timeout_in_seconds = 300
  replica_retry_limit        = 0

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.weather.id]
  }

  registry {
    server   = azurerm_container_registry.acr.login_server
    identity = azurerm_user_assigned_identity.weather.id
  }

  # Monday 01:00 UTC (02:00 or 03:00 in Brussels): before the Databricks job of 04:30
  schedule_trigger_config {
    cron_expression = "0 1 * * 1"
  }

  template {
    container {
      image  = "${azurerm_container_registry.acr.login_server}/weather-ingest:v1"
      name   = "weather"
      cpu    = 0.25
      memory = "0.5Gi"
      env {
        name  = "IRAIL_BASE_URL"
        value = "https://api.irail.be/v1"
      }
      env {
        name  = "IRAIL_STATION_IDS"
        value = "BE.NMBS.008813003,BE.NMBS.008892007,BE.NMBS.008873007,BE.NMBS.008896149,BE.NMBS.008841400"
      }
      env {
        name  = "IRAIL_USER_AGENT"
        value = "irail-ingestion/0.1 (https://github.com/sanneau/irail-ingestion)"
      }
      env {
        name  = "IRAIL_ADLS_ACCOUNT"
        value = module.lake.name
      }
      env {
        name  = "AZURE_CLIENT_ID"
        value = azurerm_user_assigned_identity.weather.client_id
      }
    }
  }
  depends_on = [azurerm_role_assignment.weather_acr, azurerm_role_assignment.weather_lake]
}
