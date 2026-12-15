terraform {
  required_version = ">= 1.6"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
  backend "azurerm" {
    resource_group_name  = "rg-sncb-tfstate"
    storage_account_name = "stacctfsa26"
    container_name       = "tfstate"
    key                  = "sncb/dev.tfstate"
    use_azuread_auth     = true
  }
}

provider "azurerm" {
  features {}
  storage_use_azuread = true
}

locals {
  tags = { project = "sncb", env = var.env, managed_by = "terraform", owner = "Simon" }
}


resource "azurerm_resource_group" "rg" {
  name     = "rg-sncb-tf-${var.env}"
  location = "francecentral"
  tags     = local.tags
}


data "azurerm_client_config" "current" {}

module "lake" {
  source              = "./modules/lake"
  env                 = var.env
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  tags                = local.tags
  writer_principal_id = var.me_object_id # le propriétaire, explicitement (et non « celui qui lance Terraform »)
}

moved {
  from = azurerm_storage_account.lake
  to   = module.lake.azurerm_storage_account.lake
}
moved {
  from = azurerm_role_assignment.me_lake
  to   = module.lake.azurerm_role_assignment.me_lake
}
moved {
  from = azurerm_storage_data_lake_gen2_filesystem.layers
  to   = module.lake.azurerm_storage_data_lake_gen2_filesystem.layers
}


### Le Key Vault (coffre à secrets, droits en mode RBAC)
resource "azurerm_key_vault" "kv" {
  name                       = "kv-sncb-tf-${var.env}-as26"
  location                   = azurerm_resource_group.rg.location
  resource_group_name        = azurerm_resource_group.rg.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  soft_delete_retention_days = 7
  tags                       = local.tags
}

### Le propriétaire écrit les secrets (lecture et écriture)
resource "azurerm_role_assignment" "kv_me" {
  scope                = azurerm_key_vault.kv.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = var.me_object_id # le propriétaire, quel que soit celui qui lance Terraform (PC ou CI)
}


output "storage_account_name" { value = module.lake.name }
output "dfs_endpoint" { value = module.lake.dfs_endpoint }
