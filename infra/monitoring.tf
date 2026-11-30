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
