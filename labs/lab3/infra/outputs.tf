output "resource_group_name" {
  description = "Name of the resource group that holds the mini app."
  value       = azurerm_resource_group.main.name
}

output "location" {
  description = "Region the mini app is deployed in."
  value       = azurerm_resource_group.main.location
}
