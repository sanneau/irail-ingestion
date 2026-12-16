terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~>4.0"
    }
    databricks = {
      source  = "databricks/databricks"
      version = "~>1.0"
    }
  }
  backend "azurerm" {
    resource_group_name  = "rg-sncb-tfstate"
    storage_account_name = "stacctfsa26"
    container_name       = "tfstate"
    key                  = "sncb/databricks-dev.tfstate"
    use_azuread_auth     = true
  }
}

provider "azurerm" {
  features {}
}

provider "databricks" {
  host                        = "https://${azurerm_databricks_workspace.dbw.workspace_url}"
  azure_workspace_resource_id = azurerm_databricks_workspace.dbw.id
}

locals {
  tags = {
    project    = "sncb"
    env        = var.env
    managed_by = "terraform"
    owner      = "AS"
  }
}

data "azurerm_resource_group" "rg" {
  name = "rg-sncb-tf-${var.env}"
}

resource "azurerm_databricks_workspace" "dbw" {
  name                        = "dbw-sncb-tf-${var.env}-as26"
  resource_group_name         = data.azurerm_resource_group.rg.name
  location                    = data.azurerm_resource_group.rg.location
  sku                         = "premium"
  managed_resource_group_name = "rg-sncb-tf-${var.env}-dbw-managed"
  tags                        = local.tags
  custom_parameters {
    no_public_ip = false
  }
}


resource "databricks_sql_endpoint" "wh" {
  name                      = "wh-sncb-${var.env}"
  cluster_size              = "2X-Small"
  warehouse_type            = "PRO"
  min_num_clusters          = 1
  max_num_clusters          = 1
  auto_stop_mins            = 1
  enable_serverless_compute = true
  enable_photon             = true
  spot_instance_policy      = "COST_OPTIMIZED"
}

resource "databricks_service_principal" "ci" {
  application_id        = var.ci_client_id
  display_name          = "gh-terraform-sncb"
  databricks_sql_access = true
}

resource "databricks_permissions" "wh_ci" {
  sql_endpoint_id = databricks_sql_endpoint.wh.id
  access_control {
    service_principal_name = databricks_service_principal.ci.application_id
    permission_level       = "CAN_VIEW"
  }
}

resource "azurerm_databricks_access_connector" "unity" {
  name                = "unity-sncb-tf-${var.env}-as26"
  resource_group_name = data.azurerm_resource_group.rg.name
  location            = data.azurerm_resource_group.rg.location
  identity { type = "SystemAssigned" }
  tags = local.tags
}

data "azurerm_storage_account" "lake" {
  name                = "stsncbtfas${var.env}26"
  resource_group_name = data.azurerm_resource_group.rg.name
}

resource "azurerm_role_assignment" "unity_lake" {
  scope                = data.azurerm_storage_account.lake.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_databricks_access_connector.unity.identity[0].principal_id
}

output "workspace_url" {
  value = azurerm_databricks_workspace.dbw.workspace_url
}

output "access_connector_id" {
  value = azurerm_databricks_access_connector.unity.id
}
