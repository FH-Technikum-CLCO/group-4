output "resource_group_name" {
  description = "Name of the resource group that holds the mini app."
  value       = azurerm_resource_group.main.name
}

output "location" {
  description = "Region the mini app is deployed in."
  value       = azurerm_resource_group.main.location
}

output "website_url" {
  description = "Public ShortLink website."
  value       = azurerm_storage_account.shortlink.primary_web_endpoint
}

output "function_app_name" {
  description = "Function App name for application deployment."
  value       = azurerm_function_app_flex_consumption.shortlink.name
}

output "api_base_url" {
  description = "Public ShortLink API base URL."
  value       = local.api_base
}
