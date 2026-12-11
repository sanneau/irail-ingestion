resource "azurerm_monitor_action_group" "ops" {
  name                = "ag-sncb-${var.env}"
  resource_group_name = azurerm_resource_group.rg.name
  short_name          = "sncbops"
  tags                = local.tags
  email_receiver {
    name          = "moi"
    email_address = var.me_email
  }
}

data "azurerm_subscription" "current" {}

resource "azurerm_consumption_budget_subscription" "mensuel" {
  name            = "budget-sncb-${var.env}"
  subscription_id = data.azurerm_subscription.current.id
  amount          = 40
  time_grain      = "Monthly"

  time_period {
    start_date = "2026-12-01T00:00:00Z"
  }

  notification {
    threshold      = 100 # en %
    threshold_type = "Actual"
    operator       = "GreaterThanOrEqualTo"
    contact_groups = [azurerm_monitor_action_group.ops.id] # l'id de ton groupe d'actions ops
  }

  notification {
    threshold      = 80 # en %
    threshold_type = "Actual"
    operator       = "GreaterThanOrEqualTo"
    contact_groups = [azurerm_monitor_action_group.ops.id] # l'id de ton groupe d'actions ops
  }

  notification {
    threshold      = 50 # en %
    threshold_type = "Actual"
    operator       = "GreaterThanOrEqualTo"
    contact_groups = [azurerm_monitor_action_group.ops.id] # l'id de ton groupe d'actions ops
  }

    notification {
    threshold      = 100 # en %
    threshold_type = "Forecasted"
    operator       = "GreaterThanOrEqualTo"
    contact_groups = [azurerm_monitor_action_group.ops.id] # l'id de ton groupe d'actions ops
  }
}

resource "azurerm_monitor_scheduled_query_rules_alert_v2" "collecte_muette" {
  name                 = "alert-collecte-muette-${var.env}"
  resource_group_name  = azurerm_resource_group.rg.name
  location             = azurerm_resource_group.rg.location
  scopes               = [azurerm_log_analytics_workspace.logs.id]
  evaluation_frequency = "PT15M"
  window_duration      = "PT15M"
  severity             = 2
  tags                 = local.tags
  criteria {
    query                   = <<-KQL
      ContainerAppConsoleLogs_CL
      | where ContainerJobName_s == "${azurerm_container_app_job.ingest.name}"
      | where Log_s has "len_texte"
    KQL
    time_aggregation_method = "Count"
    operator                = "Equal"
    threshold               = 0
  }
  action {
    action_groups = [azurerm_monitor_action_group.ops.id]
  }
}
