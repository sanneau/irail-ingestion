terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~>4.0"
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

data "azurerm_data_factory" "adf" {
  name                = "adf-sncb-tf-${var.env}-as26"
  resource_group_name = data.azurerm_resource_group.rg.name
}

resource "azurerm_databricks_workspace" "dbw" {
  name                        = "dbw-sncb-tf-${var.env}-as26"
  resource_group_name         = data.azurerm_resource_group.rg.name
  location                    = data.azurerm_resource_group.rg.location
  sku                         = "premium"
  managed_resource_group_name = "rg-sncb-tf-${var.env}-dbw-managed"
  tags                        = local.tags
}

resource "azurerm_role_assignment" "adf_dbw" {
  scope                = azurerm_databricks_workspace.dbw.id
  role_definition_name = "Contributor"
  principal_id         = data.azurerm_data_factory.adf.identity[0].principal_id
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
